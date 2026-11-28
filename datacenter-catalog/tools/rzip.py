import sys, urllib.request, ssl, zipfile, io, os
ctx=ssl.create_default_context(cafile='/root/.ccr/ca-bundle.crt')
class HF(io.RawIOBase):
    def __init__(s,url):
        s.url=url; s.pos=0; s.fetched=0
        r=urllib.request.urlopen(urllib.request.Request(url,method='HEAD'),context=ctx,timeout=60)
        s.size=int(r.headers['Content-Length'])
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.pos
    def seek(s,o,w=0):
        s.pos = o if w==0 else (s.pos+o if w==1 else s.size+o); return s.pos
    def read(s,n=-1):
        if n<0: n=s.size-s.pos
        if n==0 or s.pos>=s.size: return b''
        e=min(s.pos+n,s.size)-1
        r=urllib.request.Request(s.url,headers={'Range':f'bytes={s.pos}-{e}'})
        d=urllib.request.urlopen(r,context=ctx,timeout=120).read()
        s.pos+=len(d); s.fetched+=len(d); return d
    def readinto(s,b):
        d=s.read(len(b)); b[:len(d)]=d; return len(d)
url=sys.argv[1]; mode=sys.argv[2]
f=HF(url); z=zipfile.ZipFile(io.BufferedReader(f,buffer_size=1<<16))
if mode=='list':
    for i in z.infolist(): print(i.filename,i.file_size,i.compress_size)
else:
    out=sys.argv[3]; os.makedirs(out,exist_ok=True)
    for name in sys.argv[4:]:
        data=z.read(name); p=os.path.join(out,os.path.basename(name)); open(p,'wb').write(data); print('wrote',p,len(data))
print('fetched bytes',f.fetched,file=sys.stderr)
