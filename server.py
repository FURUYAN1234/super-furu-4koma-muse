"""Super FURU AI 4-koma System for Muse — stdio only."""
import base64
import json
from pathlib import Path
from typing import Annotated, Literal

from mcp.server.fastmcp import FastMCP
from mcp.types import CallToolResult, ImageContent, TextContent, ToolAnnotations
from pydantic import Field, StrictInt

from production import assemble, generate, comfy_settings
from comfy_client import models

app = FastMCP('Super FURU AI 4-koma System for Muse', log_level='WARNING')
app._mcp_server.version = Path(__file__).with_name('VERSION').read_text(encoding='utf8').strip()
LOCAL = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False)
Work = Annotated[str,Field(pattern=r'^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$')]


@app.tool(annotations=ToolAnnotations(readOnlyHint=True,destructiveHint=False,idempotentHint=True,openWorldHint=True))
def list_comfy_models(query: str = "") -> CallToolResult:
    """接続済みのPCで作画モデルを探す。ready は部品の確認結果。生成は行わない。"""
    items=models(comfy_settings(),query)
    result={"connected":True,"models":items,"ready":sum(i["ready"] for i in items)}
    return CallToolResult(structuredContent=result,content=[
        TextContent(type='text',text=json.dumps(result,ensure_ascii=False))])


@app.tool(annotations=LOCAL.model_copy(update={"openWorldHint":True}))
def generate_panel(work_id: Work, panel_ir: dict, size: tuple[StrictInt, StrictInt],
                   seed: StrictInt | None = None,
                   profile: Literal['sd-cli','anima-turbo','hakushi','wai','nova','qwen','comfyui'] = 'sd-cli',
                   model: str | None = None,
                   reference_id: Work | None = None) -> CallToolResult:
    """既定はVM内のAnima。明示したComfyUIプロファイルは専用PCに作画文を送る。任意の対応モデルは profile=comfyui と一覧の model ID を渡す。検証済みの index, rect, actors を含むコマと [幅,高さ] を渡す。参照ありは対応Qwenのみ。reference_id に作品直下の承認済みPNGの拡張子なしIDを指定すると画素もPCへ送る。PNGパス、版、seedを返す。"""
    result = generate(work_id, panel_ir, size, seed, profile, model, reference_id)
    return CallToolResult(structuredContent=result,content=[
        TextContent(type='text',text=json.dumps(result,ensure_ascii=False))])


@app.tool(annotations=LOCAL)
def assemble_page(work_id: Work, ir: dict) -> CallToolResult:
    """扉絵1枚または本編4〜8コマと台詞を組版。本文は自動で段の空白を詰める。page.layoutMode=rows で layoutRows の幅・高さの比を指定できる。再作画せずA4・SNSのパスとチャット用画像を返す。"""
    result=assemble(work_id, ir)
    return CallToolResult(structuredContent=result,content=[
        TextContent(type='text',text=json.dumps(result,ensure_ascii=False)),
        ImageContent(type='image',mimeType='image/png',
                     data=base64.b64encode(Path(result['sns']).read_bytes()).decode('ascii'))])


if __name__=='__main__':
    app.run(transport='stdio')
