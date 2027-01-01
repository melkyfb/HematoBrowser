#!/usr/bin/env python3
"""BLS4 opt-in scroll patches reconstruct exact BLS1/BLS3 reference frames."""
import argparse, json, os, struct, subprocess
from pathlib import Path

renderer = Path(os.environ["SESSION_RENDERER"]).resolve()
H = struct.Struct("<4sBBBBIIHHI")
P = struct.Struct("<HHIHH")
B = struct.Struct("<HH")
EPOCH=41
HTML=(b"<style>body{margin:0;background:#fff}.card{height:420px;background:linear-gradient(to bottom,#123456,#98aabb)}"
      b".fixed{position:fixed;top:0;left:0;height:20px;width:100%;background:rgba(255,20,40,.6)}</style>"
      + b"<div class=card><p>Scroll text</p></div>"*8
      + b"<div class=fixed><svg width='20' height='20'><rect width='19' height='19' fill='red'/></svg></div>")

def request(ver,kind,id,x=0,y=0,body=b""):
    return H.pack(f"BLS{ver}".encode(),ver,kind,0,0,id,EPOCH,x,y,len(body))+body

def send(p,data):
    p.stdin.write(data);p.stdin.flush()

def read_reply(p,id,w,h,ver,previous=None):
    head=p.stdout.read(H.size)
    assert len(head)==H.size, "renderer closed without response"
    magic,v,kind,flags,reserved,ident,epoch,scroll,maximum,size=H.unpack(head)
    assert (flags,reserved,ident,epoch)==(0,0,id,EPOCH)
    assert scroll<=maximum<=16384
    raw=p.stdout.read(size)
    assert len(raw)==size
    if magic==b"BLS4":
        assert v==4 and kind==8 and previous is not None
        pixels,old_scroll,old_max,old_id=previous
        dw,dh,base_id,base_scroll,n=P.unpack_from(raw)
        assert (dw,dh,base_id,base_scroll,maximum)==(w,h,old_id,old_scroll,old_max)
        bands=[B.unpack_from(raw,P.size+i*B.size) for i in range(n)]
        delta=abs(scroll-old_scroll);assert delta<h
        row=w*4
        dst=bytearray(pixels)
        if scroll>old_scroll:dst[:(h-delta)*row]=pixels[delta*row:]
        elif scroll<old_scroll:dst[delta*row:]=pixels[:(h-delta)*row]
        pos=P.size+n*B.size
        covered=set()
        for top,rows in bands:
            assert 0<rows<=h-top
            assert not (covered & set(range(top,top+rows)))
            covered.update(range(top,top+rows))
            length=rows*row
            dst[top*row:(top+rows)*row]=raw[pos:pos+length]
            pos+=length
        assert pos==size and size<w*h*4
        if scroll>old_scroll: assert set(range(h-delta,h))<=covered
        elif scroll<old_scroll: assert set(range(delta))<=covered
        pixels=bytes(dst)
        patch=True
    else:
        assert (magic,v,kind)==(f"BLS{ver}".encode(),ver,4)
        if ver==3:
            assert struct.unpack_from("<HH",raw)==(w,h)
            raw=raw[4:]
        pixels=raw
        patch=False
    assert len(pixels)==w*h*4
    return (pixels,scroll,maximum,id),patch,H.size+size

def run(load,label,public=False):
    a,b=[subprocess.Popen([str(renderer)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE) for _ in range(2)]
    try:
        w,h,ver=800,600,1
        for p in (a,b):send(p,load)
        previous,_,_=read_reply(a,1,w,h,ver)
        expected,_,_=read_reply(b,1,w,h,ver)
        assert previous==expected
        mid=1; savings=0; total=0; patches=0; fallbacks=0
        for phase in range(2):
            if phase:
                mid+=1;w,h,ver=(1600,900,3) if public else (960,540,3)
                for p in (a,b):send(p,request(ver,6,mid,x=w,y=h))
                previous,_,_=read_reply(a,mid,w,h,ver)
                expected,_,_=read_reply(b,mid,w,h,ver)
                assert previous==expected
            offsets=(40,80,120,120,80,0,900,940,16384,16384,0)
            if public: offsets+=(600,601,640,800,1200,1240,1280,1800,1840,2500,2540,3000,3040,4000,4040,5000,5040,6000,6040,16384,16383,0)
            for offset in offsets:
                mid+=1
                send(a,request(ver,7,mid,y=offset))
                send(b,request(ver,3,mid,y=offset))
                actual,patch,bytes_a=read_reply(a,mid,w,h,ver,previous)
                expected,_,bytes_b=read_reply(b,mid,w,h,ver)
                assert actual==expected,(phase,offset)
                previous=actual
                savings+=bytes_b-bytes_a
                total+=bytes_b
                if patch:patches+=1
                else:fallbacks+=1
        if not public: assert patches>=14 and fallbacks>=4 and savings>0
        for p in (a,b):
            p.stdin.close();assert p.wait(timeout=5)==0
        print(f"ok - {label}: {patches} exact patches, {fallbacks} full fallbacks, {savings:,} of {total:,} IPC bytes saved ({100*savings/total:.1f}%)")
    finally:
        for p in (a,b):
            if p.poll() is None:p.kill()
            p.wait(timeout=5)
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--bundle",type=Path,action="append",default=[],help="optional authorized captured public document JSON")
args=parser.parse_args()
run(request(1,1,1,body=HTML),"synthetic")
for bundle in args.bundle:
    b=json.loads(bundle.read_text())
    doc={"html":b["html"],"styles":b.get("styles",[])}
    for key in ("images","fonts"):
        if b.get(key):doc[key]=b[key]
    raw=json.dumps(doc,ensure_ascii=False,separators=(",",":")).encode()
    chunks=[raw[i:i+4072] for i in range(0,len(raw),4072)]
    load=H.pack(b"BLS2",2,1,3,0,1,EPOCH,0,0,len(raw))+b"".join(H.pack(b"BLS2",2,5,0,0,1,EPOCH,i,0,len(c))+c for i,c in enumerate(chunks))
    run(load,bundle.name,public=True)
