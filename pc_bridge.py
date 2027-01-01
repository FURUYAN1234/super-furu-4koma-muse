"""Private panel bridge. Bind only to loopback behind Tailscale Serve."""
import base64
import secrets
import struct
import zlib
import json
import hashlib
import re
import sys
import time
import threading

submit_lock = threading.Lock()
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler, Request
from urllib.error import HTTPError

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def local(path, data=None, content_type="application/json"):
    req=Request("http://127.0.0.1:8188/"+path,data,{"Content-Type":content_type})
    with build_opener(ProxyHandler({}),NoRedirect()).open(req,timeout=45) as r:
        return r.read()

def reference_png(value):
    if not isinstance(value,dict) or set(value)!={"w","h","rgb"}:
        raise ValueError("Invalid reference")
    w,h=value["w"],value["h"]
    if not all(type(n) is int and 32<=n<=1024 for n in (w,h)) or max(w,h)>16*min(w,h) or not isinstance(value["rgb"],str):
        raise ValueError("Invalid reference dimensions")
    raw=base64.b64decode(value["rgb"],validate=True)
    if len(raw)!=w*h*3:
        raise ValueError("Invalid reference pixels")
    def chunk(kind,data):
        return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data))
    rows=b"".join(bytes(1)+raw[i:i+w*3] for i in range(0,len(raw),w*3))
    return (bytes.fromhex("89504e470d0a1a0a")+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))
            +chunk(b"IDAT",zlib.compress(rows,1))+chunk(b"IEND",b""))


def upload_reference(name,png):
    boundary=secrets.token_hex(24)
    body=(f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\n'
          'Content-Type: image/png\r\n\r\n').encode()+png+f'\r\n--{boundary}--\r\n'.encode()
    result=json.loads(local("upload/image",body,"multipart/form-data; boundary="+boundary))
    if result.get("name")!=name or result.get("subfolder")!="" or result.get("type")!="input":
        raise ValueError("Unexpected reference upload")


def fingerprint(values):
    return hashlib.sha256(json.dumps(values,sort_keys=True).encode()).hexdigest()


def catalog():
    return inventory(json.loads(local("object_info")),roots)


class Bridge(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def respond(self,code,body=b"{}",kind="application/json"):
        self.send_response(code)
        self.send_header("Content-Type",kind)
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        print(time.strftime("%FT%T"),self.peer,self.command,self.path if self.path in ("/system_stats","/object_info") else "panel",code,len(body),flush=True)

    def handle_api(self):
        forwarded=self.headers.get_all("X-Forwarded-For",[])
        addr=forwarded[0].split(",")[-1].strip() if len(forwarded)==1 else ""
        self.peer=next((k for k,ips in peers.items() if addr in ips),"unknown")
        if self.peer=="unknown" or self.headers.get("Origin") or self.headers.get("Sec-Fetch-Site")=="cross-site" or self.headers.get("Tailscale-Funnel-Request"):
            return self.respond(403)
        if self.command=="GET" and self.path in ("/system_stats","/object_info"):
            data=local(self.path[1:])
            if self.path=="/system_stats":
                stats=json.loads(data)
                stats["system"].pop("argv",None)
                data=json.dumps(stats).encode()
            return self.respond(200,data)
        if not enabled:
            return self.respond(403)
        if self.command=="GET" and self.path=="/pc-check" and self.peer=="pc":
            state={"peers":fingerprint(sorted(peers["muse"])),
                   "roots":fingerprint([str(p.resolve()) for p in roots])}
            return self.respond(200,json.dumps(state).encode())
        if self.command=="GET" and self.path=="/models":
            return self.respond(200,json.dumps(catalog()).encode())
        if self.command=="POST" and self.path=="/panels":
            if self.headers.get_content_type()!="application/json" or self.headers.get("Transfer-Encoding"):
                return self.respond(415)
            length=int(self.headers.get("Content-Length","0"))
            if not 0<length<=5*1024**2:
                return self.respond(413)
            params=json.loads(self.rfile.read(length))
            if not isinstance(params,dict) or set(params)-{"reference"}!={"model","prompt","size","seed"} or not isinstance(params["model"],str):
                return self.respond(400)
            if len(params["model"])>1024 or not isinstance(params["size"],list) or (length>65536 and "reference" not in params):
                return self.respond(400)
            selected=resolve(catalog(),params["model"])
            name=None
            if "reference" in params:
                if not selected.get("reference"):
                    return self.respond(422)
                png=reference_png(params.pop("reference"))
                name="MuseRef_"+secrets.token_hex(16)+".png"
            graph=workflow(**params,selected=selected,reference=name)
            with submit_lock:
                queue=json.loads(local("queue"))
                if len(queue["queue_pending"])+len(queue["queue_running"])>=3:
                    return self.respond(429)
                if name:
                    upload_reference(name,png)
                job=json.loads(local("prompt",json.dumps({"prompt":graph}).encode()))["prompt_id"]
                jobs[job]=self.peer
                if len(jobs)>2048:
                    jobs.pop(next(iter(jobs)))
            print("prompt_id",job,flush=True)
            return self.respond(202,json.dumps({"prompt_id":job}).encode())
        if self.command=="GET" and re.fullmatch(r"/panels/[a-f0-9-]{36}",self.path):
            job=self.path.split("/")[-1]
            if jobs.get(job)!=self.peer:
                return self.respond(404)
            entry=json.loads(local("history/"+job)).get(job)
            if not entry:
                return self.respond(202)
            if entry["status"]["status_str"]!="success":
                return self.respond(422)
            img=entry["outputs"]["9"]["images"][0]
            if img["type"]!="output" or img["subfolder"]!="MusePanels" or not re.fullmatch(r"panel_[0-9]+_\.png",img["filename"]):
                return self.respond(502)
            return self.respond(200,local("view?"+urlencode(img)),"image/png")
        return self.respond(404)

    def do_GET(self):
        self.connection.settimeout(60)
        try:
            self.handle_api()
        except HTTPError as err:
            self.respond(422 if err.code==400 else 502)
        except (ValueError,TypeError,KeyError,IndexError,RecursionError):
            self.respond(400)
        except OSError:
            self.respond(503)
    do_POST=do_GET

if __name__=="__main__":
    import ipaddress
    config=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
    peers={k:[str(ipaddress.ip_address(a)) for a in values] for k,values in config.items()}
    jobs={}
    enabled=sys.argv[2:3]==["--panels"]
    if enabled:
        from comfy_profiles import workflow
        from comfy_catalog import inventory, resolve
        roots=[Path(p).expanduser().resolve() for p in sys.argv[3:]] or [Path.home()/"ComfyUI"/"models"]
    ThreadingHTTPServer(("127.0.0.1",18188),Bridge).serve_forever()

