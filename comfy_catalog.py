"""Inventory the active ComfyUI loaders. Never load model code or browse arbitrary paths."""
import json
import re
import unicodedata
from pathlib import Path
from comfy_profiles import MODELS, workflow

def options(info, node, field):
    spec=info.get(node,{}).get("input",{}).get("required",{}).get(field,[])
    if not spec:
        return []
    if isinstance(spec[0],list):
        return spec[0]
    return spec[1].get("options",[]) if len(spec)>1 else []


def local_file(roots, folder, name):
    parts=name.replace("\\","/").split("/")
    if any(s in ("",".","..") or ":" in s or not s.isprintable() for s in parts):
        return None
    folders={"diffusion_models":("unet","diffusion_models"),"text_encoders":("text_encoders","clip")}.get(folder,(folder,))
    for root in roots:
        for sub in folders:
            f=root/sub/Path(*parts)
            if f.is_file() and f.stat().st_size:
                return f
    return None


def family(f, folder):
    if folder=="diffusion_models" and f.name==MODELS["qwen"]:
        with f.open("rb") as fp:
            return "qwen" if fp.read(4)==b"GGUF" else None
    if f.suffix.lower()!=".safetensors":
        return None
    with f.open("rb") as fp:
        n=int.from_bytes(fp.read(8),"little")
        if not 2<n<=16777216:
            return None
        h=json.loads(fp.read(n))
        if not isinstance(h,dict):
            return None
        end=max((v["data_offsets"][1] for k,v in h.items() if k!="__metadata__"),default=0)
        if end+n+8!=f.stat().st_size:
            return None
    if folder=="checkpoints":
        shape=h.get("model.diffusion_model.input_blocks.0.0.weight",{}).get("shape")
        if shape!=[320,4,3,3] or not any(k.startswith("first_stage_model.") for k in h):
            return None
        dim=next((v["shape"][-1] for k,v in h.items() if k.endswith(".attn2.to_k.weight")),None)
        if dim==2048 and any(k.startswith("conditioner.embedders.") for k in h):
            return "sdxl"
        if dim==768 and any(k.startswith("cond_stage_model.") for k in h):
            return "sd15"
    if folder=="diffusion_models" and any(k.endswith("x_embedder.proj.1.weight") and v["shape"]==[2048,68] for k,v in h.items()) and any("llm_adapter.blocks." in k for k in h):
        return "anima-turbo" if "turbo" in f.name.lower() else "anima"
    return None


def inventory(info, roots):
    entries=[]
    seen=set()
    for loader,field,folder in (("CheckpointLoaderSimple","ckpt_name","checkpoints"),
                                 ("UNETLoader","unet_name","diffusion_models"),
                                 ("UnetLoaderGGUF","unet_name","diffusion_models")):
        for name in options(info,loader,field):
            key=folder+"/"+name.replace("\\","/")
            if key in seen:
                continue
            seen.add(key)
            item=dict(id=key,name=name,ready=False,reference=False,missing=[],family=None)
            entries.append(item)
            try:
                f=local_file(roots,folder,name)
                if not f:
                    item["missing"].append("model file")
                    continue
                kind=family(f,folder)
                if not kind:
                    item["missing"].append("unsupported architecture or layout")
                    continue
                item["family"]=kind
                item["aliases"]=[k for k,v in MODELS.items() if v==f.name]
                graph=workflow(key,"check",[512,512],0,selected=item)
                for node in graph.values():
                    cls=node["class_type"]
                    if cls not in info:
                        item["missing"].append(cls)
                        continue
                    for arg,sub in (("clip_name","text_encoders"),("vae_name","vae"),("unet_name","diffusion_models"),("ckpt_name","checkpoints")):
                        value=node["inputs"].get(arg)
                        if value and (value not in options(info,cls,arg) or not local_file(roots,sub,value)):
                            item["missing"].append(value)
                item["ready"]=not item["missing"]
                if kind=="qwen" and item["ready"]:
                    inputs=info["TextEncodeQwenImage21"].get("input",{})
                    images=inputs.get("required",{}).get("images",[])
                    item["reference"]=bool("LoadImage" in info and "vae" in inputs.get("optional",{})
                        and len(images)>1 and "image_1" in images[1].get("template",{}).get("names",[]))
            except (ValueError,KeyError,TypeError,IndexError,AttributeError,OSError,RecursionError):
                item["missing"].append("unreadable model")
    return entries


def norm(s):
    return re.sub(r"[^\w]+|_","",unicodedata.normalize("NFKC",s).casefold())


def matches(items, query):
    if not query.strip():
        return items
    exact=[i for i in items if i["id"]==query]
    if exact or "/" in query or chr(92) in query:
        return exact
    query=unicodedata.normalize("NFKC",query).strip()
    query=re.sub(r"^.*?comfy\s*ui\s*(?:の|で)?\s*","",query,flags=re.I)
    query=re.sub(r"(?:モデル|もでる)?\s*(?:で(?:生成|作画|描|書|作|お願い).*|を使.*|を指定.*)$","",query).strip(" 「」『』")
    key=norm(query)
    key={"ノヴァ":"nova","ノバ":"nova","アニマ":"anima","アニマターボ":"animaturbo","白紙":"hakushi","ノバアニメxl":"novaanimexl"}.get(key,key)
    if key=="novaanimexlilv110":
        key="nova"
    if key in ("qwenimage21turbo","qwenimage21turbogguf"):
        return [x for x in items if "qwen" in x.get("aliases",[])]
    if not key:
        return []
    for test in (lambda x:query==x["id"],
                 lambda x:key in [norm(a) for a in x.get("aliases",[]) if a not in ("wai","qwen")],
                 lambda x:key in (norm(x["name"]),norm(Path(x["name"]).stem)),
                 lambda x:key in norm(x["name"]) or key==norm(x.get("family") or "")):
        found=[i for i in items if test(i)]
        if found:
            return found
    return []


def resolve(items,query):
    found=matches(items,query)
    if len(found)!=1:
        raise ValueError("Model not found or ambiguous. Use list_comfy_models and select one id.")
    if not found[0]["ready"]:
        raise ValueError("Unavailable: "+", ".join(found[0]["missing"]))
    return found[0]

