"""Run only the packaged non-sensitive station example through a real MCP session."""
import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import sys
from PIL import Image
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from comfy_profiles import MODELS

HERE=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument("--check",action="store_true",help="Read only. No image generation.")
parser.add_argument("--output",type=Path,required=True)
parser.add_argument("--profiles",nargs="+",choices=list(MODELS),default=list(MODELS))
args=parser.parse_args()
async def main():
    work=args.output.resolve()
    if not args.check:
        work.mkdir(exist_ok=False,parents=True,mode=0o700)
    # Pass just the connector and runtime settings. Never save the proxy.
    env={k:os.environ[k] for k in ("HTTPS_PROXY","NO_PROXY","no_proxy","FURU_COMFY_URL","FURU_ANIMA_PROFILE","PATH","HOME") if k in os.environ}
    env["FURU_WORKS"]=str(work)
    params=StdioServerParameters(command=sys.executable,args=["-B",str(HERE/"server.py")],env=env)
    panel=json.loads((HERE/"examples"/"panel-comfy.json").read_text(encoding="utf8"))
    async with stdio_client(params) as streams,ClientSession(*streams) as client:
        version=(await client.initialize()).serverInfo.version
        if version!=(HERE/"VERSION").read_text().strip():
            raise ValueError("MCP version mismatch")
        print("MCP",version,flush=True)
        async def call(name,body):
            r=await client.call_tool(name,body)
            if r.isError or r.structuredContent is None:
                raise ValueError(r.content[0].text[:240])
            return r.structuredContent
        result=await call("list_comfy_models",{})
        print("CONNECTED",result["ready"],"ready",flush=True)
        failed=[]
        for profile in dict.fromkeys(args.profiles):
            choices=[i for i in result["models"] if profile in i.get("aliases",[])]
            if len(choices)!=1 or not choices[0]["ready"]:
                print(profile,"NOT READY", [i["missing"] for i in choices],flush=True)
                failed.append(profile)
                continue
            print(profile,choices[0]["id"],flush=True)
            if args.check:
                continue
            try:
                item=await call("generate_panel",dict(work_id="station",panel_ir=panel,
                    size=[1024,1024],seed=1352,profile="comfyui",model=choices[0]["id"]))
                path=Path(item["path"])
                with Image.open(path) as im:
                    im.load()
                    if im.format!="PNG" or im.size!=(1024,1024) or item["model_id"]!=choices[0]["id"]:
                        raise ValueError("Result mismatch")
                digest=hashlib.sha256(path.read_bytes()).hexdigest()
                (work/(profile+".json")).write_text(json.dumps(dict(item,sha256=digest),indent=2),encoding="utf8")
                print("OK",profile,item["prompt_id"],digest,flush=True)
            except ValueError as err:
                print("STOP",profile,str(err)[:240],flush=True)
                failed.append(profile)
                if any(word in str(err).lower() for word in ("approval","timeout","connection")):
                    break
        if failed:
            raise SystemExit("Check before retry: "+", ".join(failed))
if __name__=="__main__":
    asyncio.run(main())

