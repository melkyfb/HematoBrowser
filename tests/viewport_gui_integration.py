#!/usr/bin/env python3
"""Real X11 window, synthetic public site; responsive viewport and fail-closed frame validation."""
import ctypes as C
import os
import re
import struct
import subprocess
import tempfile
import time
from pathlib import Path
from x11_test_utils import wait_viewable

browser = Path(os.environ["BROWSER"]).resolve()
renderer = Path(os.environ["SESSION_RENDERER"]).resolve()
pattern = r'(0x[0-9a-f]+) "HematoBrowser - Bloodium HTTPS laboratory"'
def windows():
    return set(re.findall(pattern, subprocess.check_output(["xwininfo", "-root", "-tree"], text=True)))

old = windows()
tmp = tempfile.TemporaryDirectory(prefix="bloodium-viewport-gui-")
path = Path(tmp.name)
log, marker, worker, proxy = (path/n for n in ("calls", "forge", "network", "renderer"))
worker.write_text(f"""#!/usr/bin/python3
import json,sys
from pathlib import Path
url=sys.argv[2]
with Path({str(log)!r}).open("a") as f:f.write(url+"\\n")
html='<style>html,body{{margin:0;background:#112233}}a{{display:block;width:100%;height:100px;background:#aa3300}}@media(width>=900px){{a{{background:#33aa00}}}}</style><a href="/next"></a>'
if url.endswith("/next"):html='<style>html,body{{margin:0;background:#2468ac}}</style>'
if url.endswith("/forged"):Path({str(marker)!r}).touch()
print(json.dumps({{"url":url,"html":html,"status":200,"redirects":0}},separators=(",",":")),end="")
""")
worker.chmod(0o700)
proxy.write_text(f"""#!/usr/bin/python3
import os,sys,struct,time
from pathlib import Path
marker=Path({str(marker)!r})
if not marker.exists():os.execv({str(renderer)!r},[{str(renderer)!r}])
marker.unlink()
H=struct.Struct("<4sBBBBIIHHI")
r=sys.stdin.buffer;o=sys.stdout.buffer
header=H.unpack(r.read(24))
assert header[0]==b'BLS2' and header[5]==1
remaining=header[-1]
while remaining:
    chunk=H.unpack(r.read(24));body=r.read(chunk[-1]);remaining-=len(body)
px=bytes.fromhex("773355ff")*(800*600)
o.write(H.pack(b'BLS1',1,4,0,0,1,header[6],0,0,len(px))+px);o.flush()
req=H.unpack(r.read(24))
assert req[0]==b'BLS3' and req[2]==6
w,h=req[7],req[8]
# Correct length and generation; wrong dimension prefix. Must not paint.
bad=struct.pack("<HH",h,w)+bytes.fromhex("ff0000ff")*(w*h)
o.write(H.pack(b'BLS3',3,4,0,0,req[5],req[6],0,0,len(bad))+bad);o.flush()
time.sleep(30)
""")
proxy.chmod(0o700)
p=subprocess.Popen([str(browser),"--responsive-web-ui",str(proxy),str(worker)],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
try:
    for _ in range(100):
        fresh=windows()-old
        if len(fresh)==1:break
        assert p.poll() is None, p.stderr.read() if p.poll() is not None else ""
        time.sleep(.1)
    assert len(fresh)==1
    win=int(fresh.pop(),16)
    wait_viewable(p,win)
    x=C.CDLL("libX11.so.6")
    x.XOpenDisplay.restype=C.c_void_p;d=x.XOpenDisplay(None);assert d
    x.XGetImage.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_ulong,C.c_int];x.XGetImage.restype=C.c_void_p
    x.XGetPixel.argtypes=[C.c_void_p,C.c_int,C.c_int];x.XGetPixel.restype=C.c_ulong
    x.XDestroyImage.argtypes=[C.c_void_p]
    x.XSendEvent.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_long,C.c_void_p]
    x.XFlush.argtypes=[C.c_void_p]
    x.XKeysymToKeycode.argtypes=[C.c_void_p,C.c_ulong];x.XKeysymToKeycode.restype=C.c_uint
    x.XInternAtom.argtypes=[C.c_void_p,C.c_char_p,C.c_int];x.XInternAtom.restype=C.c_ulong
    x.XCloseDisplay.argtypes=[C.c_void_p]
    x.XResizeWindow.argtypes=[C.c_void_p,C.c_ulong,C.c_uint,C.c_uint]
    x.XGetGeometry.argtypes=[C.c_void_p,C.c_ulong,C.POINTER(C.c_ulong),C.POINTER(C.c_int),C.POINTER(C.c_int),C.POINTER(C.c_uint),C.POINTER(C.c_uint),C.POINTER(C.c_uint),C.POINTER(C.c_uint)]
    def geometry():
        root=C.c_ulong();px=C.c_int();py=C.c_int()
        width=C.c_uint();height=C.c_uint();border=C.c_uint();depth=C.c_uint()
        assert x.XGetGeometry(d,win,C.byref(root),C.byref(px),C.byref(py),C.byref(width),C.byref(height),C.byref(border),C.byref(depth))
        return width.value,height.value
    def resize(w,h):
        x.XResizeWindow(d,win,w,h);x.XFlush(d)
        for _ in range(80):
            if geometry()==(w,h):return
            time.sleep(.05)
        raise AssertionError(f"resize not applied: {geometry()}")
    def color(px,py):
        img=x.XGetImage(d,win,px,py,1,1,0xffffffff,2);assert img
        value=x.XGetPixel(img,0,0);x.XDestroyImage(img)
        return value
    def wait_color(px,py,expected):
        for _ in range(150):
            actual=color(px,py)
            if actual==expected:return
            assert p.poll() is None
            time.sleep(.1)
        raise AssertionError(f"expected {expected:06x}, got {actual:06x} at {px},{py}")
    def event(kind,mask,px=0,py=0,key=0,shift=0):
        e=bytearray(192);struct.pack_into("<i",e,0,kind);struct.pack_into("<Q",e,24,d);struct.pack_into("<Q",e,32,win)
        struct.pack_into("<ii",e,64,px,py);struct.pack_into("<IIi",e,80,shift,key,1)
        buf=(C.c_ubyte*192).from_buffer(e);assert x.XSendEvent(d,win,0,mask,C.byref(buf));x.XFlush(d)
    def key(k,shift=0):event(2,1,key=x.XKeysymToKeycode(d,k),shift=shift)
    def address(value):
        key(ord("l"),4)
        for c in value:
            if c==":":key(ord(";"),1)
            else:key(ord(c))
        key(0xff0d)
    resize(800,708)
    address("https://example.com/reflow")
    wait_color(700,130,0xaa3300)
    resize(960,720)
    wait_color(900,130,0x33aa00)
    wait_color(900,700,0x112233)
    # A click in the newly exposed area uses the actual BLS3 coordinates.
    event(4,4,900,130,1)
    wait_color(900,130,0x2468ac)
    assert log.read_text().splitlines()[-1]=="https://example.com/next"
    key(0xff51,8)
    wait_color(900,130,0x33aa00)
    resize(640,600)
    wait_color(600,130,0xaa3300)
    print("ok - real X11 resize changes media query and full raster; expanded-area click and history work")
    key(ord("t"),4)
    wait_color(600,130,0x1d3557)
    address("https://example.com/next")
    wait_color(600,130,0x2468ac)
    resize(960,720)
    wait_color(900,130,0x2468ac)
    key(0xff09,4)
    wait_color(900,130,0x33aa00)
    key(ord("w"),4)
    wait_color(900,130,0x2468ac)
    print("ok - tabs restore dimension-matched snapshots and reflow active document")
    address("https://example.com/forged")
    wait_color(700,130,0x773355)
    time.sleep(.5)
    assert color(700,130)==0x773355 and color(900,130)==0x0d1219
    print("ok - forged BLS3 dimension prefix cannot replace last verified pixels")
    protocols=x.XInternAtom(d,b"WM_PROTOCOLS",0);delete=x.XInternAtom(d,b"WM_DELETE_WINDOW",0)
    e=(C.c_ulong*24)();e[0]=33;e[2]=1;e[3]=d;e[4]=win;e[5]=protocols;e[6]=32;e[7]=delete
    assert x.XSendEvent(d,win,0,0,C.byref(e));x.XFlush(d)
    assert p.wait(timeout=5)==0
    x.XCloseDisplay(d)
finally:
    if p.poll() is None:p.terminate()
    p.wait(timeout=5);tmp.cleanup()
