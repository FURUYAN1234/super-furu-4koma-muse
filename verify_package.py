"""Verify the extracted package before installation."""
from pathlib import Path
import hashlib,json,sys
base=Path(__file__).resolve().parent
manifest=base/'SHA256SUMS.json'
expected=json.loads(manifest.read_text(encoding='utf8'))
actual={}
for path in base.rglob('*'):
    name=path.relative_to(base).as_posix()
    if path.is_symlink():
        sys.exit('Rejected symbolic link: '+name)
    if path.is_file() and path!=manifest:
        actual[name]=hashlib.sha256(path.read_bytes()).hexdigest()
if actual!=expected:
    for key in sorted(set(actual)|set(expected)):
        if actual.get(key)!=expected.get(key):
            print('Mismatch:',key)
    sys.exit(1)
print('Verified',len(actual),'files')
