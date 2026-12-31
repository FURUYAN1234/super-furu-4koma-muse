"""An inert sd-cli double. Only copies an existing color swatch."""
from pathlib import Path
import shutil
import sys
import time

args=sys.argv[1:]
bank=Path(args[0])
if 'FAIL' in args[args.index('-p')+1]:
    sys.exit(5)
if 'BADPNG' in args[args.index('-p')+1]:
    Path(args[args.index('-o')+1]).write_bytes(b'bad')
    sys.exit(0)
lock=bank/'in-use'
with lock.open('x') as flag:
    time.sleep(.28)
    seed=args[args.index('-s')+1]
    shutil.copyfile(bank/(seed+'.png'),args[args.index('-o')+1])
lock.unlink()
