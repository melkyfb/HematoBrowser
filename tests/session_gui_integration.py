#!/usr/bin/env python3
"""Live X11 session events; only this test's own window is accessed."""
import ctypes as C, os, re, struct, subprocess, time
from pathlib import Path
from x11_test_utils import wait_viewable
browser=Path(os.environ['BROWSER']).resolve()
renderer=Path(os.environ['SESSION_RENDERER']).resolve()
fixture=b"""<!doctype html><html><head><style>body{margin:0;background:#111111}button{display:block;width:100px;height:80px;background:#123456;border:0}div{height:1300px;background:#fedcba}</style></head><body><button id="b"></button><div></div><script>var n=0;var b=document.getElementById('b');b.addEventListener('click',function(){n++;if(n==1){b.style.backgroundColor='#aa3300';}else{b.style.backgroundColor='#0033aa';}});</script></body></html>"""
pattern=r'(0x[0-9a-f]+) "HematoBrowser - Bloodium local navigation"'
def windows():
    return set(re.findall(pattern,subprocess.check_output(['xwininfo','-root','-tree'],text=True)))
old=windows()
p=subprocess.Popen([str(browser),'--trusted-session-ui',str(renderer),'--script'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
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
    def wait_color(expected, px=80,py=99):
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
    wait_color(0x1d3557,700,140)
    original=children();assert len(original)==1
    click(746)
    wait_color(0x123456)
    active=children();assert len(active)==1 and active!=original
    assert not Path(f'/proc/{original[0]}').exists()
    click(80,99);wait_color(0xaa3300)
    click(80,99);wait_color(0x0033aa)
    assert children()==active
    print('ok - native mouse clicks preserve state in the same isolated renderer')
    event(4,4,80,99,5);wait_color(0xfedcba)
    event(4,4,80,99,4);wait_color(0x0033aa)
    print('ok - native wheel scroll and reverse scroll preserve page state')
    click(150);wait_color(0x123456)
    latest=children();assert len(latest)==1 and latest!=active
    assert not Path(f'/proc/{active[0]}').exists()
    print('ok - reload disposes of old document process and resets JavaScript')
    protocols=x.XInternAtom(d,b'WM_PROTOCOLS',0);delete=x.XInternAtom(d,b'WM_DELETE_WINDOW',0)
    e=(C.c_ulong*24)();e[0]=33;e[2]=1;e[3]=d;e[4]=w;e[5]=protocols;e[6]=32;e[7]=delete
    assert x.XSendEvent(d,w,0,0,C.byref(e));x.XFlush(d)
    assert p.wait(timeout=5)==0
    assert not Path(f'/proc/{latest[0]}').exists()
    x.XCloseDisplay(d)
    print('ok - close reaps persistent child')
finally:
    if p.poll() is None:p.terminate()
    p.wait(timeout=5)
