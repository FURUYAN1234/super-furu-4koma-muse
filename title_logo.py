"""Place an approved transparent title PNG using the current work's selected drawings."""
import json
from pathlib import Path
import sys
import tempfile
from PIL import Image, ImageOps
from production import folder, normalize, source
from lettering import compose, PAGE, SNS

def place(work_id, manuscript, logo):
    prepared = normalize(manuscript)
    ir = prepared['ir']
    book = ir.get('book', {})
    if book.get('page') != 1 or not (ir.get('title') or '').strip():
        raise ValueError('題名と book のある先頭ページを指定してください')
    with Image.open(logo, formats=['PNG']) as img:
        if img.width * img.height > 16_777_216:
            raise ValueError('ロゴが大きすぎます')
        mark = img.convert('RGBA')
    alpha = mark.getchannel('A')
    if not alpha.getbbox() or alpha.getextrema()[0] != 0:
        raise ValueError('透明な背景と見える題字のある PNG が必要です')
    mark = mark.crop(alpha.getbbox())
    if ir['page'].get('colorMode') == 'monochrome':
        gray = ImageOps.grayscale(mark)
        gray.putalpha(mark.getchannel('A'))
        mark = gray
    top, bottom = (70,340) if book['hasCover'] else (24,158 if book.get('author') else 222)
    mark.thumbnail((2260, bottom-top), Image.Resampling.LANCZOS)
    work = folder(work_id)
    sources = [source(work, panel) for panel in ir['panels']]
    out = Path(tempfile.mkdtemp(dir=work, prefix='logo-'))
    # Reserve the normal title band, drawing no glyphs in it.
    warnings = prepared['warnings'] + compose(dict(ir, title='\u3000'), sources, out)
    with Image.open(out/'page.png') as im:
        page = im.convert('RGB')
    page.paste(mark, ((PAGE[0]-mark.width)//2, (top+bottom-mark.height)//2), mark.getchannel('A'))
    page.save(out/'page.png', dpi=(300,300))
    page.resize(SNS,Image.Resampling.LANCZOS).save(out/'sns.png')
    (out/'ir.json').write_text(json.dumps(manuscript,ensure_ascii=False),encoding='utf8')
    mark.save(out/'title.png')
    return {'page': str(out/'page.png'), 'sns': str(out/'sns.png'), 'warnings': warnings}

if __name__ == '__main__':
    if len(sys.argv)!=4:
        sys.exit('title_logo.py WORK_ID manuscript.json approved-logo.png')
    print(json.dumps(place(sys.argv[1], json.loads(Path(sys.argv[2]).read_text(encoding='utf8')),
                           sys.argv[3]), ensure_ascii=False))
