"""Prepare two local JSON files. Never edit the agent's settings or existing profiles."""
import json
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parent
home = Path(os.environ.get("ANIMA_HOME", "~/anima")).expanduser().resolve()
exe = home / "bin-lowmem/sd-cli"
font = Path(os.environ.get("FURU_FONT", "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc")).expanduser().resolve()
models = {"--diffusion-model":"anima-q4.gguf", "--llm":"qwen3-q4.gguf",
          "--vae":"vae.safetensors", "--taesd":"taew.safetensors"}
missing = [str(p) for p in (exe, font, *(home / name for name in models.values())) if not p.is_file()]
if missing:
    sys.exit("Missing / 未配置（フォントは FURU_FONT で指定可）\n" + "\n".join(missing))
if not os.access(exe, os.X_OK) or not shutil.which("node"):
    sys.exit("Check sd-cli and Node.js / sd-cli の実行権限と Node.js の PATH を確認してください")
profile = ROOT / "anima.local.json"
snippet = ROOT / "mcp.local.json"
if any(p.exists() or p.is_symlink() for p in (profile, snippet)):
    sys.exit("Existing settings preserved / 既存設定を保護しました。SETUP.md に従って差分だけ確認してください")
args = [item for opt, name in models.items() for item in (opt, str(home / name))]
args.extend(["--lora-model-dir", str(home / "loras"), "--mmap", "--attn-type", "flash",
             "--steps", "4", "--cfg-scale", "1", "--sampling-method", "euler",
             "--scheduler", "beta", "-t", "2", "--negative-prompt",
             "text, letters, alphabet, speech balloon, word balloon, caption box, watermark, signature, logo"])
config = {"executable": str(exe), "args": args, "loras": {}}
if (home / "snapref_v3.safetensors").is_file():
    config["snapRefArgs"] = ["-r", "{ref}", "--snapref", str(home / "snapref_v3.safetensors")]
env = {"FURU_WORKS": str(Path.home() / ".furu-muse/works"),
       "FURU_ANIMA_PROFILE": str(profile), "FURU_FONT": str(font),
       "SD_SNAPREF_CACHE": str(home / "refs/cache"),
       "PATH": os.pathsep.join([str(Path(shutil.which("node")).parent), "/usr/local/bin", "/usr/bin", "/bin"])}
server = {"command": sys.executable, "args": ["-B", str(ROOT / "server.py")], "env": env}
os.umask(0o077)
for dest, data in [(profile, config), (snippet, {"mcpServers": {"furu-4koma": server}})]:
    with dest.open("x", encoding="utf8") as out:
        json.dump(data, out, indent=2, ensure_ascii=False)
print("Ready to register / mcp.local.json の furu-4koma を既存の MCP 設定に追加してください")
