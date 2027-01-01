"""Prepare a private Muse bridge on the ComfyUI PC using only the standard library."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import threading
import time
from urllib.request import ProxyHandler,build_opener

import pc_bridge as bridge
from comfy_catalog import inventory,resolve
from comfy_profiles import workflow

PORT="18488"
UPSTREAM="http://127.0.0.1:18188"
HERE=Path(__file__).resolve().parent


def ts(*args):
    exe=shutil.which("tailscale") or shutil.which("tailscale.exe")
    if not exe:
        raise ValueError("Tailscale を導入してログイン後、この画面を開き直してください。")
    result=subprocess.run([exe,*args],capture_output=True,timeout=30)
    if result.returncode:
        raise ValueError("Tailscale の接続と Serve の HTTPS 許可を確認してください。")
    return result.stdout


def identity(status,peer):
    if status.get("BackendState")!="Running":
        raise ValueError("PC で Tailscale にログインしてください。")
    own=status["Self"]
    nodes=[p for p in status.get("Peer",{}).values() if p["HostName"].casefold()==peer.casefold()]
    if len(nodes)!=1 or not nodes[0]["Online"]:
        raise ValueError("Muse の Tailscale 接続を有効にし、対象の端末が1台だけオンラインか確認してください。")
    host=own["DNSName"].rstrip(".")
    if not re.fullmatch(r"[a-z0-9-]+\.[a-z0-9-]+\.ts\.net",host):
        raise ValueError("MagicDNS を確認してください。")
    return host+":"+PORT,{"pc":own["TailscaleIPs"],"muse":nodes[0]["TailscaleIPs"]}


def existing(config,origin):
    if any(config.get("AllowFunnel",{}).values()):
        raise ValueError("公開設定を検出したため停止しました。既存の設定は変更していません。")
    tcp=config.get("TCP",{})
    web=config.get("Web",{})
    if PORT not in tcp and origin not in web:
        return False
    if tcp.get(PORT)!={"HTTPS":True} or web.get(origin,{}).get("Handlers")!={"/":{"Proxy":UPSTREAM}}:
        raise ValueError("18488 は別の用途で使用中です。既存設定は変更しません。")
    return True


def model_roots(paths):
    if paths:
        candidates=[Path(p).expanduser().resolve() for p in paths]
    else:
        candidates=[Path.home()/"ComfyUI",HERE.parent,HERE.parent/"ComfyUI",
                    Path.home()/"Documents"/"ComfyUI"]
    result=[]
    for path in candidates:
        root=path/"models" if (path/"models").is_dir() else path
        if any((root/d).is_dir() for d in ("checkpoints","diffusion_models","unet")) and root not in result:
            result.append(root)
    if not result:
        raise ValueError("ComfyUI の models フォルダーを PC-Connect.cmd にドロップして再実行してください。")
    if not paths and len(result)>1:
        raise ValueError("複数の models を検出しました。使用中のものを PC-Connect.cmd にドロップしてください。")
    return result


def check_bridge(state,peers,requested):
    if state.get("peers")!=bridge.fingerprint(sorted(peers["muse"])):
        raise ValueError("Muse 端末が変わりました。管理元で旧中継を停止し、再接続してください。")
    if requested and state.get("roots")!=bridge.fingerprint([str(p.resolve()) for p in model_roots(requested)]):
        raise ValueError("モデルの場所が異なります。管理元で旧中継を停止し、指定フォルダーで再起動してください。")


def require_models(count):
    if not count:
        raise ValueError("使用候補が0件です。使用中の models フォルダー、モデル形式、必要な部品を確認してください。")


def read_ready(origin,peers,requested):
    with build_opener(ProxyHandler({}),bridge.NoRedirect()).open("https://"+origin+"/pc-check",timeout=10) as r:
        check_bridge(json.loads(r.read(2048)),peers,requested)
    with build_opener(ProxyHandler({}),bridge.NoRedirect()).open("https://"+origin+"/models",timeout=30) as r:
        items=json.loads(r.read(4194304))
        if not isinstance(items,list) or not all(isinstance(i,dict) and "ready" in i and "id" in i for i in items):
            raise ValueError("専用の接続先を確認できません。")
        return sum(i["ready"] for i in items)


def pair(path,origin):
    info={"comfyui_url":"https://"+origin}
    if path.exists():
        if json.loads(path.read_text(encoding="utf-8-sig"))!=info:
            raise ValueError("既存の接続ファイルは別の PC 用です。保存場所を確認してください。")
    else:
        with path.open("x",encoding="utf8") as fp:
            json.dump(info,fp,indent=2)
    print("Muse に渡すファイル",path)


def run(args):
    print("1/3  ComfyUI 127.0.0.1:8188")
    try:
        stats=json.loads(bridge.local("system_stats"))
    except OSError:
        raise ValueError("ComfyUI を起動してください。待ち受けアドレスは変更しません。") from None
    print("ComfyUI",stats["system"]["comfyui_version"],
          "GPU" if any(x.get("type") in ("cuda","xpu","mps") for x in stats.get("devices",[])) else "GPU 未確認")
    origin,peers=identity(json.loads(ts("status","--json")),args.peer)
    print("2/3  Tailscale  ",origin)
    live=lambda:existing(json.loads(ts("serve","status","--json") or b"{}"),origin)
    ready=live()
    server=None
    created=False
    count=None
    if ready:
        try:
            count=read_ready(origin,peers,args.roots)
        except OSError as exc:
            if getattr(exc,"code",None) not in (502,503):
                raise
    try:
        if count is None:
            roots=model_roots(args.roots)
            items=inventory(json.loads(bridge.local("object_info")),roots)
            require_models(sum(i["ready"] for i in items))
            print("部品確認済み",sum(i["ready"] for i in items))
            if args.check:
                print("準備前。設定は変更していません。")
                return
            print("接続する端末",args.peer,peers["muse"][0])
            if input("自分の Muse 端末と照合し、非公開接続を許可する場合は Y を入力 > ").strip().lower()!="y":
                return
            bridge.roots,bridge.peers,bridge.jobs,bridge.enabled=roots,peers,{},True
            bridge.inventory,bridge.resolve,bridge.workflow=inventory,resolve,workflow
            server=bridge.ThreadingHTTPServer(("127.0.0.1",18188),bridge.Bridge)
            threading.Thread(target=server.serve_forever,daemon=True).start()
            if not ready:
                if live():
                    raise ValueError("設定が変わりました。再確認してください。")
                ts("serve","--bg","--https="+PORT,UPSTREAM)
                created=True
            if not live():
                raise ValueError("Serve の設定を確認できません。")
            for i in range(5):
                try:
                    count=read_ready(origin,peers,args.roots)
                    break
                except OSError:
                    if i==4:
                        raise
                    time.sleep(1)
        require_models(count)
        print("3/3  PC 側の接続成功。部品確認済み",count,"件。VM からの接続と作画は別途確認します。")
        if not args.check:
            pair(args.output,origin)
        if server:
            print("作画中はこの画面を開いたままにしてください。停止は Ctrl+C。")
            while True:
                time.sleep(2)
    finally:
        if server:
            server.shutdown()
            server.server_close()
        if created and live():
            ts("serve","--https="+PORT,"off")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("roots",nargs="*")
    parser.add_argument("--peer",default="muse")
    parser.add_argument("--output",type=Path,default=HERE/"comfyui.local.json")
    parser.add_argument("--check",action="store_true")
    try:
        run(parser.parse_args())
    except KeyboardInterrupt:
        print("中継を終了しました。")
    except (OSError,KeyError,IndexError,subprocess.SubprocessError):
        sys.exit("接続できません。ComfyUI、Tailscale、ポートの使用状況を COMFYUI.md で確認してください。")
    except ValueError as e:
        sys.exit(str(e))

