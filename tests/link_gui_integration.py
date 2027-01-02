#!/usr/bin/env python3
"""Live X11 session events; only this test's own window is accessed."""
import ctypes as C, os, re, struct, subprocess, time
from pathlib import Path
from x11_test_utils import wait_viewable
browser=Path(os.environ['BROWSER']).resolve()
renderer=Path(os.environ['SESSION_RENDERER']).resolve()
fixture=b"""<style>body{margin:0;background:#123456}a{display:block;width:160px;height:40px;margin:0;background:#226699;color:white}</style><a href="https://example.invalid/">External</a><a id="cancel" href="about:home">Canceled</a><a href="about:home">Home</a><script>document.getElementById('cancel').addEventListener('click',function(e){e.preventDefault();});</script>"""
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
    wait_color(0x1d3557)
    click(746);wait_color(0x123456)
    original=children();assert len(original)==1
    click(80,64) # external: viewport y20
    time.sleep(.3);wait_color(0x123456);assert children()==original
    click(80,104) # canceled: viewport y60
    time.sleep(.3);wait_color(0x123456);assert children()==original
    print('ok - external and canceled links leave page and child unchanged')
    click(80,144) # home: viewport y100
    wait_color(0x1d3557)
    latest=children();assert len(latest)==1 and latest!=original
    assert not Path(f'/proc/{original[0]}').exists()
    print('ok - internal link opens registered page in a fresh renderer')
    click(25);wait_color(0x123456)
    latest=children()
    print('ok - link navigation participates in browser history')
    protocols=x.XInternAtom(d,b'WM_PROTOCOLS',0);delete=x.XInternAtom(d,b'WM_DELETE_WINDOW',0)
    e=(C.c_ulong*24)();e[0]=33;e[2]=1;e[3]=d;e[4]=w;e[5]=protocols;e[6]=32;e[7]=delete
    assert x.XSendEvent(d,w,0,0,C.byref(e));x.XFlush(d)
    assert p.wait(timeout=5)==0
    assert not Path(f'/proc/{latest[0]}').exists()
    x.XCloseDisplay(d)
    print('ok - link navigation window closes and reaps child')
finally:
    if p.poll() is None:p.terminate()
    p.wait(timeout=5)
