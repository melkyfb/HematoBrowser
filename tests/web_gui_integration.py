#!/usr/bin/env python3
"""Synthetic GUI acquisition or optional real public smoke. Only the new test window is targeted."""
import ctypes as C, os, re, struct, subprocess, time, tempfile
from pathlib import Path
from x11_test_utils import wait_viewable
browser=Path(os.environ['BROWSER']).resolve()
renderer=Path(os.environ['SESSION_RENDERER']).resolve()
real=os.getenv('REAL_WEB_SMOKE')=='1'
pattern=r'(0x[0-9a-f]+) "HematoBrowser - Bloodium HTTPS laboratory"'
def windows():
    return set(re.findall(pattern,subprocess.check_output(['xwininfo','-root','-tree'],text=True)))
old=windows()
tmp=tempfile.TemporaryDirectory(prefix='bloodium-web-gui-')
log=Path(tmp.name)/'calls';worker=Path(tmp.name)/'network'
worker.write_text(f"""#!/usr/bin/python3
import json,sys,os,time
from pathlib import Path
url=sys.argv[2]
with Path({str(log)!r}).open('a') as f:f.write(url+'\\n')
result={{'url':url,'html':'<style>html,body{{background:#234567;margin:0}}</style><p>Safe</p><script>document.body.style.background="#ff0000";</script>','status':200,'redirects':0}}
if url.endswith('/start'):result.update(url='https://example.com/final',redirects=1)
if url.endswith('/bad'):result.update(url='https://other.example/')
if url.endswith('/slow') or url.endswith('/timeout'):
    Path({str(log)+'-pid'!r}).write_text(str(os.getpid()))
    time.sleep(30 if url.endswith('/timeout') else 8)
    result.update(html='<style>html,body{{background:#aa0000}}</style>')
if url.endswith('/image'):result.update(html='<style>body{{margin:0;background:#112233}}</style><img src="/a.png" width="800" height="600">',images=[{{'src':'/a.png','url':'https://example.com/a.png','mime':'image/png','data':'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/iZk9HQAAAABJRU5ErkJggg=='}}])
if url.endswith('/styles'):result.update(html='<style>body{{margin:0;background:#444444}}</style><link rel="stylesheet" href="/a.css"><p>styled</p>',styles=[{{'href':'/a.css','url':'https://example.com/a.css','css':'body{{background:#287755}}'}}])
if url.endswith('/forgedstyle'):result.update(html='<style>body{{margin:0;background:#aa0000}}</style><link rel="stylesheet" href="/a.css">',styles=[{{'href':'/a.css','url':'https://other.example/a.css','css':'body{{background:#ff0000}}'}}])
if url.endswith('/links'):result.update(html='<style>body{{margin:0;background:#315270}}a{{display:block;height:40px;width:160px;background:#226699}}</style><a href="/next">Next</a><a href="https://other.example/">External</a><a href="javascript:alert(1)">Bad</a><a href="/redirectevil">Redirect</a>')
if url.endswith('/next'):result.update(html='<style>body{{margin:0;background:#614263}}</style><p>Next page</p>')
if url.endswith('/redirectevil'):result.update(url='https://other.example/',redirects=1)
if url.endswith('/segmented'):result.update(html='<style>html,body{{background:#315270}}</style>')
if url.endswith('/forgedintent'):Path({str(log)+'-forge'!r}).touch()
if url.endswith('/stallrenderer'):Path({str(log)+'-stall'!r}).touch()
if url.endswith('/large') or url.endswith('/stallrenderer'):result.update(html='<!--'+'x'*65000+'--><style>body{{margin:0;background:#426384}}</style>')
raw=json.dumps(result,separators=(',',':'))
if url.endswith('/segmented'):
    sys.stdout.write(raw[:15]);sys.stdout.flush();time.sleep(.35)
    sys.stdout.write(raw[15:]);sys.stdout.flush();time.sleep(.35)
else:sys.stdout.write(raw)
""")
worker.chmod(0o700)
network=Path(os.environ['NETWORK']).resolve() if real else worker
if not real:
    proxy=Path(tmp.name)/'renderer'
    proxy.write_text(f"""#!/usr/bin/python3
import os,time,sys,struct
from pathlib import Path
marker=Path({str(log)+'-stall'!r})
if marker.exists():
    marker.unlink()
    Path({str(log)+'-rendererpid'!r}).write_text(str(os.getpid()))
    time.sleep(30)
elif Path({str(log)+'-forge'!r}).exists():
    Path({str(log)+'-forge'!r}).unlink()
    H=struct.Struct('<4sBBBBIIHHI')
    r=sys.stdin.buffer
    out=sys.stdout.buffer
    head=H.unpack(r.read(24))
    assert head[0]==b'BLS2'
    total=head[-1]
    while total:
        chunk=H.unpack(r.read(24))
        body=r.read(chunk[-1])
        total-=len(body)
    pixels=bytes.fromhex('345678ff')*(800*600)
    out.write(H.pack(b'BLS1',1,4,0,0,1,head[6],0,600,len(pixels))+pixels)
    out.flush()
    e=H.unpack(r.read(24))
    pixels=bytes.fromhex('ff0000ff')*(800*600)
    # A public renderer is not allowed to emit trusted about:home intent.
    out.write(H.pack(b'BLS1',1,4,1,0,e[5],e[6],0,600,len(pixels))+pixels)
    out.flush()
    time.sleep(30)
else:
    os.execv({str(renderer)!r},[{str(renderer)!r}])
""")
    proxy.chmod(0o700)
    renderer=proxy
p=subprocess.Popen([str(browser),'--experimental-web-ui',str(renderer),str(network)],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
try:
    for _ in range(100):
        fresh=windows()-old
        if len(fresh)==1:break
        if p.poll() is not None:raise AssertionError(p.stderr.read())
        time.sleep(.1)
    assert len(fresh)==1
    w=int(fresh.pop(),16)
    wait_viewable(p,w)
    x=C.CDLL('libX11.so.6')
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
        assert x.XGetGeometry(d,w,C.byref(root),C.byref(px),C.byref(py),C.byref(width),C.byref(height),C.byref(border),C.byref(depth))
        return width.value,height.value
    def resize(width,height):
        x.XResizeWindow(d,w,width,height);x.XFlush(d)
        for _ in range(60):
            if geometry()==(width,height):
                time.sleep(.1);return True
            time.sleep(.025)
        return False
    def wait_color(expected, attempts=200):
        for _ in range(attempts):
            img=x.XGetImage(d,w,700,140,1,1,0xffffffff,2);assert img
            actual=x.XGetPixel(img,0,0);x.XDestroyImage(img)
            if actual==expected:return
            time.sleep(.1)
        raise AssertionError(f'expected {expected:06x}, got {actual:06x}')
    def event(kind,mask,px=0,py=0,key=0,shift=0):
        e=bytearray(192);struct.pack_into('<i',e,0,kind);struct.pack_into('<Q',e,24,d);struct.pack_into('<Q',e,32,w)
        struct.pack_into('<ii',e,64,px,py);struct.pack_into('<IIi',e,80,shift,key,1)
        buf=(C.c_ubyte*192).from_buffer(e);assert x.XSendEvent(d,w,0,mask,C.byref(buf));x.XFlush(d)
    def click(px,py=20):event(4,4,px,py,1)
    def key(k,shift=0):event(2,1,key=x.XKeysymToKeycode(d,k),shift=shift)
    def address(value):
        key(ord('l'),4)  # Ctrl+L focuses/replaces the address
        for c in value:
            if c==':':key(ord(';'),1)
            else:key(ord(c))
        key(0xff0d)
    def calls():
        return log.read_text().splitlines() if log.exists() else []
    def wait_calls(n):
        for _ in range(100):
            if len(calls())>=n:return
            time.sleep(.1)
        raise AssertionError(calls())
    wait_color(0x1d3557)
    # Public shell has a dedicated non-overlapping status strip, unlike
    # the legacy trusted fixture. Probe the outer margin beyond favorite
    # controls; inspect only our own test window.
    img=x.XGetImage(d,w,799,87,1,1,0xffffffff,2);assert img
    actual=x.XGetPixel(img,0,0);x.XDestroyImage(img)
    assert actual==0x131a24, f'expected dedicated status strip, got {actual:06x}'
    if resize(960,720):
        img=x.XGetImage(d,w,959,87,1,1,0xffffffff,2);assert img
        actual=x.XGetPixel(img,0,0);x.XDestroyImage(img)
        assert actual==0x131a24, f'chrome does not track larger window: {actual:06x}'
        assert resize(800,708), geometry()
        print('ok - public window resize expands chrome; fixed verified content remains clipped')
    elif os.environ.get('REQUIRE_GUI_RESIZE')=='1':
        raise AssertionError(f'window manager did not allow requested size: {geometry()}')
    else:
        print('skip - window manager declined programmatic resize')
    address('https://example.com/' if real else 'https://example.com/start')
    if real:
        wait_color(0xffffff)
        print('ok - actual public HTTPS rendered in isolated GUI')
    else:
        wait_color(0x234567)
        assert calls()==['https://example.com/start']
        print('ok - GUI acquires HTTPS through dedicated worker and renders with remote JS off')
        key(ord('r'),4);wait_calls(2);wait_color(0x234567)
        assert calls()[-1]=='https://example.com/final'
        print('ok - reload uses validated final redirected address')
        address('https://example.com/bad');wait_calls(3);time.sleep(.25);wait_color(0x234567)
        address('http://example.com/');time.sleep(.25);assert len(calls())==3
        print('ok - invalid or forged navigation preserves the displayed document')
        key(0xff51,8);wait_color(0x1d3557)
        key(0xff53,8);wait_color(0x234567);assert calls()[-1]=='https://example.com/final'
        print('ok - history restores the verified HTTPS address')
        def slow(path='slow'):
            pidfile=Path(str(log)+'-pid')
            pidfile.unlink(missing_ok=True)
            address('https://example.com/'+path)
            until=time.monotonic()+3
            while not pidfile.exists() and time.monotonic()<until:time.sleep(.025)
            assert pidfile.exists(), 'slow worker did not start'
            return int(pidfile.read_text())
        def reaped(pid,seconds=2):
            until=time.monotonic()+seconds
            while Path(f'/proc/{pid}').exists() and time.monotonic()<until:time.sleep(.025)
            assert not Path(f'/proc/{pid}').exists(), 'cancelled worker remained alive or zombie'
        pid=slow()
        key(0xff1b)
        reaped(pid)
        wait_color(0x234567)
        print('ok - Escape promptly cancels and reaps HTTPS without replacing current page')
        pid=slow()
        click(700)
        reaped(pid)
        wait_color(0x1d3557)
        print('ok - newer navigation supersedes a stalled worker and restores previous page')
        click(25);wait_color(0x234567)
        n=len(calls());address('https://example.com/segmented');wait_calls(n+1)
        wait_color(0x315270)
        n=len(calls());click(150);wait_calls(n+1)
        assert calls()[-1]=='https://example.com/segmented'
        wait_color(0x315270)
        print('ok - segmented response waits for complete output and successful exit')
        pid=slow('timeout')
        reaped(pid,14)
        wait_color(0x315270)
        print('ok - expired worker is reaped and previous frame survives')
        address('https://example.com/large');wait_color(0x426384)
        print('ok - browser renders a large static HTTPS document via BLS2')
        address('https://example.com/stallrenderer')
        until=time.monotonic()+3
        marker=Path(str(log)+'-rendererpid')
        while not marker.exists() and time.monotonic()<until:time.sleep(.025)
        assert marker.exists(), 'stalled renderer did not start'
        reaped(int(marker.read_text()),7)
        wait_color(0x426384)
        print('ok - full renderer pipe times out, reaps child and preserves prior frame')
        address('https://example.com/links');wait_color(0x315270)
        before=len(calls())
        click(70,168);time.sleep(.25)
        click(70,208);time.sleep(.25)
        assert len(calls())==before, 'external or script link sent to network'
        click(70,128);wait_color(0x614263)
        assert calls()[-1]=='https://example.com/next'
        click(25);wait_color(0x315270)
        before=len(calls());click(70,248);wait_calls(before+1)
        time.sleep(.25);wait_color(0x315270)
        print('ok - clicks follow same-origin HTTPS links; external, script and forged redirect blocked')
        address('https://example.com/styles');wait_color(0x287755)
        before=len(calls());address('https://example.com/forgedstyle');wait_calls(before+1)
        time.sleep(.2);wait_color(0x287755)
        print('ok - linked CSS renders with cascade order; forged resource keeps prior frame')
        address('https://example.com/image');wait_color(0xff0000)
        print('ok - isolated GUI paints decoded static image')
        before=len(calls())
        key(ord('t'),4);wait_color(0x1d3557,20)
        assert len(calls())==before
        address('https://example.com/next');wait_color(0x614263)
        key(0xff09,4);wait_color(0xff0000)
        wait_calls(before+2);assert calls()[-1]=='https://example.com/image'
        key(ord('w'),4);wait_color(0x614263)
        wait_calls(before+3);assert calls()[-1]=='https://example.com/next'
        pid=slow()
        key(ord('t'),4);reaped(pid);wait_color(0x1d3557)
        key(ord('w'),4);wait_color(0x614263)
        print('ok - bounded tabs retain independent addresses and pixels; switching cancels obsolete acquisitions')
        address('https://example.com/forgedintent');wait_color(0x345678)
        n=len(calls())
        click(300,150)
        time.sleep(.5)
        img=x.XGetImage(d,w,700,140,1,1,0xffffffff,2);assert img
        actual=x.XGetPixel(img,0,0);x.XDestroyImage(img)
        assert actual==0x345678, f'forged public intent replaced validated pixels: {actual:06x}'
        assert len(calls())==n
        print('ok - impossible local navigation intent in public renderer rejected before painting')
        pid=slow()
    protocols=x.XInternAtom(d,b'WM_PROTOCOLS',0);delete=x.XInternAtom(d,b'WM_DELETE_WINDOW',0)
    e=(C.c_ulong*24)();e[0]=33;e[2]=1;e[3]=d;e[4]=w;e[5]=protocols;e[6]=32;e[7]=delete
    assert x.XSendEvent(d,w,0,0,C.byref(e));x.XFlush(d)
    assert p.wait(timeout=5)==0
    if not real:reaped(pid)
    x.XCloseDisplay(d)
finally:
    if p.poll() is None:p.terminate()
    p.wait(timeout=5);tmp.cleanup()
