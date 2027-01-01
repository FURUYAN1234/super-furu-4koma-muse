"""Offline MCP client acceptance, no inference or remote services."""
import asyncio
import base64
import copy
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import mkdtemp

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from production import normalize

sample=json.loads((ROOT/'examples/page.json').read_text(encoding='utf8'))
bank=Path(mkdtemp(prefix='muse-qa-',dir=os.environ.get('TEST_ROOT'))).resolve()
print('QA',bank,flush=True)
py=os.environ.get('FURU_RENDER_PYTHON',sys.executable)
subprocess.run([py,'-c',"""
from PIL import Image
import sys
from pathlib import Path
for n,c in enumerate(['#87a8bd','#f5d89a','#8db5a9','#aba1b8']):
    Image.new('RGB',(512,512),c).save(Path(sys.argv[1])/f'{n}.png')
""",str(bank)],check=True)
profile=bank/'profile.json'
profile.write_text(json.dumps(dict(executable=sys.executable,args=[str(ROOT/'tests/fixture_cli.py'),str(bank)],
    snapRefArgs=['--test-ref','{ref}'],loras={'sample':'<lora:test:0.8>'})),encoding='utf8')
os.environ['FURU_ANIMA_PROFILE']=str(profile)
work=bank/'works'
env={**os.environ,'FURU_WORKS':str(work),'PYTHONUTF8':'1'}
params=StdioServerParameters(command=sys.executable,args=['-B',str(ROOT/'server.py')],env=env)


def bad(change, needle):
    clone=copy.deepcopy(sample)
    try:
        change(clone,clone['panels'][0])
        normalize(clone)
    except ValueError as e:
        assert needle in str(e), (needle,str(e))
        return
    raise AssertionError('Unexpectedly accepted '+needle)


def layout_checks():
    def page_with(rects):
        draft=copy.deepcopy(sample)
        draft['page']['panelCount']=len(rects)
        draft['panels']=[dict(index=i,actors=[],action='空の駅',rect=dict(zip(('x','y','w','h'),r))) for i,r in enumerate(rects,1)]
        return draft
    def rects(result):
        return [p['rect'] for p in result['ir']['panels']]
    def complete(result):
        cells=rects(result)
        assert abs(sum(r['w']*r['h'] for r in cells)-1)<1e-8
        assert normalize(result['ir'])['ir']==result['ir']
    gap=page_with([(.48,0,.52,.3),(.56,.32,.44,.32),(0,.32,.52,.34),(0,.68,1,.32)])
    fixed=normalize(gap)
    complete(fixed)
    a,b,c,d=rects(fixed)
    assert a['x']==0 and a['w']==1 and b['y']==c['y'] and b['h']==c['h'] and c['w']==b['x']
    assert any('自動調整' in w for w in fixed['warnings'])
    gap['page']['layoutMode']='manual'
    assert rects(normalize(gap))==[p['rect'] for p in gap['panels']]
    tall=page_with([(.52,0,.48,.65),(0,0,.5,.3),(0,.32,.5,.33),(0,.67,1,.33)])
    result=normalize(tall)
    complete(result)
    a,b,c,d=rects(result)
    assert abs(a['h']-b['h']-c['h'])<1e-8 and a['x']==c['w']==b['w']
    for count in range(4,9):
        for order in ('rtl','ltr'):
            draft=page_with([(0,i/count,1,1/count) for i in range(count)])
            widths=[[3,2]]*((count-1)//2)+([[1]] if count%2 else [[2,1]])
            draft['page'].update(layoutMode='rows',readingOrder=order,layoutRows=[dict(height=i%2+2,widths=ws) for i,ws in enumerate(widths)])
            for p in draft['panels']:del p['rect']
            result=normalize(draft)
            complete(result)
            assert (rects(result)[0]['x']>0)==(order=='rtl')
    bad(lambda s,p:s['page'].update(layoutMode='rows',layoutRows=[dict(height=1,widths=[1])]),'コマ数')
    bad(lambda s,p:s['page'].update(layoutMode='rows',layoutRows=[dict(height=1,widths=[1,0,2,1])]),'正の数')
    bad(lambda s,p:p.update(cropAnchor=[1,2]),'cropAnchor')
    bad(lambda s,p:p['dialogue'][0].update(nearSpeaker=1),'nearSpeaker')
    print('PASS 4-8 rows, RTL/LTR, stepped, manual, gap repair, invalid input',flush=True)



def validation():
    layout_checks()
    skill=(ROOT/'skills/4koma-production/SKILL.md').read_text(encoding='utf8')
    opening=skill.split('## 制作開始時に確認すること')[1].split('## 制作手順')[0]
    for phrase in ('扉絵に作者名を記載しますか','吹き出しの文末に句点を付けますか',
                   '参照画像はありますか','作画の依頼ごと','プロンプトのみ','reference_id',
                   '再質問しない','全ページの全吹き出し','モノローグ','caption'):
        assert phrase in opening, phrase
    bad(lambda ir,p: ir.update(book=dict(page=3,total=2,hasCover=False)), 'book')
    bad(lambda ir,p: ir.update(book=dict(page=1,total=2,hasCover=True)), '扉絵')
    bad(lambda ir,p: ir.update(book=dict(page=1,total=2,hasCover=False,author=2)), 'author')
    bad(lambda ir,p: p.update(faceAvoid=[dict(x=0,y=0,w=1,h=1,space='other')]),'faceAvoid')
    bad(lambda ir,p: p.update(faceAvoid=[dict(x=.7,y=0,w=.4,h=1)]),'faceAvoid')
    bad(lambda ir,p: p.update(faceAvoid=[dict(x=0,y=0,w=0,h=1)]),'faceAvoid')
    bad(lambda ir,p: p['dialogue'][0].update(balloonPosition='middle'), 'balloonPosition')
    norm=normalize(sample)['ir']
    assert norm['panels'][0]['index']==1 and '墨絵' in norm['panels'][0]['styleDescription']
    assert '奥行き' in norm['panels'][0]['cameraDirection']
    assert norm['panels'][0]['positionLabel']=='上段右'
    assert norm['footer']['right'].endswith('System for Muse')
    assert sample['panels'][0].get('styleDescription') is None
    again=normalize(norm)['ir']
    assert norm==again
    for p in norm['panels']:
        verified=normalize(p,True)
        assert verified['warnings']==[], verified
        single=verified['ir']['panels'][0]
        assert single['styleDescription']==p['styleDescription'] and single['index']==p['index']
    legacy=copy.deepcopy(sample)
    legacy['footer']['left']='原作 A'
    legacy['footer']['right']='Generated by ChatGPT'
    legacy['page']['readingOrder']='ltr'
    legacy['references']=[dict(order=2,role='costume'),dict(order=1,role='character')]
    result=normalize(legacy)['ir']
    assert result['footer']==legacy['footer'] and result['references'][0]['role']=='character'
    omitted=copy.deepcopy(sample)
    omitted.pop('footer')
    defaults=normalize(omitted)['ir']['footer']
    assert defaults=={'left':'FURU','right':'Generated by Meta AI / Super FURU AI 4-koma System for Muse'}
    for left in (None, '', '原作 A'):
        for right in (None, '', 'Generated by GPT / 任意'):
            fields={k:v for k,v in dict(left=left,right=right,center='27').items() if v is not None}
            expected={**defaults,**fields}
            page=normalize(dict(sample,footer=fields))['ir']
            assert page['footer']==expected and normalize(page)['ir']['footer']==expected
    for count in range(4,9):
        ir=copy.deepcopy(sample)
        ir['page']['panelCount']=count
        ir['panels']=[dict(index=n+1,actors=[],action='空の駅',rect=dict(x=0,y=n/count,w=1,h=1/count)) for n in range(count)]
        assert len(normalize(ir)['ir']['panels'])==count
    bad(lambda s,p:s['page'].update(panelCount=5),'コマ数')
    bad(lambda s,p:p['actors'][0].pop('adult'),'adult')
    bad(lambda s,p:p['actors'][0].update(age=17),'adult')
    bad(lambda s,p:p['actors'][0].update(appearance='高校生'),'adult')
    bad(lambda s,p:p['dialogue'][0].pop('speaker'),'話者')
    bad(lambda s,p:p['dialogue'][0].update(text='  '),'空')
    bad(lambda s,p:p.update(action='裁ち落とし'),'欠落')
    bad(lambda s,p:p.update(action='枠越え'),'欠落')
    bad(lambda s,p:p.update(breakout={'characterName':'駅員','into':7}),'行き先')
    bad(lambda s,p:p.update(bleedEdges=['bottom']),'Phase 2')
    bad(lambda s,p:p['rect'].update(x=.25),'重な')
    bad(lambda s,p:p['rect'].update(w=5),'紙面内')
    bad(lambda s,p:p['dialogue'][0].update(text='P2 rect=1'),'内部指定')
    bad(lambda s,p:s.update(title='CAST COUNT'),'内部指定')
    bad(lambda s,p:s['page'].update(layoutSummary='左に枠越え'),'欠落')
    bad(lambda s,p:s.update(footer='invalid'),'footer')
    bad(lambda s,p:p.update(snapRef='hero'),'SnapRef')
    bad(lambda s,p:s['panels'][2].update(action='高校生が歩く'),'成人条件')
    bad(lambda s,p:p.update(animaPrompt='a 15-year-old girl'),'成人条件')
    bad(lambda s,p:p.update(animaPrompt='コマ番号を印字する'),'内部指定')
    bad(lambda s,p:p.update(animaPrompt='{"x":1}'),'内部指定')
    bad(lambda s,p:p['actors'][0].update(appearance='17 years old'),'adult')
    print('IR passed',flush=True)


async def main():
    async with stdio_client(params) as streams,ClientSession(*streams) as client:
        init=await client.initialize()
        print(init.serverInfo,flush=True)
        assert init.serverInfo.version==(ROOT/'VERSION').read_text().strip()=='0.0.9'
        tools=(await client.list_tools()).tools
        assert {t.name for t in tools}=={'generate_panel','assemble_page','list_comfy_models'}
        assert {t.name:t.annotations.openWorldHint for t in tools}=={'generate_panel':True,'assemble_page':False,'list_comfy_models':True}
        schema=next(t for t in tools if t.name=='generate_panel').inputSchema
        assert schema['properties']['profile']['default']=='sd-cli'
        assert set(schema['properties']['profile']['enum'])=={'sd-cli','anima-turbo','hakushi','wai','nova','qwen','comfyui'}
        async def call(name,err=False,**kw):
            response=await client.call_tool(name,{'work_id':'offline',**kw})
            assert response.isError==err, response.content[0].text
            return response
        async def panel(i,err=False,**kw):
            p=copy.deepcopy(sample['panels'][i])
            p.update(kw)
            return await call('generate_panel',err,panel_ir=p,size=[512,512],seed=i)
        await call('assemble_page',True,ir=sample)
        await call('assemble_page',True,ir=sample,work_id='../oops')
        async with stdio_client(params) as second, ClientSession(*second) as peer:
            await peer.initialize()
            requests=[c.call_tool('generate_panel',dict(work_id='dual',panel_ir=sample['panels'][i],
                      size=[512,512],seed=i)) for i,c in enumerate((client,peer))]
            both=await asyncio.gather(*requests)
            assert all(not r.isError for r in both), [r.content[0].text for r in both]
            print('two stdio processes passed',flush=True)
        revisions=[]
        for i in range(4):
            generated=(await panel(i)).structuredContent
            assert Path(generated['path']).read_bytes()==(bank/f'{i}.png').read_bytes()
            assert generated['seed']==i
            revisions.append(generated['revision'])
        await panel(0,True,action='FAIL')
        await panel(0,True,action='BADPNG')
        await panel(0,True,snapRef='sample')
        await panel(1,True,snapRef='../other')
        await panel(1,True,loras=['absent'])
        await panel(1,True,action='<lora:unregistered:1>')
        assert (work/'offline/panel-1.current').read_text()==revisions[0]
        alias=work/'offline/hero.png'
        alias.write_bytes((bank/'1.png').read_bytes())
        g=await panel(1,snapRef='hero',loras=['sample'])
        meta=json.loads(Path(g.structuredContent['path']).with_name('source.json').read_text(encoding='utf8'))
        assert '<lora:test:0.8>' in meta['prompt']
        fail=work/'offline/panel-3-incomplete'
        fail.mkdir()
        (fail/'art.png').write_bytes((bank/'0.png').read_bytes())
        reject=copy.deepcopy(sample)
        reject['panels'][2]['revision']=fail.name
        await call('assemble_page',True,ir=reject)
        (fail/'source.json').write_bytes((work/'offline'/revisions[2]/'source.json').read_bytes())
        await call('assemble_page',True,ir=reject)
        a=await call('assemble_page',ir=sample)
        result=a.structuredContent
        assert base64.b64decode(a.content[1].data)==Path(result['sns']).read_bytes()
        again=await call('assemble_page',ir=sample)
        assert Path(again.structuredContent['page']).read_bytes()==Path(result['page']).read_bytes()
        changed=copy.deepcopy(sample)
        changed['panels'][1]['revision']=revisions[1]
        changed['panels'][0]['dialogue'][0]['text']='到着です。'
        changed['page']['readingOrder']='ltr'
        edit=await call('assemble_page',ir=changed)
        assert Path(edit.structuredContent['page']).read_bytes()!=Path(result['page']).read_bytes()
        def order_notes(response):
            return [s for s in response['warnings'] if '右読みの発話順' in s]
        assert not order_notes(result) and not order_notes(edit.structuredContent)
        assert not any('口元は' in s for s in edit.structuredContent['warnings'])
        assert revisions[1] in Path(edit.structuredContent['page']).with_name('assembly.json').read_text(encoding='utf8')
        changed['panels'][1]['revision']='../oops'
        await call('assemble_page',True,ir=changed)
        cover=copy.deepcopy(sample)
        cover['book']=dict(page=1,total=2,hasCover=True,author='作画',coverCredit='制作協力　'*22)
        cover['page']['panelCount']=1
        cover['panels']=[dict(cover['panels'][0],rect=dict(x=0,y=0,w=1,h=1),dialogue=[])]
        await call('assemble_page',ir=cover)
        body=copy.deepcopy(sample)
        body['book']=dict(page=2,total=2,hasCover=True)
        body['panels'][0]['faceAvoid']=[dict(x=.5,y=0,w=.5,h=.5)]
        body['panels'][0]['dialogue'][0]['balloonPosition']='bottom-left'
        revised=await call('assemble_page',ir=body)
        saved=json.loads(Path(revised.structuredContent['page']).with_name('assembly.json').read_text(encoding='utf8'))
        assert saved['ir']['book']==body['book'] and saved['ir']['panels'][0]['dialogue'][0]['balloonPosition']=='bottom-left'
        guarded=copy.deepcopy(body)
        guarded['panels'][0]['faceAvoid']=[dict(x=0,y=0,w=1,h=1,space='source'),dict(x=0,y=0,w=.02,h=.02,space='source')]
        checked=(await call('assemble_page',ir=guarded)).structuredContent
        assert any('1コマ目' in s and '重な' in s for s in checked['warnings']),checked
        assert any('切り抜きで' in s for s in checked['warnings']),checked
        snapshot=json.loads(Path(checked['page']).with_name('assembly.json').read_text(encoding='utf8'))
        assert snapshot['warnings']==checked['warnings']
        assert snapshot['ir']['panels'][0]['faceAvoid']==guarded['panels'][0]['faceAvoid']
        print('PASS MCP face and crop warnings preserved in assembly.json',flush=True)
        # The mouth positions deliberately contradict the normal RTL lanes.
        ordered = copy.deepcopy(sample)
        p = ordered['panels'][0]
        p['actors'][0]['mouth']=[.1,.8]
        p['actors'][1]['mouth']=[.9,.8]
        good=(await call('assemble_page',ir=ordered)).structuredContent
        assert good['warnings']==result['warnings'] and not order_notes(good)
        # Explicit placement is checked too, even when it agrees with the mouths.
        p['dialogue'][0]['balloonPosition']='top-left'
        p['dialogue'][1]['balloonPosition']='top-right'
        explicit=await call('assemble_page',ir=ordered)
        notes=order_notes(explicit.structuredContent)
        assert len(notes)==1 and '1コマ目：台詞2の吹き出しが台詞1より右' in notes[0]
        record = json.loads(Path(explicit.structuredContent['page']).with_name('assembly.json').read_text(encoding='utf8'))
        assert record['warnings']==explicit.structuredContent['warnings']==json.loads(explicit.content[0].text)['warnings']
        ordered['page']['readingOrder']='ltr'
        assert not order_notes((await call('assemble_page',ir=ordered)).structuredContent)
        auto = copy.deepcopy(body)
        auto['panels'][0]['dialogue'][0].pop('balloonPosition')
        placed=(await call('assemble_page',ir=auto)).structuredContent
        assert order_notes(placed)==notes, placed
        print('MCP cover, explicit and automatic RTL order, LTR and mouth independence passed',flush=True)
        # Use the same original PNGs, not a new generation, to test the color path.
        color_ir=copy.deepcopy(sample)
        color_ir['page']['colorMode']='color'
        rgb=(await call('assemble_page',ir=color_ir)).structuredContent
        for i in range(4):
            pointer=work/'offline'/f'panel-{i+1}.current'
            assert (pointer.parent/pointer.read_text()/'art.png').read_bytes()==(bank/f'{i}.png').read_bytes()
        print('preview',result['sns'],flush=True)
        subprocess.run([py,'-c',"""
from PIL import Image,ImageChops
import sys
for path in sys.argv[1:3]:
    with Image.open(path) as mono:
        assert mono.size==((2480,3508) if path==sys.argv[1] else (1080,1528))
        red,green,blue=mono.convert('RGB').split()
        assert red.getextrema()==(0,255)
        assert not ImageChops.difference(red,green).getbbox()
        assert not ImageChops.difference(red,blue).getbbox()
a=Image.open(sys.argv[3])
s=Image.open(sys.argv[2])
assert a.size==(2480,3508) and abs(a.info['dpi'][0]-300)<.1
assert s.size==(1080,1528)
assert a.getpixel((947,600))==(255,255,255)
assert a.getpixel((115,1250))==(245,216,154)
assert a.getpixel((1500,1250))==(135,168,189)
assert a.getpixel((27,350))==(0,0,0)
# Pure white balloon fill must never touch a colored panel through an outline gap.
from PIL import ImageFilter,ImageChops
tile=a.crop((962,255,2447,1393))
white=tile.convert('L').point(lambda n:255 if n==255 else 0)
color=ImageChops.difference(tile.getchannel('B'),tile.getchannel('R'))
assert not ImageChops.multiply(white.filter(ImageFilter.MaxFilter(3)),color).getbbox()
""",result['page'],result['sns'],rgb['page']],check=True)
        subprocess.run([py,'-B',str(ROOT/'tests/lettering_check.py'),str(bank),result['page']],check=True)
        (bank/'results.json').write_text(json.dumps(result,ensure_ascii=False),encoding='utf8')
        print('MCP stdio + assembly passed',flush=True)


if __name__=='__main__':
    validation()
    asyncio.run(main())
