"""Super FURU AI 4-koma System for Muse — stdio only."""
import base64
import json
from pathlib import Path
from typing import Annotated

from mcp.server.fastmcp import FastMCP
from mcp.types import CallToolResult, ImageContent, TextContent, ToolAnnotations
from pydantic import Field, StrictInt

from production import assemble, generate

app = FastMCP('Super FURU AI 4-koma System for Muse', log_level='WARNING')
app._mcp_server.version = Path(__file__).with_name('VERSION').read_text(encoding='utf8').strip()
LOCAL = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False)
Work = Annotated[str,Field(pattern=r'^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$')]


@app.tool(annotations=LOCAL)
def generate_panel(work_id: Work, panel_ir: dict, size: tuple[StrictInt, StrictInt],
                   seed: StrictInt | None = None) -> CallToolResult:
    """VM内のAnimaで1コマを作画。検証済みの index, rect, actors を含むコマと [幅,高さ] を渡す。PNGパス、版、seedを返す。"""
    result = generate(work_id, panel_ir, size, seed)
    return CallToolResult(structuredContent=result,content=[
        TextContent(type='text',text=json.dumps(result,ensure_ascii=False))])


@app.tool(annotations=LOCAL)
def assemble_page(work_id: Work, ir: dict) -> CallToolResult:
    """扉絵1枚または本編4〜8コマと台詞を組版。再作画せずA4・SNSのパスとチャット用画像を返す。"""
    result=assemble(work_id, ir)
    return CallToolResult(structuredContent=result,content=[
        TextContent(type='text',text=json.dumps(result,ensure_ascii=False)),
        ImageContent(type='image',mimeType='image/png',
                     data=base64.b64encode(Path(result['sns']).read_bytes()).decode('ascii'))])


if __name__=='__main__':
    app.run(transport='stdio')
