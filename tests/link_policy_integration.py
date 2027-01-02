#!/usr/bin/env python3
"""Live X11 session events; only this test's own window is accessed."""
import ctypes as C, os, re, struct, subprocess, time
from pathlib import Path
from x11_test_utils import wait_viewable
browser=Path(os.environ['BROWSER']).resolve()
renderer=Path(os.environ['SESSION_RENDERER']).resolve()
import tempfile
fixture=b"<p>Test only</p>"
tmp=tempfile.TemporaryDirectory(prefix="bloodium-link-policy-")
root=Path(tmp.name)
fake_load=root/"fake-load"
fake_scroll=root/"fake-scroll"
template="""#!/usr/bin/python3
import sys,struct
H=struct.Struct('<4sBBBBIIHHI')
while True:
    raw=sys.stdin.buffer.read(24)
    if len(raw)!=24:break
    _,_,kind,_,_,ident,epoch,a,b,size=H.unpack(raw)
    sys.stdin.buffer.read(size)
    flag=FLAG
    color=bytes.fromhex('123456ff' if kind==1 else 'ff0000ff')
    pixels=color*(800*600)
    sys.stdout.buffer.write(H.pack(b'BLS1',1,4,flag,0,ident,epoch,0,600,len(pixels))+pixels)
    sys.stdout.buffer.flush()
"""
fake_load.write_text(template.replace('FLAG','1'));fake_load.chmod(0o700)
fake_scroll.write_text(template.replace('FLAG','0 if kind==1 else 1'));fake_scroll.chmod(0o700)
rejected=subprocess.run([str(browser),'--trusted-session-ui',str(fake_load)],input=fixture,capture_output=True,timeout=10)
assert rejected.returncode==4,rejected
print('ok - forged navigation during initial load is rejected before opening a window')
fake_patch=root/"fake-patch"
patch_marker=root/"patch-attempted"
fake_patch.write_text(f"""#!/usr/bin/python3
import sys,struct
from pathlib import Path
H=struct.Struct('<4sBBBBIIHHI')
while True:
    raw=sys.stdin.buffer.read(24)
    if len(raw)!=24:break
    _,_,kind,_,_,ident,epoch,a,b,size=H.unpack(raw)
    sys.stdin.buffer.read(size)
    if kind==1:
        pixels=bytes.fromhex('123456ff')*(800*600)
        sys.stdout.buffer.write(H.pack(b'BLS1',1,4,0,0,ident,epoch,0,600,len(pixels))+pixels)
    else:
        # Valid correlation and size, but only one row of the exposed area:
        # the broker must not reconstruct a partially uninitialized scroll.
        assert kind==7
        Path({str(patch_marker)!r}).write_text(str(b))
        body=struct.pack('<HHIHHHH',800,600,ident-1,0,1,599,1)+bytes.fromhex('ff0000ff')*800
        sys.stdout.buffer.write(H.pack(b'BLS4',4,8,0,0,ident,epoch,b,600,len(body))+body)
    sys.stdout.buffer.flush()
""")
fake_patch.chmod(0o700)
pattern=r'(0x[0-9a-f]+) "HematoBrowser - Bloodium local navigation"'
def windows():
    return set(re.findall(pattern,subprocess.check_output(['xwininfo','-root','-tree'],text=True)))
def test_rejected_scroll(renderer,description,marker=None):
    old=windows()
    p=subprocess.Popen([str(browser),'--trusted-session-ui',str(renderer)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    def children():
        return [int(v) for v in Path(f'/proc/{p.pid}/task/{p.pid}/children').read_text().split()]
    try:
        p.stdin.write(fixture);p.stdin.close()
        for i in range(60):
            fresh=windows()-old
            if len(fresh)==1:break
            if p.poll() is not None:raise AssertionError(p.stderr.read())
            time.sleep(.1)
        assert len(fresh)==1
        w=int(fresh.pop(),16)
        wait_viewable(p,w)
        x=C.CDLL('libX11.so.6')
        x.XOpenDisplay.restype=C.c_void_p; d=x.XOpenDisplay(None); assert d
        x.XGetImage.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_ulong,C.c_int]; x.XGetImage.restype=C.c_void_p
        x.XGetPixel.argtypes=[C.c_void_p,C.c_int,C.c_int];x.XGetPixel.restype=C.c_ulong
        x.XDestroyImage.argtypes=[C.c_void_p]
        x.XSendEvent.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_long,C.c_void_p]
        x.XFlush.argtypes=[C.c_void_p]
        x.XKeysymToKeycode.argtypes=[C.c_void_p,C.c_ulong];x.XKeysymToKeycode.restype=C.c_uint
        x.XInternAtom.argtypes=[C.c_void_p,C.c_char_p,C.c_int];x.XInternAtom.restype=C.c_ulong
        x.XCloseDisplay.argtypes=[C.c_void_p]
        def wait_color(expected, px=700,py=140):
            for _ in range(70):
                img=x.XGetImage(d,w,px,py,1,1,0xffffffff,2);assert img
                actual=x.XGetPixel(img,0,0);x.XDestroyImage(img)
                if actual==expected:return
                time.sleep(.1)
            raise AssertionError(f'expected {expected:06x}, got {actual:06x}')
        def event(kind,mask,px=0,py=0,key=0):
            e=bytearray(192)
            struct.pack_into('<i',e,0,kind);struct.pack_into('<Q',e,24,d);struct.pack_into('<Q',e,32,w)
            struct.pack_into('<ii',e,64,px,py);struct.pack_into('<I',e,84,key)
            struct.pack_into('<i',e,88,1)
            buf=(C.c_ubyte*192).from_buffer(e)
            assert x.XSendEvent(d,w,0,mask,C.byref(buf));x.XFlush(d)
        def click(px,py=20):event(4,4,px,py,1)
        def key(k):event(2,1,key=x.XKeysymToKeycode(d,k))
        wait_color(0x123456)
        active=children();assert len(active)==1
        assert os.getpgid(active[0])==active[0], "renderer must own its process group"
        event(4,4,80,99,5)
        for _ in range(70):
            if not Path(f'/proc/{active[0]}').exists():break
            time.sleep(.1)
        assert not Path(f'/proc/{active[0]}').exists()
        wait_color(0x123456)
        assert children()==[]
        if marker is not None: assert marker.exists(), "fake renderer never received incremental scroll"
        print("ok - "+description+" retains old pixels and reaps child")
        latest=[]
        protocols=x.XInternAtom(d,b'WM_PROTOCOLS',0);delete=x.XInternAtom(d,b'WM_DELETE_WINDOW',0)
        e=(C.c_ulong*24)();e[0]=33;e[2]=1;e[3]=d;e[4]=w;e[5]=protocols;e[6]=32;e[7]=delete
        assert x.XSendEvent(d,w,0,0,C.byref(e));x.XFlush(d)
        assert p.wait(timeout=5)==0
        x.XCloseDisplay(d)
        print('ok - link navigation window closes and reaps child')
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)
test_rejected_scroll(fake_scroll,"forged scroll navigation")
test_rejected_scroll(fake_patch,"incomplete exposed-row patch",patch_marker)
tmp.cleanup()
