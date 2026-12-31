"""Local-only Anima dispatch and immutable work revisions."""
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.getenv('FURU_WORKS', str(Path.home()/'.furu-muse'/'works'))).resolve()
ID = re.compile(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}')


def safe(parent, name):
    if not ID.fullmatch(name) or name.upper() in {'CON','AUX','PRN','NUL',*[f'{s}{i}' for s in ('COM','LPT') for i in range(10)]}:
        raise ValueError('Invalid local ID')
    child = parent/name
    if child.is_symlink() or child.resolve().parent != parent:
        raise ValueError('Invalid work directory')
    return child


def folder(work_id):
    work = safe(ROOT, work_id)
    work.mkdir(mode=0o700, parents=True, exist_ok=True)
    return work


def json_write(path, obj):
    with path.open('x', encoding='utf8') as out:
        json.dump(obj, out, ensure_ascii=False, indent=2, allow_nan=False)


def worker(command, payload):
    raw = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode()
    if len(raw)>2_000_000:
        raise ValueError('IR too large')
    result = subprocess.run(command, input=raw, capture_output=True, timeout=90, cwd=HERE)
    if result.returncode:
        msg = result.stderr.decode('utf8','replace').strip().splitlines()
        raise ValueError(msg[-1][:500] if msg else 'Worker failed')
    return json.loads(result.stdout) if result.stdout else None


def normalize(ir, single=False):
    return worker(['node',str(HERE/'ir.mjs'), 'panel' if single else 'page'], ir)


def render(**data):
    return worker([os.getenv('FURU_RENDER_PYTHON',sys.executable), '-X','utf8','-B',str(HERE/'lettering.py')],data)


@contextmanager
def serial():
    """One local generation at a time, including separate stdio sessions."""
    ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
    if os.name=='nt':
        # A local named mutex also works when the data directory is on WSL/UNC.
        import ctypes as c
        kernel=c.WinDLL('kernel32',use_last_error=True)
        kernel.CreateMutexW.argtypes=[c.c_void_p,c.c_int,c.c_wchar_p]
        kernel.CreateMutexW.restype=c.c_void_p
        kernel.WaitForSingleObject.argtypes=[c.c_void_p,c.c_uint32]
        kernel.ReleaseMutex.argtypes=kernel.CloseHandle.argtypes=[c.c_void_p]
        handle=kernel.CreateMutexW(None,False,'FuruMuseAnimaSerial')
        if not handle:
            raise c.WinError(c.get_last_error())
        try:
            if kernel.WaitForSingleObject(handle,0xffffffff) not in (0,0x80):
                raise c.WinError(c.get_last_error())
            try:
                yield
            finally:
                kernel.ReleaseMutex(handle)
        finally:
            kernel.CloseHandle(handle)
    else:
        import fcntl
        lock=ROOT/'.anima.lock'
        if lock.is_symlink():
            raise ValueError('Invalid lock')
        with lock.open('a+b') as fp:
            fcntl.flock(fp.fileno(),fcntl.LOCK_EX)
            yield


def prompt_for(p):
    parts = [p.get('animaPrompt'), p.get('styleDescription'),p.get('colorMode'),
             p.get('setting'), p.get('cameraDirection'),p.get('action'),p.get('staging')]
    for a in p['actors']:
        parts += ['adult',a['name'],a.get('appearance'),a.get('outfit'),a.get('pose'),
                  a.get('expression'),a.get('gaze'),a.get('action'),*(a.get('props') or [])]
    parts.extend(p.get('notes',[]))
    if p.get('onScreenText'):
        parts.append('signage: '+' / '.join(p['onScreenText']))
    if p['dialogue'] or p.get('captions'):
        parts.append('leave upper space for lettering, faces below, no speech balloons')
    if not (p.get('action') or p.get('animaPrompt')):
        raise ValueError('action または animaPrompt が必要です')
    prompt=', '.join(part for part in parts if part)
    if re.search(r'(?i)<\s*(?:lora|lyco|embedding|hypernet)\s*:|[\x00]|CAST COUNT|BALLOON LAYOUT|Camera ID|SOURCE MEDIUM|PAGE FRAME|FRAME MEDIUM|計画ラベル|\b[MP]\d+\b|rect=|\[API IMAGE',prompt):
        raise ValueError('作画文に内部ラベルまたはモデル指定を混ぜないでください')
    return prompt


def sd_command(work,p,size,seed,out):
    if len(size)!=2 or any(type(v)!=int or not 256<=v<=2048 or v%8 for v in size):
        raise ValueError('size は [幅,高さ]、各256〜2048、8の倍数')
    if type(seed)!=int or not 0<=seed<2**31:
        raise ValueError('seed は0〜2147483647')
    prompt=prompt_for(p)
    profile=os.environ.get('FURU_ANIMA_PROFILE')
    if not profile:
        raise ValueError('FURU_ANIMA_PROFILE にVMのAnima設定を指定してください')
    config=json.loads(Path(profile).read_text(encoding='utf-8-sig'))
    exe=Path(config['executable'])
    if not exe.is_absolute() or not exe.is_file() or exe.suffix.lower() in ('.bat','.cmd'):
        raise ValueError('Anima executable must be an absolute local executable')
    args=config['args']
    if not isinstance(args,list) or not args or not all(isinstance(v,str) for v in args):
        raise ValueError('Anima args を確認してください')
    cmd=[str(exe),*args]
    if p.get('snapRef') is not None:
        if len(p['actors'])!=1:
            raise ValueError('SnapRef は1人のコマだけに指定できます')
        ref=safe(work,p['snapRef']).with_suffix('.png')
        if ref.is_symlink() or not ref.is_file() or ref.resolve().parent!=work:
            raise ValueError('参照 PNG が作品内にありません')
        ref_args=config.get('snapRefArgs',[])
        if not isinstance(ref_args,list) or ref_args.count('{ref}')!=1:
            raise ValueError('VMのsnapRefArgsに {ref} が必要です')
        cmd += [str(ref) if v=='{ref}' else v for v in ref_args]
    loras=p.get('loras',[])
    if not isinstance(loras,list):
        raise ValueError('loras は配列です')
    for name in loras:
        if not ID.fullmatch(name) or name not in config.get('loras',{}):
            raise ValueError('未登録のLoRAです')
        prompt+=' '+config['loras'][name]
    return [*cmd,'-W',str(size[0]),'-H',str(size[1]),'-s',str(seed),'-p',prompt,'-o',str(out)]


def generate(work_id, panel_ir, size, seed=None):
    prepared=normalize(panel_ir,True)
    p=prepared['ir']['panels'][0]
    work=folder(work_id)
    if seed is None:
        seed=secrets.randbelow(2**31)
    with serial():
        rev=Path(tempfile.mkdtemp(dir=work,prefix=f"panel-{p['index']}-"))
        out=rev/'art.png'
        cmd=sd_command(work,p,size,seed,out)
        # No shell, no process arguments supplied by the MCP caller apart from typed values.
        result=subprocess.run(cmd, stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL,timeout=1800,cwd=rev)
        if result.returncode or out.is_symlink() or not out.is_file():
            raise ValueError(f'Anima failed ({result.returncode}). 前回の絵は維持しました')
        render(image=str(out),size=size)
        json_write(rev/'source.json',dict(panel_ir=panel_ir,seed=seed,size=size,prompt=cmd[-3],
                                          sha256=hashlib.sha256(out.read_bytes()).hexdigest()))
        # Publish only after complete decoding and metadata persistence.
        pointer=work/f"panel-{p['index']}.current"
        temp=rev/'pointer'
        temp.write_text(rev.name,encoding='ascii')
        temp.replace(pointer)
    return dict(path=str(out),revision=rev.name,seed=seed,warnings=prepared['warnings'])


def source(work,p):
    index=p['index']
    pointer=work/f'panel-{index}.current'
    if pointer.is_symlink():
        raise ValueError('Invalid pointer')
    rev=p.get('revision') or (pointer.read_text(encoding='ascii') if pointer.exists() else '')
    if not rev.startswith(f'panel-{index}-'):
        raise ValueError(f'{index}コマ目を生成してください')
    art=safe(work,rev)/'art.png'
    if not art.is_file() or art.is_symlink() or art.resolve()!=art:
        raise ValueError(f'{index}コマ目のPNGがありません')
    record=art.with_name('source.json')
    if not record.is_file() or record.is_symlink():
        raise ValueError(f'{index}コマ目は検査済みの版を指定してください')
    meta=json.loads(record.read_text(encoding='utf8'))
    if meta['panel_ir']['index']!=index or hashlib.sha256(art.read_bytes()).hexdigest()!=meta['sha256']:
        raise ValueError(f'{index}コマ目の原画が検査済みの版と一致しません')
    return str(art)


def assemble(work_id, ir):
    prepared=normalize(ir)
    work=folder(work_id)
    paths=[source(work,p) for p in prepared['ir']['panels']]
    rev=Path(tempfile.mkdtemp(dir=work,prefix='page-'))
    warnings = render(ir=prepared['ir'],sources=paths,folder=str(rev))
    prepared['warnings'].extend(warnings)
    json_write(rev/'ir.json',ir)
    json_write(rev/'assembly.json',dict(**prepared,sources=paths))
    return dict(page=str(rev/'page.png'),sns=str(rev/'sns.png'),warnings=prepared['warnings'])
