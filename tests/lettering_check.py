"""Pixel checks using the same Pillow interpreter and fonts as the renderer."""
from pathlib import Path
import json
import sys

from PIL import Image, ImageChops, ImageDraw, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lettering import compose, draw_footer, font, panel_box, vertical_glyph
from production import normalize


def cells(out):
    specimen = Image.new('RGB', (72, 264), 'white')
    pen = ImageDraw.Draw(specimen)
    for row, char in enumerate('あ、い。う'):
        top = 12 + row*48
        pen.rectangle((12, top, 60, top+48), outline='#89a6c8')
        vertical_glyph(specimen, pen, 36, top+24, char, 48)
    specimen.resize((288, 1056), Image.Resampling.NEAREST).save(out/'punctuation-48px-4x.png')
    for size in (26, 35, 48, 58):
        for char in '、。，．':
            tile = Image.new('RGB', (size*3, size*3), 'white')
            vertical_glyph(tile, ImageDraw.Draw(tile), 1.5*size, 1.5*size, char, size)
            box = tuple(v-size for v in ImageOps.invert(tile).getbbox())
            x0, y0, x1, y1 = box
            assert x0 >= size*.48 and y1 <= size*.52, (size, char, box)
            assert size-x1 == y0 == max(1, round(size/12)), (size, char, box)
            if size == 48:
                print('ink', font(size).getname(), char, box)


def layout_checks(page):
    # Measure the actual four-panel example, including row joins and both outer edges.
    def solid(box, shade):
        assert page.crop(box).convert('L').getextrema() == (shade, shade), box
    for box in [(0,246,24,3390), (2456,246,2480,3390), (941,246,953,1402),
                (24,1402,2456,1414), (24,2222,2456,2234), (0,3390,2480,3414)]:
        solid(box, 255)
    for x in (24,932,953,2447):
        solid((x,246,x+9,1402), 0)
    for y in (246,1393,1414,2213,2234,3381):
        solid((24,y,941,y+9), 0)
        solid((953,y,2456,y+9), 0)
    assert page.getpixel((33,800)) != (0,0,0)
    assert page.getpixel((931,800)) != (0,0,0)
    assert panel_box(dict(x=0,y=0,w=1,h=1),False) == (24,24,2456,3390)
    for count in range(4,9):
        for axis in ('x','y'):
            rects = []
            for k in range(count):
                r = dict(x=0,y=0,w=1,h=1)
                r[axis],r['w' if axis=='x' else 'h'] = k/count, 1/count
                rects.append(panel_box(r,False))
            pos = 0 if axis=='x' else 1
            assert rects[0][pos]==24 and rects[-1][pos+2]==(2456,3390)[pos]
            assert all(b[pos]-a[pos+2]==12 for a,b in zip(rects,rects[1:]))
    print('A4 margins 24, gutters 12, frame 9, bottom 3390 passed')


def footer_checks():
    long_label = 'ネームから全自動の自律式統合AI漫画システム：' + 'StudioSample0123456789ABCDEFGHI'
    for number in ('', '1', '123', '1234567890'):
        def ink(**footer):
            paper = Image.new('L',(2480,3508),255)
            draw_footer(ImageDraw.Draw(paper), footer)
            return ImageOps.invert(paper)
        left = ink(left=long_label,center=number)
        center = ink(center=number)
        right = ink(right=long_label,center=number)
        both = ink(left=long_label,center=number,right=long_label)
        assert not ImageChops.difference(both,ImageChops.lighter(left,right)).getbbox()
        a = ImageChops.difference(left,center).getbbox()
        b = ImageChops.difference(right,center).getbbox()
        assert a and b and a[0]>=24 and b[2]<=2456
        assert a[1]>=3414 and b[3]<=3484 and a[2]+24<=b[0]
        if len(number)<=3:
            assert min(a[2]-a[0],b[2]-b[0])>1000, (a,b)
        if number:
            c = center.getbbox()
            assert abs((c[0]+c[2])/2-1240)<10
            assert a[2]+24<=c[0] and c[2]+24<=b[0]
        else:
            assert center.getbbox() is None
    print('long labels, blank and variable page numbers passed')


def book_checks(out, data, sources):
    def render(name, book, center='8', **options):
        dest = out/name
        dest.mkdir()
        page = dict(data, book=book, footer=dict(left='左', center=center, right='右'), **options)
        normal = normalize(page)['ir']
        assert normalize(normal)['ir'] == normal
        compose(normal, sources[:len(normal['panels'])], dest)
        return Image.open(dest/'page.png')

    def ink(img, box):
        return ImageOps.invert(img.crop(box)).getbbox()
    def body(img, header, credits, author):
        assert img.getpixel((24, 246 if header else 24)) == (0,0,0)
        assert bool(ink(img,(0,0,2480,24))) is False
        if header:
            assert ink(img,(1000,24,1480,158))
            assert bool(ink(img,(1700,168,2480,226))) == author
        for area in [(0,3390,1150,3508),(1330,3390,2480,3508)]:
            assert bool(ink(img,area)) == credits
        assert ink(img,(1150,3390,1330,3508))
    for has_cover, n, total in [(False,1,3),(False,2,3),(False,3,3),(False,1,1),(True,2,3),(True,3,3)]:
        book = dict(page=n,total=total,hasCover=has_cover,author='作画')
        img = render(f'body-{has_cover}-{n}-{total}',book)
        body(img, n==1, n==total, n==1)
    body(render('anonymous',dict(page=1,total=2,hasCover=False)),True,False,False)
    cover = dict(page=1,total=3,hasCover=True)
    single = dict(page=dict(data['page'],panelCount=1),
                  panels=[dict(data['panels'][0],rect=dict(x=0,y=0,w=1,h=1),dialogue=[])])
    blank = render('plain-cover',cover,**single)
    full = render('full-cover',dict(cover,author='作画',coverCredit='作品制作協力　'*20),**single)
    background = Image.new('RGB',full.size,blank.getpixel((1000,1000)))
    assert background.getpixel((0,0))[0] not in (0,255)
    plain = ImageChops.difference(background,blank)
    marks = ImageChops.difference(blank,full)
    assert plain.crop((0,0,2480,350)).getbbox() and plain.crop((0,3456,2480,3508)).getbbox()
    assert not plain.crop((0,350,2480,3456)).getbbox()
    assert not marks.crop((0,0,2480,3220)).getbbox()
    author = marks.crop((0,3220,2480,3370)).getbbox()
    assert 2000 < author[0] < author[2] <= 2456, author
    line = marks.crop((0,3390,2480,3455)).getbbox()
    assert 24<=line[0]<125 and 2355<line[2]<=2456, line
    assert not marks.crop((0,3456,2480,3508)).getbbox()
    assert full.crop((0,0,2480,350)).convert('L').getextrema()==(0,255)
    for box in [(0,0,24,3508),(2456,0,2480,3508),(0,0,2480,24),(0,3500,2480,3508)]:
        assert not ImageChops.difference(full.crop(box),background.crop(box)).getbbox()
    color = dict(single,page=dict(single['page'],colorMode='color'))
    no_labels = render('art-only',cover,center='',title='',**color)
    assert not ImageChops.difference(no_labels,Image.new('RGB',no_labels.size,(135,168,189))).getbbox()
    art = dict(single['panels'][0],dialogue=[dict(text='お待たせ。',speaker='駅員')])
    for label, extra in [('speech',art),('caption',dict(art,dialogue=[],captions=['始発']))]:
        spoken = render('cover-'+label,cover,page=single['page'],panels=[extra])
        diff = ImageChops.difference(spoken,blank).getbbox()
        assert diff and diff[1] >= 340 and diff[3] <= 3456, diff
    bottom = dict(art,dialogue=[dict(art['dialogue'][0],balloonPosition='bottom-right')])
    spoken = render('cover-bottom',dict(cover,author='作画',coverCredit='作品制作協力　'*20),
                    page=single['page'],panels=[bottom])
    diff = ImageChops.difference(spoken,full).getbbox()
    assert diff and 340<=diff[1]<diff[3]<=3220, diff
    print('full-bleed cover, protected title and credits, outlined overlay and long credit passed')
    print('cover credit on/off, author, first/middle/last page and central numbers passed')


def tail_checks(out):
    from lettering import balloon, balloon_rect, placements
    bg = (131,169,182)
    d = dict(text='声。')
    box = (100,200,400,400)
    left,top,right,bottom = balloon_rect(d,box)
    cx,cy = (left+right)//2,(top+bottom)//2
    sheet=Image.new('RGB',(1200,1800),bg)
    cases=[((cx,10),0),((cx,590),1),((10,cy),2),((590,cy),3)]
    for target,i in cases:
        tile=Image.new('RGB',(600,600),bg)
        balloon(tile,d,box,target)
        rect=ImageChops.difference(tile,Image.new('RGB',tile.size,bg)).getbbox()
        edges=[top-rect[1],rect[3]-1-bottom,left-rect[0],rect[2]-1-right]
        assert edges[i]==120 and sum(edges)==120, edges
        sheet.paste(tile,(i%2*600,i//2*600))
        for kind in [dict(letteringKind='caption'),dict(offscreen=True)]:
            test=Image.new('RGB',tile.size,bg)
            balloon(test,dict(d,**kind),box,target)
            assert ImageChops.difference(test,Image.new('RGB',test.size,bg)).getbbox()==(left,top,right+1,bottom+1)
            if 'offscreen' in kind:
                assert test.getpixel((cx,top+10))==(0,0,0)
            sheet.paste(test,(600 if 'offscreen' in kind else 0,1200))
    sheet.resize((720,1080),Image.Resampling.LANCZOS).save(out/'tails.png')
    voice=dict(d,balloonPosition='bottom-left')
    face=dict(x=.1,y=.54,w=.25,h=.1)
    box,obs=placements([voice],1000,900,True,[face])[0]
    tile=Image.new('RGB',(1000,900),bg)
    balloon(tile,voice,box,(150,520),obs)
    bounds=ImageChops.difference(tile,Image.new('RGB',tile.size,bg)).getbbox()
    assert 576<=bounds[1]<balloon_rect(voice,box)[1]-12, bounds
    assert not ImageChops.difference(tile.crop((100,486,350,576)),Image.new('RGB',(250,90),bg)).getbbox()
    from lettering import directed_tail
    moved=directed_tail((22,34,154,218),(470,150),[(154,99,185,118)],(1000,900))
    assert moved and moved[1][0] > 200 and min(p[1] for p in moved)>118, moved
    print('up/down/left/right ink, caption, offscreen, shifted and clipped tails passed')


def balloon_checks(out, data, sources):
    from lettering import placements, intersects, balloon, reading_warnings
    panel = dict(index=3,dialogue=[{},dict(letteringKind='caption'),dict(offscreen=True),{}])
    a,b,c = (80,0,120,20),(10,0,30,20),(50,0,80,20)
    notes=list(reading_warnings(panel,[b,a,a,c]))
    assert len(notes)==2 and '台詞3の吹き出しが台詞1' in notes[0] and '台詞4の吹き出しが台詞1' in notes[1]
    assert not list(reading_warnings(panel,[a,b,c,c]))
    w,h=1000,900
    d = dict(text='声。',offscreen=True)
    def layout(voices,faces=(),rtl=True):
        return placements(voices,w,h,rtl,faces)
    assert layout([d])[0] == ((22,34,940,int(h*.70)-38),None)
    face = dict(x=.55,y=0,w=.45,h=.5)
    for corner in ('top-left','top-right','bottom-left','bottom-right'):
        voice = dict(d,balloonPosition=corner)
        box, obstacles = layout([voice])[0]
        tile = Image.new('RGB',(w,h),'#aabbcc')
        balloon(tile,voice,box,(500,500),obstacles)
        rect = ImageChops.difference(tile,Image.new('RGB',(w,h),'#aabbcc')).getbbox()
        assert (rect[0]<40)==corner.endswith('left') and (rect[1]<40)==corner.startswith('top'), rect
        assert (rect[2]>w-40)==corner.endswith('right') and (rect[3]>h-40)==corner.startswith('bottom'), rect
    for rtl in (False,True):
        preferred = dict(d,balloonPosition='top-right')
        edge = dict(x=.60,y=.03,w=.247,h=.20)
        assert layout([preferred],[edge],rtl)[0][0][0] > 0
        blocked = [dict(x=x,y=0,w=.33,h=1) for x in (0,.67)]
        assert abs(layout([preferred],blocked,rtl)[0][0][0]-30)<2
        opposite = dict(d,balloonPosition='top-left')
        for pair in ([preferred,opposite],[opposite,preferred]):
            kept = layout(pair,[face],rtl)[pair.index(opposite)]
            assert kept[0][0] < 0 and kept[0][1] == 34
        for pair in ([preferred,preferred,opposite],[opposite,opposite,preferred]):
            triple = layout(pair,rtl=rtl)
            assert triple[0][0][1] == triple[2][0][1] == 34
            assert (triple[2][0][0] < 0) == (pair[2] == opposite)
            assert (triple[0][0][0] < 0) == (pair[0] == opposite)
        a,b = layout([d,preferred],rtl=rtl)
        assert b[1][0][2]<w/2 and a[1][0][0]>w/2
        a,b = layout([preferred,preferred],rtl=rtl)
        assert not intersects(a[1][0],b[1][0])
        a,b = layout([d,preferred],[face],rtl=rtl)
        assert all(not intersects(obstacles[0],obstacles[1]) for _,obstacles in (a,b))
    # Test the actual ink against a protected region on a colored panel.
    for name,faces in [('corner',[]),('avoid',[face])]:
        folder=out/name
        folder.mkdir()
        p=dict(data['panels'][0],dialogue=[dict(data['panels'][0]['dialogue'][0],
            balloonPosition='top-right',text='出発。')],faceAvoid=faces)
        ir=normalize(dict(data,panels=[p,*data['panels'][1:]]))['ir']
        assert ir['panels'][0]['faceAvoid']==faces
        compose(ir,sources,folder)
        image=Image.open(folder/'page.png')
        region=image.crop((1790,256,2445,825))
        assert (region.convert('L').getextrema()[0]==0) == (not faces)
    print('four corners, explicit priority, face avoidance, collision and legacy lanes passed')


def page_checks(out, page_path):
    data = json.loads(page_path.with_name('ir.json').read_text(encoding='utf8'))
    original = Image.open(page_path)
    layout_checks(original)
    footer_checks()
    sources = [out/f'{i}.png' for i in range(4)]
    tail_checks(out)
    book_checks(out, data, sources)
    balloon_checks(out, data, sources)
    areas = ((0, 3390, 1220, 3508), (1220, 3390, 1260, 3508), (1260, 3390, 2480, 3508))
    def render(name, footer):
        dest = out/name
        dest.mkdir()
        normalized = normalize(dict(data, footer=footer))['ir']
        compose(normalized, sources, dest)
        return Image.open(dest/'page.png')

    default = render('default', {'center': '1'})
    assert not ImageChops.difference(original, default).getbbox()
    for key, i in (('left',0), ('right',2)):
        off = render(key+'-off', {'center':'1',key:''})
        for j, area in enumerate(areas):
            ref = default.crop(area)
            assert ref.convert('L').getextrema()[0] < 100
            region = off.crop(area)
            if i == j:
                assert region.convert('L').getextrema() == (255,255)
            else:
                assert not ImageChops.difference(ref, region).getbbox()
    custom = render('custom', {'left':'制作班', 'center':'1', 'right':'Studio 42'})
    for j, area in enumerate(areas):
        assert bool(ImageChops.difference(default.crop(area), custom.crop(area)).getbbox()) == (j != 1)
    data['panels'][0]['colorMode'] = 'color'
    assert not ImageChops.difference(default,render('page-mono',{'center':'1'})).getbbox()
    data['page']['colorMode'] = 'color'
    data['panels'][1]['colorMode'] = 'monochrome'
    mixed = render('mixed', {'center':'1'})
    assert mixed.getpixel((1500,1250)) == (135,168,189)
    assert len(set(mixed.getpixel((115,1250)))) == 1
    print('credits, center number and mixed-color controls passed')


if __name__ == '__main__':
    cells(Path(sys.argv[1]))
    page_checks(Path(sys.argv[1]), Path(sys.argv[2]))

def speech_checks():
    from lettering import near_speakers, placements, balloon_rect, intersects
    w,h=2100,1050
    for rtl in (True,False):
        actors=[dict(name='A',mouth=[.73 if rtl else .27,.55]),dict(name='B',mouth=[.27 if rtl else .73,.55])]
        faces=[dict(x=x,y=.3,w=.16,h=.34) for x in (.19,.65)]
        voices=[dict(speaker='A',text='本当？'),dict(speaker='B',text='うん。')]
        boxes=placements(voices,w,h,rtl,faces)
        moved=near_speakers(voices,boxes,actors,faces,w,h,rtl)
        r=[balloon_rect(d,b) for d,(b,_) in zip(voices,moved)]
        assert (r[0][0]>r[1][0])==rtl and not intersects(*r)
        for i,(a,b) in enumerate(zip(boxes,moved)):
            assert a[0]!=b[0]
            assert not any(intersects(r[i],f) for f in b[1])
        for extras in [dict(letteringKind='caption'),dict(offscreen=True),dict(nearSpeaker=False),dict(members=['A','B']),dict(balloonPosition='top-left')]:
            text=[dict(voices[0],**extras),voices[1]]
            old=placements(text,w,h,rtl,faces)
            new=near_speakers(text,old,actors,faces,w,h,rtl)
            assert old[0][0]==new[0][0]
    print('PASS near speech, two speakers, face clearance, reading direction, unchanged caption/offscreen/pinned/group')

speech_checks()



def single_page_checks():
    from unittest.mock import patch
    from tempfile import TemporaryDirectory
    import lettering
    with TemporaryDirectory() as tmp:
        out=Path(tmp)
        png=out/'input.png'
        Image.new("RGB",(400,400),"lightgray").save(png)
        panels=[dict(index=i+1,rect=dict(x=0,y=i/4,w=1,h=.25),actors=[dict(name='A',mouth=[.45,.55])],
                     faceAvoid=[dict(x=.36,y=.22,w=.17,h=.46)],dialogue=[dict(text='会話',speaker='A',nearSpeaker=True)])
                for i in range(4)]
        panels[1]['dialogue'][0].update(letteringKind='caption')
        panels[2]['dialogue'][0].pop('nearSpeaker')
        panels[3]['actors'][0].pop('mouth')
        ir=dict(panels=panels,page=dict(readingOrder='rtl'),footer={})
        with patch.object(lettering,'balloon',wraps=lettering.balloon) as ink:
            compose(ir,[png]*4,out)
            assert [(k.kwargs['legacy'],k.kwargs['close']) for k in ink.call_args_list]==[(False,True),(True,False),(True,False),(True,False)]
    print('PASS single page explicit speech only, missing mouth and captions preserved')

single_page_checks()

def face_checks():
    from lettering import final_boxes, project_faces, placements, balloon_rect, intersects
    w,h=1112,998
    d=dict(text='もうすぐ日が昇ります。',balloonPosition='bottom-right',nearSpeaker=True)
    band=[dict(x=.03,y=.12,w=.94,h=.67)]
    split=[dict(x=0,y=.12,w=.39,h=.67),dict(x=.61,y=.12,w=.39,h=.67)]
    def run(faces,initial=None):
        boxes=initial or placements([d],w,h,True,faces)
        notes=[]
        out=final_boxes(dict(index=3),[d],boxes,faces,w,h,True,0,0,notes)
        return balloon_rect(d,out[0][0]),notes
    rect,notes=run(band)
    assert len(notes)==1 and '3コマ目' in notes[0] and '台詞1' in notes[0] and '重な' in notes[0]
    rect,notes=run(split)
    assert not notes and .39*w<=rect[0]<rect[2]<=.61*w
    # Neither corners nor the panel center fit. The only opening is off center.
    slot=[dict(x=0,y=0,w=.19,h=1),dict(x=.395,y=0,w=.605,h=1)]
    rect,notes=run(slot)
    assert not notes and .19*w<=rect[0]<rect[2]<=.395*w,rect
    notes=[]
    p=dict(index=4,faceAvoid=[dict(space='source',x=.2,y=.1,w=.2,h=.5)])
    visible=project_faces(p,(2000,1000),(1000,1000),notes)
    assert len(notes)==1 and '25%' in notes[0] and abs(visible[0]['w']-.3)<1e-6
    assert visible[0]['x']==0 and p['faceAvoid'][0]['x']==.2
    notes.clear()
    assert project_faces(dict(p,cropAnchor=[1,0]),(2000,1000),(1000,1000),notes)==[]
    assert len(notes)==1 and '100%' in notes[0]
    notes.clear()
    assert project_faces(dict(p,cropAnchor=[0,0]),(2000,1000),(1000,1000),notes) and not notes
    panel_faces=project_faces(dict(index=4,faceAvoid=split),(1000,3000),(w,h),notes)
    assert panel_faces==[dict(f,number=n) for n,f in enumerate(split,1)] and not notes
    mixed=dict(index=3,faceAvoid=[dict(space='source',x=0,y=0,w=.1,h=1),dict(x=0,y=0,w=1,h=1)])
    remaining=project_faces(mixed,(2000,1000),(1000,1000),notes)
    assert len(notes)==1 and '範囲1' in notes[0] and '100%' in notes[0]
    assert '範囲2と重な' in run(remaining)[1][0]
    assert 'number' not in mixed['faceAvoid'][1]
    # A 132px body paints 133 pixels with Pillow. Test exact fit and one pixel less.
    for end in (.433,.432):
        voice=dict(text='あ')
        limits=[dict(x=x,y=0,w=width,h=1) for x,width in [(0,.2),(.2,.1),(end,1-end)]]
        initial=placements([voice],1000,1000,True,limits)
        notes=[]
        final=final_boxes(dict(index=1),[voice],initial,limits,1000,1000,True,0,0,notes)
        assert bool(notes)==(end==.432)
        if not notes:
            assert balloon_rect(voice,final[0][0])[:3]==(300,34,432)
    print('PASS original range numbers and exact fit including ink edge')
    print('PASS wide band, split eyes, displaced slot, source crop and compatibility')

face_checks()
