"""Offline checks for profile selection, tunnel policy and graph boundaries."""
import sys, os, tempfile, json
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import comfy_client as cc
import production as prod
from comfy_profiles import workflow, MODELS

def reject(f):
    try:
        f()
    except (ValueError,TypeError):
        return
    raise AssertionError("Expected rejection")

for key, filename in MODELS.items():
    graph=workflow(key,"train",[1024,1024],1352)
    assert filename in json.dumps(graph) and graph["9"]["class_type"]=="SaveImage"
    assert graph["5"]["inputs"].get("text",graph["5"]["inputs"].get("prompt"))=="train"
    assert sum(i["class_type"]=="SaveImage" for i in graph.values())==1
for model,size,seed in (("other",[1024,1024],0),("wai",[512,513],1),("wai",[256,256],True)):
    reject(lambda:workflow(model,"test",size,seed))
for url in ("https://domain.test","http://host.example.ts.net","https://user@host.example.ts.net","https://host.example.ts.net/?key=x"):
    reject(lambda:cc.draw(dict(url=url,model="wai"),"test",[256,256],1,None))
with patch.dict(os.environ,{"HTTPS_PROXY":"http://proxy.test:1234"},clear=True):
    handler=cc.transport("muse")
    url="https://host.example.ts.net:18488/panels"
    req=Request(url)
    handler.proxy_open(req,handler.proxies["https"],"https")
    assert req.host=="proxy.test:3130" and req._tunnel_host=="host.example.ts.net:18488"
    os.environ["NO_PROXY"]=".ts.net"
    reject(lambda:handler.proxy_open(Request(url),handler.proxies["https"],"https"))
    os.environ["HTTPS_PROXY"]=""
    reject(lambda:cc.transport("muse"))
with tempfile.TemporaryDirectory() as t:
    prod.ROOT=Path(t)
    profile=prod.ROOT/"profile.json"
    profile.write_text('{"comfyui_url":"https://host.example.ts.net:18488"}')
    panel=json.loads((root/"examples/station.json").read_text(encoding="utf8"))["panels"][1]
    with patch.dict(os.environ,{"FURU_ANIMA_PROFILE":str(profile)}), patch.object(cc,"draw",side_effect=ValueError("failed")) as send:
        for patchdata in (dict(loras=["unknown"]),dict(snapRef="ref")):
            reject(lambda:prod.generate("test",{**panel,**patchdata},[512,512],1,"nova"))
        assert not send.called
        pointer=prod.folder("test")/"panel-2.current"
        pointer.write_text("panel-2-keep")
        reject(lambda:prod.generate("test",panel,[512,512],1,"nova"))
        assert send.call_count==1 and pointer.read_text()=="panel-2-keep"
print("PASS 5 graphs, tunnel, invalid inputs, previous revision")


# PC onboarding must preserve existing Serve routes, unrelated files, and default VM behavior.
import pc_setup as setup
from comfy_catalog import resolve,matches,local_file
origin="host.example.ts.net:18488"
route={"TCP":{"18488":{"HTTPS":True}},"Web":{origin:{"Handlers":{"/":{"Proxy":setup.UPSTREAM}}}}}
assert setup.existing(route,origin) and not setup.existing({},origin)
reject(lambda:setup.existing(dict(route,AllowFunnel={origin:True}),origin))
reject(lambda:setup.existing(dict(route,Web={}),origin))
reject(lambda:setup.identity({"BackendState":"Stopped"},"muse"))
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    pair=root/"comfyui.local.json"
    setup.pair(pair,origin)
    setup.pair(pair,origin)
    reject(lambda:setup.pair(pair,"other.example.ts.net:18488"))
    assert json.loads(pair.read_text())=={"comfyui_url":"https://"+origin}
    (root/"unet").mkdir()
    (root/"unet"/"model").write_text("test")
    assert local_file([root],"diffusion_models","model")==root/"unet"/"model"
    assert not local_file([root],"diffusion_models","../comfyui.local.json")
    assert setup.model_roots([str(root)])==[root]
data=[dict(id="checkpoints/"+k,name=k,ready=True) for k in ("fooXL-v1.safetensors","fooXL-v2.safetensors")]
assert resolve(data,"ComfyUIのfooXL v1で生成したい")==data[0]
reject(lambda:resolve(data,"fooXL"))
reject(lambda:resolve(data,"checkpoints/fooXL-v3.safetensors"))
reject(lambda:resolve([dict(data[0],ready=False,missing=["VAE"])],"fooXL"))
print("PASS private Serve guards, pairing, loader aliases, ambiguity, missing file, Japanese requests")


with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    for sub in ('one','two'):
        (root/sub/'checkpoints').mkdir(parents=True)
    peers={'muse':['100.64.0.1']}
    state={'peers':setup.bridge.fingerprint(peers['muse']),'roots':setup.bridge.fingerprint([str((root/'one').resolve())])}
    setup.check_bridge(state,peers,[root/'one'])
    reject(lambda:setup.check_bridge(state,{'muse':['100.64.0.2']},[]))
    reject(lambda:setup.check_bridge(state,peers,[root/'two']))
    reject(lambda:setup.require_models(0))
    setup.require_models(1)
print('PASS changed peers and model roots rejected, zero-ready blocked')
# Reference input is opt-in. The PC only sees a bounded RGB raster.
import base64, io
from PIL import Image, PngImagePlugin
from pc_bridge import reference_png,upload_reference
g=workflow('qwen','train',[1024,1024],1352,reference='MuseRef_test.png')
assert g['5']['inputs']['images.image_1']==['14',0] and g['5']['inputs']['vae']==['4',0]
assert g['14']['inputs']=={'image':'MuseRef_test.png'} and '<image1>' in g['5']['inputs']['prompt']
assert '14' not in workflow('qwen','train',[512,512],1)
reject(lambda:workflow('nova','train',[512,512],1,reference='test.png'))
with tempfile.TemporaryDirectory() as tmp:
    prod.ROOT=Path(tmp)
    work=prod.folder('refwork')
    f=work/'character.png'
    tag=PngImagePlugin.PngInfo()
    tag.add_text("Comment","PRIVATE-METADATA")
    Image.new('RGBA',(2048,1024),(230,15,83,255)).save(f,pnginfo=tag)
    encoded=cc.reference_pixels(f)
    pixels={k:v for k,v in encoded.items() if k!='sha256'}
    png=reference_png(pixels)
    im=Image.open(io.BytesIO(png))
    assert im.size==(1024,512) and im.getpixel((0,0))==(230,15,83) and b'PRIVATE-METADATA' not in png
    for invalid in (dict(pixels,w=True),dict(pixels,w=1025),dict(pixels,rgb='!'),dict(pixels,h=33),dict(pixels,path='test')):
        reject(lambda:reference_png(invalid))
    with patch('pc_bridge.local',return_value=b'{"type":"input","subfolder":"","name":"server.png"}') as post:
        upload_reference('server.png',png)
        assert post.call_args.args[0]=='upload/image' and b'\r\n\r\n'+png+b'\r\n' in post.call_args.args[1]
        reject(lambda:upload_reference('other.png',png))
    if os.name!='nt':
        (work/'foreign.png').symlink_to(f)
    with patch.object(cc,'draw') as send, patch.dict(os.environ,{'FURU_COMFY_URL':'https://host.example.ts.net'}):
        for model,key in [('sd-cli','character'),('nova','character'),('qwen','../character'),('qwen','missing'),('qwen','foreign')]:
            reject(lambda:prod.generate('refwork',panel,[512,512],1,model,reference_id=key))
        assert not send.called
    with patch.object(cc,'models',return_value=[dict(id='nova',name='nova',ready=True,family='sdxl')]):
        reject(lambda:cc.draw(dict(url='https://host.example.ts.net',transport='direct',model='nova',reference=encoded),'train',[512,512],1,None))
print('PASS reference graph, metadata removal, bounded pixels, multipart, path, profile and fallback checks')
