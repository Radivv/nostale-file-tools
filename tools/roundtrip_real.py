"""Write every archive of a real game folder back unchanged and compare it byte for byte; decode and encode the pictures.

    python tools/roundtrip_real.py C:\\Nostale\\NostaleData

Nothing in the folder is changed (the copies go to the temp folder)."""
import collections
import filecmp
import glob
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from nostale_tools import zlibnos, nos
root = sys.argv[1] if len(sys.argv) > 1 else '.'
tmp = os.path.join(tempfile.gettempdir(), 'roundtrip.tmp')
res=collections.Counter(); bad=[]; pic=collections.Counter(); picbad=[]
t0=time.time()
for p in sorted(glob.glob(root+'/*.NOS')):
    name=os.path.basename(p)
    try:
        if zlibnos.is_zlib_archive(p):
            kind,ents=zlibnos.read_archive(p); zlibnos.write_archive(tmp,open(p,'rb').read(zlibnos.HEADER_SIZE),ents)
            same=filecmp.cmp(p,tmp,shallow=False); res['zlib same' if same else 'zlib DIFF']+=1
            if not same: bad.append(name)
            if kind in (7,11,12,24,103):
                for e in ents[::7]:
                    try:
                        d=e.data(); im=zlibnos.image(kind,d)
                        if not im or not im[0]: pic['no picture']+=1; continue
                        back=zlibnos.encode_image(kind,d,im[0],im[1],im[2])
                        if back==d: pic['same']+=1
                        else:
                            pic['DIFF']+=1
                            if len(picbad)<12: picbad.append((name,e.id,kind,d[:8].hex(),len(d),len(back),sum(a!=b for a,b in zip(d,back))))
                    except Exception as ex:
                        pic['ERR '+type(ex).__name__]+=1
                        if len(picbad)<12: picbad.append((name,e.id,kind,str(ex)[:60]))
        else:
            arch=list(nos.read_archive(p)); nos.write_archive(tmp,arch,nos.trailer(p) if hasattr(nos,'trailer') else b'')
            same=filecmp.cmp(p,tmp,shallow=False); res['text same' if same else 'text DIFF']+=1
            if not same: bad.append(name)
    except Exception as ex:
        res['ERR']+=1; bad.append((name,type(ex).__name__,str(ex)[:80]))
print(dict(res)); print('bad',bad); print(dict(pic)); print(picbad); print(round(time.time()-t0),'s')
