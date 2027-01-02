#!/usr/bin/env python3
"""Live GUI navigation. Synthetic input is sent only to the newly opened test window."""
import ctypes as C, os, re, struct, subprocess, time, tempfile
from pathlib import Path
from x11_test_utils import wait_viewable
browser=Path(os.environ['BROWSER']).resolve(); renderer=Path(os.environ['RENDERER']).resolve()
fixture=b'<style>html,body{background:#123456;margin:0}</style><h1>Demo</h1>'
pattern=r'(0x[0-9a-f]+) "HematoBrowser - Bloodium local navigation"'
def windows():
    return set(re.findall(pattern,subprocess.check_output(['xwininfo','-root','-tree'],text=True)))
old=windows()
# A test-only wrapper forwards to the real sandboxed renderer, recording each
# request ID/epoch; after an explicit sentinel file, corrupts one response.
tmp=tempfile.TemporaryDirectory(prefix="bloodium-navigation-")
log=Path(tmp.name)/"requests.log";fail=Path(tmp.name)/"fail";wrapper=Path(tmp.name)/"renderer"
wrapper.write_text(f"""#!/usr/bin/python3
import pathlib, struct, subprocess, sys
data=sys.stdin.buffer.read()
ident,epoch=struct.unpack_from('<II',data,8)
with open({str(log)!r},'a') as f:f.write(str(ident)+','+str(epoch)+'\\n')
if pathlib.Path({str(fail)!r}).exists():
    pathlib.Path({str(fail)!r}).unlink()
    sys.stdout.buffer.write(b'invalid frame')
else:
    result=subprocess.run([{str(renderer)!r}],input=data,capture_output=True)
    sys.stdout.buffer.write(result.stdout)
    sys.exit(result.returncode)
""")
wrapper.chmod(0o700)
p=subprocess.Popen([str(browser),'--trusted-local-ui',str(wrapper)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
try:
    p.stdin.write(fixture);p.stdin.close()
    for i in range(60):
        fresh=windows()-old
        if len(fresh)==1: break
        if p.poll() is not None: raise AssertionError(p.stderr.read())
        time.sleep(.1)
    assert len(fresh)==1,'test window not found'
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
    def wait_color(expected):
        for _ in range(70):
            img=x.XGetImage(d,w,700,140,1,1,0xffffffff,2);assert img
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
    click(735) # Demo
    wait_color(0x123456)
    print('ok - demo navigation changes the sandboxed rendered surface')
    click(25) # Back
    wait_color(0x1d3557)
    click(85) # Forward
    wait_color(0x123456)
    print('ok - back and forward restore the corresponding page')
    click(330) # Address field, clear then type internal address.
    for c in 'about:home':
        # colon key needs shift in US layout; use X11 ShiftMask.
        if c==':':
            e=bytearray(192);struct.pack_into('<i',e,0,2);struct.pack_into('<Q',e,24,d);struct.pack_into('<Q',e,32,w)
            struct.pack_into('<IIi',e,80,1,x.XKeysymToKeycode(d,ord(';')),1)
            buf=(C.c_ubyte*192).from_buffer(e);assert x.XSendEvent(d,w,0,1,C.byref(buf));x.XFlush(d)
        else:key(ord(c))
    key(0xff0d);wait_color(0x1d3557)
    print('ok - typed internal address navigates after Enter')
    click(330)
    for c in 'bad':key(ord(c))
    key(0xff0d);wait_color(0x1d3557)
    print('ok - invalid address leaves current page unchanged')
    def requests():
        return log.read_text().splitlines()
    before=len(requests())
    click(150) # Reload.
    for _ in range(60):
        if len(requests())>before:break
        time.sleep(.1)
    assert len(requests())==before+1
    wait_color(0x1d3557)
    print('ok - reload issues a fresh renderer request')
    before=len(requests());fail.touch();click(746)
    for _ in range(60):
        if len(requests())>before and not fail.exists():break
        time.sleep(.1)
    assert len(requests())==before+1 and not fail.exists()
    wait_color(0x1d3557)
    click(746);wait_color(0x123456)
    seq=[tuple(map(int,line.split(','))) for line in requests()]
    assert seq==[(i,i) for i in range(1,len(seq)+1)]
    print('ok - corrupt renderer frame does not replace current page; fresh correlated request recovers')

    protocols=x.XInternAtom(d,b'WM_PROTOCOLS',0);delete=x.XInternAtom(d,b'WM_DELETE_WINDOW',0)
    e=(C.c_ulong*24)();e[0]=33;e[2]=1;e[3]=d;e[4]=w;e[5]=protocols;e[6]=32;e[7]=delete
    assert x.XSendEvent(d,w,0,0,C.byref(e));x.XFlush(d)
    assert p.wait(timeout=5)==0
    x.XCloseDisplay(d)
finally:
    if p.poll() is None:p.terminate()
    p.wait(timeout=5)
    tmp.cleanup()
