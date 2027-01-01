"""Deterministic layout worker. Receives validated data via stdin, never a command line."""
import json
import os
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter

WHITE, BLACK = 'white', 'black'
PAGE = (2480, 3508)
SNS = (1080, 1528)
MARGIN = 24
GUTTER = 12
TITLE_END = 246
FRAME_END = 3390
Image.MAX_IMAGE_PIXELS = 16_777_216


@lru_cache(maxsize=96)
def font(size):
    choices = [os.environ.get('FURU_FONT'), '/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc',
               '/usr/share/fonts/truetype/fonts-japanese-mincho.ttf', 'C:/Windows/Fonts/yumin.ttf',
               'C:/Windows/Fonts/msmincho.ttc', '/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf']
    for path in filter(None, choices):
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    raise ValueError('日本語フォントを FURU_FONT に設定してください')


def read_png(path):
    with Image.open(path, formats=['PNG']) as src:
        if src.width * src.height > Image.MAX_IMAGE_PIXELS or src.is_animated:
            raise ValueError('静止PNGの寸法を確認してください')
        src.load()
        result = Image.new('RGB', src.size, WHITE)
        rgba = src.convert('RGBA')
        result.paste(rgba, mask=rgba.getchannel('A'))
        return result


def center(draw, x, y, string, face, **kwargs):
    l, t, r, b = draw.textbbox((0, 0), string, font=face)
    draw.text((round(x-(l+r)/2), round(y-(t+b)/2)), string, font=face, fill=BLACK, **kwargs)


def heading(draw, text, cx, cy, span, maximum):
    if not text:
        return
    for size in range(maximum, 17, -2):
        face = font(size)
        if '\n' not in text and draw.textlength(text, face) <= span-12:
            center(draw, cx, cy, text, face)
            return
    raise ValueError('題字または欄外表記が長すぎます')


def wrap(text, limit):
    lines = []
    for para in text.split('\n'):
        while len(para) > limit:
            end = limit
            while end > 1 and (para[end] in '。、，．！？）」』】' or para[end-1] in '（「『【'):
                end -= 1
            lines.append(para[:end])
            para = para[end:]
        lines.append(para)
    return lines


def fit(d, width, height):
    horizontal = d.get('orientation') == 'horizontal'
    for size in range(58, 25, -2):
        step, leading = int(size*1.09), int(size*1.28)
        along, across = (width, height) if horizontal else (height, width)
        cells = int((along-size*1.12)//step)
        if cells < 1:
            continue
        lines = wrap(d['text'], cells)
        span = max(map(len, lines))*step
        breadth = len(lines)*leading
        if breadth+size*1.12 <= across:
            w, h = (span, breadth) if horizontal else (breadth, span)
            return lines, size, step, leading, w+size, h+size
    raise ValueError('文字が収まりません。改行・コマの幅・台詞数を確認してください')


def vertical_glyph(canvas, draw, x, y, c, size):
    if c in '。、，．':
        # Horizontal font advances include empty space. Align only the painted pixels.
        mask = Image.new('L', (size*3, size*3))
        ImageDraw.Draw(mask).text((size, size), c, fill=255, font=font(size))
        bounds = mask.getbbox()
        if not bounds:
            raise ValueError(f'句読点 {c} の字面がありません。フォントを確認してください')
        ink = mask.crop(bounds)
        margin = max(1, round(size/12))
        right = round(x+size/2)-margin
        top = round(y-size/2)+margin
        canvas.paste(BLACK, (right-ink.width, top), ink)
        return
    elif c in 'ゃゅょぁぃぅぇぉっァィゥェォャュョッ':
        x += size*.08
        y -= size*.07
    if c in 'ー…‥―–〜～「」『』（）【】－':
        # A rotated glyph tile keeps Japanese brackets and long vowels vertical without RAQM.
        glyph = Image.new('L', (size*2, size*2), 255)
        center(ImageDraw.Draw(glyph), size, size, c, font(size))
        canvas.paste(BLACK, (round(x-size), round(y-size), round(x+size), round(y+size)),
                     ImageOps.invert(glyph.transpose(Image.Transpose.ROTATE_270)))
    else:
        center(draw, x, y, c, font(size))


def intersects(a, b):
    return max(0, min(a[2], b[2])-max(a[0], b[0])) * max(0, min(a[3], b[3])-max(a[1], b[1]))


def placements(voices, w, h, rtl, faces, inset_top=0, inset_bottom=0):
    '''Assign explicit requests first. Preserve the old lanes for unmarked panels.'''
    if not voices:
        return []
    near, far = 34+inset_top, h-34-inset_bottom
    width = (w-44)//len(voices)
    box_w, box_h = width-16, int((h-inset_top-inset_bottom)*.70)-38
    if not faces and not any('balloonPosition' in d for d in voices):
        lanes = reversed(range(len(voices))) if rtl else range(len(voices))
        return [((22+i*width, near, box_w, box_h), None) for i in lanes]

    avoid = [(r['x']*w, r['y']*h, (r['x']+r['w'])*w, (r['y']+r['h'])*h) for r in faces]
    taken = []
    boxes = [None]*len(voices)
    sizes = [fit(d, box_w, box_h)[-2:] for d in voices]

    def clear(rect):
        area = (rect[2]-rect[0])*(rect[3]-rect[1])
        return all(intersects(rect, f) <= .02*min(area, (f[2]-f[0])*(f[3]-f[1])) for f in avoid)

    def priority(i):
        # Reserve usable requests before placing any displaced or automatic balloons.
        pos = voices[i].get('balloonPosition')
        if not pos:
            return 2
        bw, bh = sizes[i]
        x = 22 if pos.endswith('left') else 22+width*len(voices)-bw
        y = near if pos.startswith('top') else far-bh
        return 0 if clear((x,y,x+bw,y+bh)) else 1

    ranks = [priority(i) for i in range(len(voices))]
    reserved = set()
    for i, rank in enumerate(ranks):
        if rank == 0:
            corner = voices[i]['balloonPosition']
            if corner in reserved:
                ranks[i] = 1
            reserved.add(corner)
    for i in sorted(range(len(voices)), key=ranks.__getitem__):
        d = voices[i]
        bw, bh = sizes[i]
        preferred = d.get('balloonPosition')
        sides = ['right', 'left'] if rtl else ['left', 'right']
        order = [v+'-'+s for v in ('top', 'bottom') for s in sides]
        if preferred:
            order.remove(preferred)
            order.insert(0, preferred)
        choices = []
        # Keep each candidate in one lane so a free lane always remains.
        for pos in order:
            right = pos.endswith('right')
            lane = len(voices)-1 if right else 0
            y = near if pos.startswith('top') else far-bh
            for offset in range(len(voices)):
                slot = lane-offset if right else lane+offset
                x = 22+slot*width+(width-bw if right else 0)
                rect = (x, y, x+bw, y+bh)
                if any(intersects((x-12,y-12,x+bw+12,y+bh+12), other) for other in taken):
                    continue
                overlap = sum(intersects(rect, f) for f in avoid)
                # Allow grazing contact up to 2% of the smaller area for a requested corner.
                grazing = preferred == pos and offset == 0 and clear(rect)
                choices.append((0 if grazing else overlap, offset, order.index(pos), rect))
        # If the faces fill all corners, try clear space along the middle of a lane.
        if min(choices)[0] > 0:
            for slot in range(len(voices)):
                x = 22+slot*width+(width-bw)//2
                for y in (near, far-bh, (near+far-bh)//2):
                    rect = (x, y, x+bw, y+bh)
                    if not any(intersects((x-12,y-12,x+bw+12,y+bh+12), r) for r in taken):
                        choices.append((sum(intersects(rect,f) for f in avoid),len(voices),slot,rect))
        _, _, _, rect = min(choices)
        taken.append(rect)
        x, y, _, _ = rect
        boxes[i] = ((x-(box_w-bw)//2, y, box_w, box_h), rect)
    return [(box, avoid+[r for r in taken if r != rect]) for box, rect in boxes]


def near_speakers(voices, boxes, actors, faces, w, h, rtl):
    """Move only in-panel speech. Reserve captions, faces, other balloons and reading order."""
    targets={a['name']:(round(a['mouth'][0]*w),round(a['mouth'][1]*h))
             for a in actors if a.get('mouth') is not None}
    protected=[(r['x']*w,r['y']*h,(r['x']+r['w'])*w,(r['y']+r['h'])*h) for r in faces]
    rects=[balloon_rect(d,box) for d,(box,_) in zip(voices,boxes,strict=True)]
    result=list(boxes)
    tips=[]
    def distance(r,tx,ty):
        return max(r[0]-tx,tx-r[2],0)**2+max(r[1]-ty,ty-r[3],0)**2
    for i,d in enumerate(voices):
        speaker=d.get('speaker')
        if (d.get('letteringKind')=='caption' or d.get('offscreen') or d.get('members') or
                speaker not in targets or not d.get('nearSpeaker',bool(faces) and not d.get('balloonPosition'))):
            continue
        tx,ty=targets[speaker]
        face=min(protected,key=lambda f:distance(f,tx,ty),default=None)
        if face is None or distance(face,tx,ty)>(min(w,h)*.12)**2:
            # An unmarked face cannot be inferred from a speaker name.
            continue
        old=rects[i]
        bw,bh=old[2]-old[0],old[3]-old[1]
        others=rects[:i]+rects[i+1:]
        candidates=[]
        gap=max(52,min(116,round(min(w,h)*.095)))
        for pad in (gap,gap//2):
            for x in (round(face[2])+pad,round(face[0])-pad-bw,tx-bw//2):
                for y in (ty-round(.68*bh),ty-bh//2,round(face[1])-pad-bh,round(face[3])+pad):
                    x0=min(max(22,x),w-22-bw)
                    y0=min(max(34,y),h-34-bh)
                    rect=(x0,y0,x0+bw,y0+bh)
                    if any(intersects((x0-14,y0-14,x0+bw+14,y0+bh+14),r) for r in protected+others+tips):
                        continue
                    # Preserve dialogue order even when two people exchange sides.
                    cx=x0+bw/2
                    if any((cx-(r[0]+r[2])/2)*(j-i)*(1 if rtl else -1)<0
                           for j,r in enumerate(rects) if j!=i and voices[j].get('letteringKind')!='caption'):
                        continue
                    dist=distance(rect,tx,ty)
                    if dist>=distance(old,tx,ty):
                        continue
                    tail=directed_tail(rect,(tx,ty),protected+others,(w,h),close=True)
                    if not tail or distance(rect,*tail[1])<24**2:
                        continue
                    side=d.get('balloonPosition','')
                    wrong=bool(side) and ((cx>tx)!=side.endswith('right'))
                    score=dist**.5+abs(y0+.68*bh-ty)*.45+abs(pad-gap)*1.4+wrong*gap
                    candidates.append((score,rect,tail))
        if candidates:
            _,rect,tail=min(candidates)
            xs,ys=zip(*tail)
            tips.append((min(xs)-2,min(ys)-2,max(xs)+2,max(ys)+2))
            left,top=rect[:2]
            rects[i]=rect
            _,_,width,height=boxes[i][0]
            result[i]=((left-(width-bw)//2,top,width,height),None)
    return [(box,protected+rects[:i]+rects[i+1:]) for i,(box,_) in enumerate(result)]



def legacy_tail(rect, target, obstacles):
    # Preserve the exact geometry of manuscripts predating book metadata.
    left, top, right, bottom = rect
    cx, bw = (left+right)//2, right-left
    tx, ty = target
    tail = ty > bottom+10
    tip = None
    if tail:
        base = cx+max(-bw*.25, min(bw*.25, (tx-cx)*.32))
        tip = (round(base+(tx-base)*min(.6, 120/(ty-bottom))), min(ty,bottom+120))
    upward = (obstacles is not None and ty < top-10)
    if upward:
        base = cx+max(-bw*.25, min(bw*.25, (tx-cx)*.32))
        tip = (round(base+(tx-base)*min(.6, 120/(top-ty))), max(ty,top-120))
    if tip and obstacles:
        edge = top if upward else bottom
        extent = (min(base-20,tip[0]), min(edge,tip[1]), max(base+20,tip[0]), max(edge,tip[1]))
        if any(intersects(extent, r) for r in obstacles):
            tip = None
    if tip:
        anchor = top+24 if upward else bottom-24
        return (base-20,anchor), tip, (base+20,anchor)
    return None


def directed_tail(rect, target, obstacles, canvas_size, *, close=False):
    '''Return a triangle joined to the side facing the mouth, clear of protected areas.'''
    left, top, right, bottom = rect
    tx, ty = target
    cx, cy = (left+right)//2, (top+bottom)//2
    dx = max(left-tx, tx-right, 0)
    dy = max(top-ty, ty-bottom, 0)
    # Try the other facing edge if an obstacle blocks a diagonal pointer.
    for horizontal in (dx > dy, dx <= dy):
        distance = dx if horizontal else dy
        if not distance:
            continue
        if horizontal:
            edge, mid, span, across = (right if tx>cx else left), cy, bottom-top, ty
            sign = 1 if tx>cx else -1
        else:
            edge, mid, span, across = (bottom if ty>cy else top), cx, right-left, tx
            sign = 1 if ty>cy else -1
        base = round(mid+max(-span*.23, min(span*.23, (across-mid)*.35)))
        half = min(21, span//6)
        def point(out, side):
            axis = edge+sign*out
            return (axis,side) if horizontal else (side,axis)
        # Try nearby attachment points before shortening a pointer at an obstruction.
        limit = max(0,span//2-half-10)
        bases = dict.fromkeys([base, mid+limit, mid-limit, mid, mid+limit//2, mid-limit//2])
        if close:
            # Prefer an attachment level with the mouth over a long oblique spike.
            bound=min(limit,round(span*.30))
            bases=[mid+max(-bound,min(bound,across-mid)),base,mid]
        for length in range(min(120,distance), 2, -1):
            for start in bases:
                end = round(start+(across-start)*length/distance)
                tip = point(length,end)
                if not (12<=tip[0]<canvas_size[0]-12 and 12<=tip[1]<canvas_size[1]-12):
                    continue
                xs, ys = zip(point(0,start-half),point(0,start+half),tip)
                bounds = (min(xs)-1,min(ys)-1,max(xs)+1,max(ys)+1)
                if not any(intersects(bounds, f) for f in obstacles):
                    return point(-18,start-half),tip,point(-18,start+half)
    return None


def balloon_rect(d, box):
    x, y, w, h = box
    bw, bh = fit(d,w,h)[-2:]
    left = x+(w-bw)//2
    return left, y, left+bw, y+bh


def balloon(canvas, d, box, target, obstacles=None, *, legacy=False, close=False):
    x, y, w, h = box
    lines, size, step, leading, bw, bh = fit(d, w, h)
    left, top = x+(w-bw)//2, y
    right, bottom = left+bw, top+bh
    cx, cy = (left+right)//2, (top+bottom)//2
    draw = ImageDraw.Draw(canvas)
    caption = d.get('letteringKind') == 'caption'
    stroke = 4 if caption else 6
    radius = 0 if caption else min(size, bw//3, bh//3)
    # Outline the union once. A line drawn over a rounded corner can leave a pinhole.
    triangle = None
    if not caption and not d.get('offscreen'):
        rect = (left,top,right,bottom)
        triangle = (legacy_tail(rect, target, obstacles) if legacy else
                    directed_tail(rect, target, obstacles or [], canvas.size, close=close))
    tip = triangle[1] if triangle else None
    x0 = min(left,tip[0] if tip else left)-stroke
    x1 = max(right,tip[0] if tip else right)+stroke
    y0 = min(top, tip[1] if tip else top)-stroke
    y1 = max(bottom, tip[1] if tip else bottom)+stroke
    mask = Image.new('L',(x1-x0+1,y1-y0+1))
    pen = ImageDraw.Draw(mask)
    pen.rounded_rectangle((left-x0,top-y0,right-x0,bottom-y0),radius,fill=255)
    if triangle:
        pen.polygon([(u-x0,v-y0) for u,v in triangle],fill=255)
    canvas.paste(BLACK,(x0,y0),mask)
    canvas.paste(WHITE,(x0,y0),mask.filter(ImageFilter.MinFilter(stroke*2+1)))
    if d.get('offscreen') and not caption:
        draw.rounded_rectangle((left+10,top+10,right-10,bottom-10),max(1,radius-8),outline=BLACK,width=2)
    for col, line in enumerate(lines):
        if d.get('orientation')=='horizontal':
            center(draw, cx, cy+(col-(len(lines)-1)/2)*leading, line, font(size))
        else:
            for row, c in enumerate(line):
                vertical_glyph(canvas, draw, cx+((len(lines)-1)/2-col)*leading, top+size//2+step//2+row*step, c, size)


def panel_box(rect, has_title):
    """Map normalized edges to exclusive pixel bounds. Round shared edges only once."""
    def axis(start, length, near, far):
        scale = far - near + GUTTER
        def edge(value):
            # Suppress floating-point noise at half pixels for adjacent rectangles.
            return near + round(round(value * scale, 6))
        return edge(start), edge(start + length) - GUTTER

    left, right = axis(rect['x'], rect['w'], MARGIN, PAGE[0] - MARGIN)
    top, bottom = axis(rect['y'], rect['h'], TITLE_END if has_title else MARGIN, FRAME_END)
    return left, top, right, bottom


def draw_footer(draw, footer):
    """Anchor credits to the frame edges and reserve space for the actual center text."""
    mid = PAGE[0] // 2
    cy = (FRAME_END + PAGE[1]) // 2
    gap = 24

    def line(key, start, end):
        text = footer.get(key)
        if not text:
            return None
        for size in range(36, 17, -1):
            face = font(size)
            l, t, r, b = draw.textbbox((0, 0), text, font=face)
            width, height = r-l, b-t
            if '\n' in text or width > end-start or height > PAGE[1]-FRAME_END-2*MARGIN:
                continue
            x = {'left': start, 'center': mid-width//2, 'right': end-width}[key]
            draw.text((x-l, cy-height//2-t), text, font=face, fill=BLACK)
            return x, x+width
        raise ValueError(f'フッターの {key} が長すぎます。1行に収まるよう調整してください')

    number = line('center', mid-195, mid+195)
    left_end, right_start = (number[0]-gap, number[1]+gap) if number else (mid-gap//2, mid+gap//2)
    line('left', MARGIN, left_end)
    line('right', right_start, PAGE[0]-MARGIN)


def fitted_line(draw, text, top, bottom, maximum, align_right=False, outline=False):
    '''Measure ink including overhangs. Never truncate an author or cover credit.'''
    if not text:
        return
    for size in range(maximum, 5, -1):
        face = font(size)
        stroke = max(1,round(size*.065)) if outline else 0
        l, t, r, b = draw.textbbox((0, 0), text, font=face, stroke_width=stroke)
        width, height = r-l, b-t
        if width <= PAGE[0]-2*MARGIN and height <= bottom-top:
            x = PAGE[0]-MARGIN-width if align_right else (PAGE[0]-width)//2
            draw.text((x-l, top+(bottom-top-height)//2-t), text, font=face, fill=BLACK,
                      stroke_width=stroke, stroke_fill=WHITE)
            return
    raise ValueError('作者名または扉絵クレジットが長すぎます。短い1行を指定してください')


def page_labels(draw, ir):
    book = ir.get('book')
    first = not book or book['page'] == 1
    title = ir.get('title') if first else None
    author = book.get('author') if first and book else None
    if author:
        fitted_line(draw, title, 24, 158, 108)
        fitted_line(draw, author, 168, 226, 46, align_right=True)
    else:
        heading(draw, title, 1240, 132, 2260, 108)
    footer = ir['footer']
    if book and book['page'] < book['total']:
        draw_footer(draw, {'center': footer.get('center')})
    else:
        draw_footer(draw, footer)
    return bool(title or author)


def cover_labels(draw, ir):
    book = ir['book']
    fitted_line(draw, ir.get('title'), 70, 340, 168, outline=True)
    fitted_line(draw, book.get('author'), 3220, 3370, 74, align_right=True, outline=True)
    fitted_line(draw, book.get('coverCredit'), 3398, 3450, 46, outline=True)
    fitted_line(draw, ir['footer'].get('center'), 3456, 3500, 36, outline=True)


def reading_warnings(panel, rects):
    # Compare actual body centers, excluding tails and caption boxes.
    # Retain dialogue indices so a warning points directly to the manuscript.
    earlier = []
    for n, (d, (left, _, right, _)) in enumerate(zip(panel['dialogue'], rects, strict=True), 1):
        if d.get('letteringKind') == 'caption':
            continue
        center_x = (left+right)/2
        for prev, x in earlier:
            if center_x > x:
                yield (f"{panel['index']}コマ目：台詞{n}の吹き出しが台詞{prev}より右にあります。"
                       "右読みの発話順を確認してください。")
        earlier.append((n,center_x))


def project_faces(panel, source, size, warnings):
    """Match ImageOps.fit's crop in normalized source coordinates."""
    sw, sh = source
    w, h = size
    ax, ay = panel.get('cropAnchor', [.5, .5])
    scale = max(w/sw, h/sh)
    cw, ch = w/(sw*scale), h/(sh*scale)
    x, y = ax*(1-cw), ay*(1-ch)
    result = []
    for n, f in enumerate(panel.get('faceAvoid', []), 1):
        if f.get('space') != 'source':
            result.append(dict(f, number=n))
            continue
        left, top = max(x, f['x']), max(y, f['y'])
        right = min(x+cw, f['x']+f['w'])
        bottom = min(y+ch, f['y']+f['h'])
        visible = max(0, right-left)/f['w'] * (max(0, bottom-top)/f['h'])
        if visible <= .8 + 1e-9:
            warnings.append(f"{panel['index']}コマ目：原画の顔保護範囲{n}が切り抜きで"
                            f"{1-visible:.0%}欠けます。cropAnchor または枠の比率を見直してください。")
        if right > left and bottom > top:
            result.append(dict(number=n, x=(left-x)/cw, y=(top-y)/ch, w=(right-left)/cw, h=(bottom-top)/ch))
    return result


def free_position(old, obstacles, bounds, order, centers):
    """Sweep integer body origins. Free intervals only change at obstacle edges."""
    from math import ceil, floor
    x0, y0, r, b = old
    bw, bh = r-x0, b-y0
    left, top, right, bottom = bounds
    right -= bw
    bottom -= bh
    if right < left or bottom < top:
        return None
    # Each obstacle excludes an inclusive interval of possible origins on each axis.
    regions = [(floor(l-bw)+1, ceil(r)-1, floor(t-bh)+1, ceil(b)-1)
               for l,t,r,b in obstacles]
    xs = {left, right, x0, (left+right)//2}
    for center in centers:
        xs.update((floor(center-bw/2), ceil(center-bw/2)))
    for l, r, _, _ in regions:
        xs.update((l-1, r+1))
    best = None
    for x in xs:
        if not left <= x <= right:
            continue
        y = top
        for lo, hi in sorted((t,b) for l,r,t,b in regions if l <= x <= r) + [(bottom+1,bottom+1)]:
            if y > bottom:
                break
            if lo > y:
                new_y = min(max(y,y0),lo-1,bottom)
                score = (order(x+bw/2), (x-x0)**2+(new_y-y0)**2, x, new_y)
                if best is None or score < best:
                    best = score
            y = max(y,hi+1)
    if best is not None:
        x,y = best[-2:]
        return (x,y,x+bw,y+bh)


def final_boxes(panel, voices, boxes, faces, w, h, rtl, upper, lower, warnings):
    """Check actual bodies after speaker placement, including fixed caption bodies."""
    if not faces or not boxes:
        return boxes
    # Remove binary roundoff at pixel boundaries (e.g. (.2+.1)*1000).
    protected = [(round(f['x']*w,8), round(f['y']*h,8),
                  round((f['x']+f['w'])*w,8), round((f['y']+f['h'])*h,8)) for f in faces]
    rects = [balloon_rect(d,box) for d,(box,_) in zip(voices,boxes,strict=True)]
    bounds = (22,34+upper,w-22,h-34-lower)
    # Pillow paints both endpoints. Use half-open pixel extents for the ink.
    def ink(rect):
        l,t,r,b = rect
        return l,t,r+1,b+1

    def overlaps(rect):
        return any(intersects(ink(rect),f) > 0 for f in protected)

    # Revisit a blocked balloon if another one vacated its only safe slot.
    for _ in voices:
        changed = False
        for i,old in enumerate(rects):
            if not overlaps(old):
                continue
            def order(cx):
                if voices[i].get('letteringKind') == 'caption':
                    return 0
                return sum((cx-(r[0]+r[2])/2)*(j-i)*(1 if rtl else -1) < 0
                           for j,r in enumerate(rects) if i!=j and voices[j].get('letteringKind')!='caption')
            occupied = [(l-12,t-12,r+12,b+12) for j,(l,t,r,b) in enumerate(rects) if j!=i]
            # Expand the forbidden origin range for the inclusive right/bottom pixel.
            avoid = [(l-1,t-1,r,b) for l,t,r,b in protected]
            centers = [(r[0]+r[2])/2 for j,r in enumerate(rects) if j != i]
            new = free_position(old, avoid+occupied, bounds, order, centers)
            if new is not None:
                rects[i] = new
                changed = True
        if not changed:
            break

    result = []
    captions = len(panel.get('captions',[]))
    for i, ((box,_),r) in enumerate(zip(boxes,rects,strict=True)):
        _,_,width,height = box
        box = (r[0]-(width-(r[2]-r[0]))//2, r[1], width, height)
        actual = balloon_rect(voices[i],box)
        hits = [str(faces[j].get('number',j+1)) for j,f in enumerate(protected)
                if intersects(ink(actual),f)>0]
        if hits:
            label = f'地の文{i+1}' if i<captions else f'台詞{i+1-captions}'
            warnings.append(f"{panel['index']}コマ目：{label}が顔保護範囲{','.join(hits)}と重なります。"
                            "現在の大きさと他の文字の位置では回避できません。改行・切り抜き・保護範囲を確認してください。")
        result.append((box,protected+rects[:i]+rects[i+1:]))
    return result



def compose(ir, sources, folder):
    page = Image.new('RGB', PAGE, WHITE)
    draw = ImageDraw.Draw(page)
    warnings = []
    book = ir.get('book')
    cover = bool(book and book['hasCover'] and book['page']==1)
    has_title = False if cover else page_labels(draw, ir)
    for panel, path in zip(ir['panels'], sources, strict=True):
        l, t, right, bottom = (0, 0, *PAGE) if cover else panel_box(panel['rect'], has_title)
        w, h = right-l, bottom-t
        art = read_png(path)
        if ir['page'].get('colorMode') == 'monochrome' or panel.get('colorMode') == 'monochrome':
            art = ImageOps.grayscale(art).convert('RGB')
        tile = ImageOps.fit(art, (w,h), method=Image.Resampling.LANCZOS,
                            centering=tuple(panel.get('cropAnchor',[.5,.5])))
        voices = [dict(text=c, letteringKind='caption') for c in panel.get('captions',[])] + panel['dialogue']
        mouths = {a['name']:a.get('mouth',[.5,.77]) for a in panel['actors']}
        # Reserve only the occupied cover text bands. Mouth and face coordinates
        # still refer to the full image, including the space behind those bands.
        upper = 340 if cover and ir.get('title') else 0
        lower = 0
        if cover:
            if book.get('author'):
                lower = h-3220
            elif book.get('coverCredit'):
                lower = h-3398
            elif ir['footer'].get('center'):
                lower = h-3456
        faces = project_faces(panel, art.size, (w,h), warnings)
        boxes = placements(voices, w, h, ir['page']['readingOrder']=='rtl',
                           faces, upper, lower)
        original=boxes
        if not cover and faces and (book or any(d.get('nearSpeaker') for d in voices)):
            eligible=voices if book else [dict(d,nearSpeaker=d.get('nearSpeaker',False)) for d in voices]
            boxes=near_speakers(eligible,boxes,panel['actors'],faces,w,h,ir['page']['readingOrder']=='rtl')
        boxes = final_boxes(panel, voices, boxes, faces, w, h, ir['page']['readingOrder']=='rtl',
                            upper, lower, warnings)
        rects = [balloon_rect(d, box) for d,(box,_) in zip(voices,boxes,strict=True)]
        if ir['page']['readingOrder'] == 'rtl':
            warnings.extend(reading_warnings(panel, rects[len(panel.get('captions', [])):]))
        for i, (d, (box, obstacles)) in enumerate(zip(voices, boxes, strict=True)):
            mx,my = mouths.get(d.get('speaker'), [.5,.77])
            if book and obstacles is None:
                obstacles = rects[:i]+rects[i+1:]
            if upper:
                obstacles.append((0,0,w,upper))
            if lower:
                obstacles.append((0,h-lower,w,h))
            moved=box!=original[i][0]
            balloon(tile, d, box, (round(w*mx), round(h*my)), obstacles, legacy=not book and not moved, close=moved)
        if not cover:
            ImageDraw.Draw(tile).rectangle((0,0,w-1,h-1), outline=BLACK, width=9)
        page.paste(tile,(l,t))
    if cover:
        cover_labels(draw, ir)
    page.save(folder/'page.png',dpi=(300,300))
    page.resize(SNS,Image.Resampling.LANCZOS).save(folder/'sns.png')
    return warnings


if __name__=='__main__':
    data = json.load(sys.stdin.buffer)
    if 'image' in data:
        if list(read_png(data['image']).size) != data['size']:
            raise ValueError('生成PNGの寸法が不一致です')
    else:
        print(json.dumps(compose(data['ir'],data['sources'],Path(data['folder']))))
