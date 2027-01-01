"""Client for the fixed-profile Tailscale Serve panel bridge."""
import json
import os
from urllib.parse import urlsplit
import re
import time
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request, proxy_bypass

from comfy_catalog import matches, resolve
from comfy_profiles import MODELS


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class MuseProxy(ProxyHandler):
    def proxy_open(self, req, proxy, type):
        if proxy_bypass(req.host):
            raise ValueError("Muse Tailscale tunnel excluded by NO_PROXY; check the MCP environment")
        return super().proxy_open(req, proxy, type)


def transport(mode):
    if mode=="direct":
        return ProxyHandler({})
    raw=os.environ.get("HTTPS_PROXY","")
    try:
        proxy=urlsplit(raw)
        proxy.port
    except ValueError:
        raise ValueError("Invalid HTTPS_PROXY") from None
    if mode!="muse" or proxy.scheme!="http" or not proxy.hostname or proxy.path not in ("","/") or proxy.query or proxy.fragment:
        raise ValueError("Muse Tailscale requires the runtime HTTP proxy (HTTPS_PROXY)")
    host=proxy.hostname
    if ":" in host:
        host="["+host+"]"
    auth=proxy.netloc.rpartition("@")[0]
    return MuseProxy({"https":"http://"+(auth+"@" if auth else "")+host+":3130"})


def connection(config):
    url = config.get("url", "")
    if not re.fullmatch(r"https://[a-z0-9-]+\.[a-z0-9-]+\.ts\.net(?::[0-9]{1,5})?",url):
        raise ValueError("Use the private HTTPS Serve origin without path or credentials")
    return url,build_opener(transport(config.get("transport","muse")),NoRedirect())


def models(config, query=""):
    url,opener=connection(config)
    try:
        with opener.open(url+"/models",timeout=60) as r:
            data=json.loads(r.read(4*1024*1024))
        return matches(data,query)
    except OSError as exc:
        if getattr(exc,"code",0) in (401,403,407) or "Tunnel connection failed" in str(exc):
            raise ValueError("Confirm Muse address approval and Tailscale access") from None
        raise ValueError("Check PC bridge, ComfyUI and Tailscale connection") from None


def draw(config, prompt, size, seed, out):
    url,opener=connection(config)
    requested=config["model"]
    item=resolve(models(config),MODELS.get(requested,requested) if config.get("fixed") else requested)
    params = dict(model=item["id"],prompt=prompt,size=size,seed=seed)
    if "reference" in config:
        if item.get("family")!="qwen" or not item.get("reference"):
            raise ValueError("Reference unavailable. Check Qwen Image 2.1 Turbo and the PC bridge version.")
        params["reference"]={k:config["reference"][k] for k in ("w","h","rgb")}
    job = ""
    try:
        request = Request(url+"/panels", json.dumps(params).encode(), {"Content-Type":"application/json"})
        with opener.open(request,timeout=60) as r:
            if r.status!=202:
                raise ValueError("Unexpected panel response")
            job = json.loads(r.read(4096))["prompt_id"]
        if not re.fullmatch(r"[a-f0-9-]{36}",job):
            raise ValueError("Unexpected prompt_id")
        out.with_name("prompt_id").write_text(job, encoding="ascii")
        deadline = time.monotonic()+1800
        while time.monotonic()<deadline:
            with opener.open(url+"/panels/"+job,timeout=60) as r:
                if r.status==200 and r.headers.get_content_type()=="image/png":
                    data=r.read(32*1024*1024+1)
                    if len(data)>32*1024*1024 or not data.startswith(b"\x89PNG\r\n\x1a\n"):
                        raise ValueError("Invalid PNG")
                    with out.open("xb") as fp:
                        fp.write(data)
                    return dict(model=config["model"],model_id=item["id"],prompt_id=job)
                if r.status!=202:
                    raise ValueError("Unexpected result")
            time.sleep(2)
        raise TimeoutError()
    except HTTPError as exc:
        if exc.code in (401,403,407):
            raise ValueError("Check Muse address approval and Tailscale access before retry") from None
        raise ValueError(f"ComfyUI bridge HTTP {exc.code} {job}") from None
    except OSError as exc:
        if any(f"Tunnel connection failed: {code}" in str(exc) for code in (401,403,407)):
            raise ValueError("Check Muse address approval and Tailscale access before retry") from None
        raise ValueError(f"ComfyUI connection or timeout. Check queue before retry. {job}") from None



def reference_pixels(path):
    # Use the same Pillow interpreter as the page renderer. Never send metadata or a local path.
    import base64, hashlib, io
    from PIL import Image, ImageOps
    with open(path,"rb") as f:
        data=f.read(16*1024**2+1)
    if len(data)>16*1024**2:
        raise ValueError("Reference exceeds 16 MiB")
    with Image.open(io.BytesIO(data),formats=["PNG"]) as im:
        if im.width*im.height>16_777_216 or im.is_animated or min(im.size)<32 or max(im.size)>16*min(im.size):
            raise ValueError("Use a still reference PNG up to 16 MP with a standard aspect ratio")
        im.thumbnail((1024,1024),Image.Resampling.LANCZOS)
        rgba=ImageOps.exif_transpose(im).convert("RGBA")
        rgb=Image.new("RGB",rgba.size,"white")
        rgb.paste(rgba,mask=rgba.getchannel("A"))
        return dict(w=rgb.width,h=rgb.height,rgb=base64.b64encode(rgb.tobytes()).decode("ascii"),
                    sha256=hashlib.sha256(data).hexdigest())


if __name__=="__main__":
    import sys
    print(json.dumps(reference_pixels(json.load(sys.stdin.buffer)["path"])))
