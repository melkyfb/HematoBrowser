#!/usr/bin/env python3
"""Exercise HematoBrowser as a real X11 BEF host, without a network worker."""
import ctypes as C
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import time
import zlib

BROWSER = Path(os.environ["BROWSER"]).resolve()
RENDERER = Path(os.environ["SESSION_RENDERER"]).resolve()
TITLE = "HematoBrowser - BEF trusted local"
FIXTURE = b"""
<style>
html,body{margin:0;background:#112233}
a{display:block;width:160px;height:40px;background:#224466;color:#fff}
#top{height:220px;background:#123456}
#bottom{height:900px;background:#456789}
@media(max-width:400px){#top{background:#257733}}
</style>
<a href="https://example.invalid/">External link</a>
<a href="about:demo">Local intent</a>
<div id="top">Static fixture</div><div id="bottom">Scrolled fixture</div>
<script>document.getElementById("top").style.backgroundColor="#ff0000";</script>
"""

def windows():
    return set(re.findall(r'(0x[0-9a-f]+) "' + re.escape(TITLE),
                          subprocess.check_output(["xwininfo", "-root", "-tree"], text=True)))

def launch(renderer, fixture=FIXTURE, mode="--embedded-local-ui", extra=()):
    before = windows()
    p = subprocess.Popen([str(BROWSER), mode, str(renderer), *extra],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    p.stdin.write(fixture)
    p.stdin.close()
    try:
        until(p, lambda: len(windows()-before)==1, "embedded window did not open")
        window=(windows()-before).pop()
        # The title is set before XMapWindow. The root tree can already
        # contain this window, but XGetImage on an unmapped window is a
        # fatal X11 BadMatch rather than a transient pixel mismatch.
        def viewable():
            result=subprocess.run(["xwininfo","-id",window],capture_output=True,text=True)
            return result.returncode==0 and re.search(r"Map State:\s+IsViewable",result.stdout) is not None
        until(p,viewable,"embedded window did not become viewable")
        return p,int(window,16)
    except BaseException:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)
        raise

def until(p, predicate, description, seconds=7):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        if p.poll() is not None:
            raise AssertionError((description,p.returncode,p.stderr.read()))
        if predicate():return
        time.sleep(.025)
    raise AssertionError(description)

def child_ids(p):
    return [int(i) for i in Path(f"/proc/{p.pid}/task/{p.pid}/children").read_text().split()]

x=C.CDLL("libX11.so.6")
x.XOpenDisplay.restype=C.c_void_p
d=x.XOpenDisplay(None)
assert d
x.XGetImage.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_ulong,C.c_int]
x.XGetImage.restype=C.c_void_p
x.XGetPixel.argtypes=[C.c_void_p,C.c_int,C.c_int]
x.XGetPixel.restype=C.c_ulong
x.XDestroyImage.argtypes=[C.c_void_p]
x.XSendEvent.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_long,C.c_void_p]
x.XFlush.argtypes=[C.c_void_p]
x.XResizeWindow.argtypes=[C.c_void_p,C.c_ulong,C.c_uint,C.c_uint]
x.XInternAtom.argtypes=[C.c_void_p,C.c_char_p,C.c_int]
x.XInternAtom.restype=C.c_ulong
x.XCloseDisplay.argtypes=[C.c_void_p]
x.XKeysymToKeycode.argtypes=[C.c_void_p,C.c_ulong]
x.XKeysymToKeycode.restype=C.c_uint
x.XFetchName.argtypes=[C.c_void_p,C.c_ulong,C.POINTER(C.c_void_p)]
x.XFree.argtypes=[C.c_void_p]

def pixel(w,px,py):
    img=x.XGetImage(d,w,px,py,1,1,0xffffffff,2)
    assert img
    result=x.XGetPixel(img,0,0)
    x.XDestroyImage(img)
    return result

def click(w,px,py,button=1):
    e=bytearray(192)
    struct.pack_into("<i",e,0,4)
    struct.pack_into("<Q",e,24,d)
    struct.pack_into("<Q",e,32,w)
    struct.pack_into("<ii",e,64,px,py)
    struct.pack_into("<Ii",e,84,button,1)
    buf=(C.c_ubyte*192).from_buffer(e)
    assert x.XSendEvent(d,w,0,4,C.byref(buf))
    x.XFlush(d)

def key(w,keysym,state=0):
    e=bytearray(192)
    struct.pack_into("<i",e,0,2)
    struct.pack_into("<Q",e,24,d)
    struct.pack_into("<Q",e,32,w)
    struct.pack_into("<IIi",e,80,state,x.XKeysymToKeycode(d,keysym),1)
    buf=(C.c_ubyte*192).from_buffer(e)
    assert x.XSendEvent(d,w,0,1,C.byref(buf))
    x.XFlush(d)

def window_title(w):
    value=C.c_void_p()
    assert x.XFetchName(d,w,C.byref(value))
    name=C.string_at(value).decode()
    x.XFree(value)
    return name

def resize(w,width,height):
    x.XResizeWindow(d,w,width,height)
    x.XFlush(d)

def close(p,w):
    e=(C.c_ulong*24)()
    e[0]=33;e[2]=1;e[3]=d;e[4]=w
    e[5]=x.XInternAtom(d,b"WM_PROTOCOLS",0);e[6]=32
    e[7]=x.XInternAtom(d,b"WM_DELETE_WINDOW",0)
    assert x.XSendEvent(d,w,0,0,C.byref(e))
    x.XFlush(d)
    assert p.wait(timeout=5)==0

def reap_assert(pid):
    assert not Path(f"/proc/{pid}").exists(), f"renderer {pid} was not reaped"

p,w=launch(RENDERER)
try:
    until(p,lambda: pixel(w,250,150)==0x123456,"static page pixels absent or remote script executed")
    children=child_ids(p)
    assert len(children)==1, children
    pid=children[0]
    print("ok - native BEF shows trusted static fixture, never executing script")

    click(w,10,20)
    until(p,lambda: "navigation blocked" in window_title(w),"external link not reported blocked")
    assert child_ids(p)==[pid] and pixel(w,250,150)==0x123456
    click(w,10,60)
    # The next validated local suggestion is typed but never followed in single-view mode.
    until(p,lambda:"Local Demo suggested" in window_title(w),"single-view Demo suggestion not shown")
    assert child_ids(p)==[pid]
    assert pixel(w,250,150)==0x123456
    print("ok - link intents cannot open URLs or replace the embedded document")

    resize(w,320,240)
    until(p,lambda: pixel(w,250,150)==0x257733,"resize did not reflow media query")
    assert child_ids(p)==[pid]
    print("ok - native resize dispatches a new validated BEF frame")

    for _ in range(3):click(w,250,150,5)
    until(p,lambda: pixel(w,250,150)==0x456789,"wheel did not scroll embedded frame")
    for _ in range(3):click(w,250,150,4)
    until(p,lambda: pixel(w,250,150)==0x257733,"reverse wheel did not restore pixels")
    assert child_ids(p)==[pid]
    print("ok - wheel events update the same embedded session and preserve exact offsets")

    close(p,w)
    reap_assert(pid)
    print("ok - window-manager close consumes BEF session and reaps renderer")
finally:
    if p.poll() is None:p.terminate()
    p.wait(timeout=5)

with tempfile.TemporaryDirectory(prefix="bef-host-fault-") as tmp:
    wrapper=Path(tmp)/"renderer"
    wrapper.write_text("""#!/usr/bin/python3
import sys,struct
H=struct.Struct('<4sBBBBIIHHI')
magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(sys.stdin.buffer.read(H.size))
sys.stdin.buffer.read(n)
sys.stdout.buffer.write(H.pack(b'BLS1',1,4,0,0,seq,epoch,0,0,800*600*4))
sys.stdout.buffer.write(bytes.fromhex('224466ff')*(800*600))
sys.stdout.buffer.flush()
magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(sys.stdin.buffer.read(H.size))
# Wrong epoch, no valid body: the broker must reject and retire this renderer.
sys.stdout.buffer.write(H.pack(b'BLS1',1,4,0,0,seq,epoch+1,0,0,800*600*4))
sys.stdout.buffer.flush()
sys.stdin.buffer.read()
""")
    wrapper.chmod(0o700)
    p,w=launch(wrapper)
    try:
        until(p,lambda: pixel(w,250,150)==0x224466,"fixture did not show")
        children=child_ids(p)
        assert len(children)==1
        pid=children[0]
        click(w,10,10)
        until(p,lambda: "renderer lost" in window_title(w),"malformed renderer frame not rejected")
        until(p,lambda: not Path(f"/proc/{pid}").exists(),"bad renderer not reaped")
        assert pixel(w,250,150)==0x224466, "malformed frame replaced accepted pixels"
        click(w,10,10)
        time.sleep(.1)
        assert child_ids(p)==[] and pixel(w,250,150)==0x224466
        key(w,ord('r'),4)
        until(p,lambda: len(child_ids(p))==1 and window_title(w)==TITLE,"reload did not recover a lost view")
        recovered=child_ids(p)[0]
        assert recovered!=pid and pixel(w,250,150)==0x224466
        close(p,w);reap_assert(recovered)
        print("ok - malformed/stale response retires child, keeps last accepted frame and explicit reload recovers")
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)

before=windows()
for args,body in [
    (["--embedded-local-ui","relative-renderer"],FIXTURE),
    (["--embedded-local-ui",str(RENDERER),"--script"],FIXTURE),
    (["--embedded-local-ui","/not-a-real-bef-renderer"],FIXTURE),
    (["--embedded-local-ui",str(RENDERER)],b"\xff"),
    (["--embedded-local-ui",str(RENDERER)],b"x"*65537),
]:
    result=subprocess.run([str(BROWSER),*args],input=body,capture_output=True,timeout=10)
    assert result.returncode!=0, args
    assert windows()==before, "invalid invocation opened a window"
print("ok - invalid paths, script flags, renderer startup, HTML bounds and UTF-8 fail closed")
with tempfile.TemporaryDirectory(prefix="bef-host-no-display-") as tmp:
    log=Path(tmp)/"pid"
    wrapper=Path(tmp)/"renderer"
    wrapper.write_text(f"""#!/usr/bin/python3
import os
from pathlib import Path
Path({str(log)!r}).write_text(str(os.getpid()))
os.execv({str(RENDERER)!r},[{str(RENDERER)!r}])
""")
    wrapper.chmod(0o700)
    result=subprocess.run([str(BROWSER),"--embedded-local-ui",str(wrapper)],input=FIXTURE,
                          capture_output=True,timeout=10,env={**os.environ,"DISPLAY":""})
    assert result.returncode!=0 and log.exists(), (result.returncode,result.stderr)
    reap_assert(int(log.read_text()))
    assert windows()==before
print("ok - unavailable X11 display consumes the loaded BEF session")
# The trusted host may reload only its original local HTML, never a link.
with tempfile.TemporaryDirectory(prefix="bef-host-reload-") as tmp:
    log=Path(tmp)/"pids"
    wrapper=Path(tmp)/"renderer"
    wrapper.write_text("#!/usr/bin/python3\n"+f"""
import os,sys,time,struct
from pathlib import Path
log=Path({str(log)!r})
previous=log.read_text().splitlines() if log.exists() else []
with log.open('a') as f:f.write(str(os.getpid())+'\\n')
count=len(previous)
if count in (1,3,5):
    time.sleep(30)
if count==2:
    time.sleep(.35)
    H=struct.Struct('<4sBBBBIIHHI')
    magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(sys.stdin.buffer.read(H.size))
    sys.stdin.buffer.read(n)
    sys.stdout.buffer.write(H.pack(b'BLS1',1,4,0,0,seq,epoch+1,0,0,800*600*4))
    sys.stdout.buffer.flush()
    sys.stdin.buffer.read()
    sys.exit(0)
if count==4:
    time.sleep(.7)
os.execv({str(RENDERER)!r},[{str(RENDERER)!r}])
""")
    wrapper.chmod(0o700)
    p,w=launch(wrapper)
    try:
        until(p,lambda: pixel(w,250,150)==0x123456,"initial reload fixture absent")
        original=child_ids(p)[0]
        key(w,ord('r'),4)
        until(p,lambda: "loading replacement" in window_title(w),"reload did not begin")
        until(p,lambda: len(child_ids(p))==2,"candidate not created")
        stalled=next(i for i in child_ids(p) if i!=original)
        assert pixel(w,250,150)==0x123456
        key(w,ord('r'),4)
        time.sleep(.12)
        assert set(child_ids(p))=={original,stalled},"duplicate reload spawned extra renderer"
        click(w,10,20)
        until(p,lambda: "navigation blocked" in window_title(w) and "loading replacement" in window_title(w),"old link input blocked by candidate or not safely rejected")
        resize(w,320,240)
        until(p,lambda: pixel(w,250,150)==0x257733,"old frame stopped resizing",seconds=2)
        for _ in range(3):click(w,250,150,5)
        until(p,lambda: pixel(w,250,150)==0x456789,"old frame stopped scrolling",seconds=2)
        for _ in range(3):click(w,250,150,4)
        until(p,lambda: pixel(w,250,150)==0x257733,"old frame stopped reverse scrolling",seconds=2)
        start=time.monotonic()
        key(w,0xff1b)
        until(p,lambda: "reload cancelled" in window_title(w),"candidate not cancelled",seconds=2)
        assert time.monotonic()-start<2 and child_ids(p)==[original]
        reap_assert(stalled)
        assert pixel(w,250,150)==0x257733
        print("ok - stalled candidate preserves old pixels, input and resize; duplicate reload refused, Escape cancels")

        key(w,ord('r'),4)
        until(p,lambda: len(child_ids(p))==2,"malformed candidate not started")
        bad=next(i for i in child_ids(p) if i!=original)
        until(p,lambda: "reload failed" in window_title(w),"wrong epoch not rejected")
        assert child_ids(p)==[original]
        reap_assert(bad)
        assert pixel(w,250,150)==0x257733
        for _ in range(3):click(w,250,150,5)
        until(p,lambda: pixel(w,250,150)==0x456789,"old epoch not usable after failure")
        print("ok - invalid candidate reaped without replacing old epoch/pixels")

        key(w,ord('r'),4)
        until(p,lambda: len(child_ids(p))==2,"timeout candidate not started")
        delayed=next(i for i in child_ids(p) if i!=original)
        until(p,lambda: "reload failed" in window_title(w),"stalled candidate did not time out",seconds=12)
        assert child_ids(p)==[original] and pixel(w,250,150)==0x456789
        reap_assert(delayed)
        print("ok - stalled candidate deadline preserves current renderer and scrolled pixels")

        key(w,ord('r'),4)
        until(p,lambda: len(child_ids(p))==2,"successful candidate not started")
        replacement=next(i for i in child_ids(p) if i!=original)
        assert pixel(w,250,150)==0x456789
        until(p,lambda: child_ids(p)==[replacement] and pixel(w,250,150)==0x257733,"new epoch did not commit and resize")
        reap_assert(original)
        click(w,10,20)
        until(p,lambda: "navigation blocked" in window_title(w),"new epoch did not accept validated input")
        key(w,ord('r'),4)
        until(p,lambda: len(child_ids(p))==2,"close-pending candidate not started")
        final_candidate=next(i for i in child_ids(p) if i!=replacement)
        close(p,w)
        reap_assert(replacement);reap_assert(final_candidate)
        print("ok - successful candidate swaps epoch and pixels; WM close reaps both active and pending")
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)

# A synthetic trusted renderer exposes exact command order and deliberately
# delays an accepted reply. The only X11 window read is this process's.
with tempfile.TemporaryDirectory(prefix="bef-host-input-") as tmp:
    root=Path(tmp)
    pids=root/"pids"
    commands=root/"commands"
    wrapper=root/"renderer"
    wrapper.write_text("#!/usr/bin/python3\n"+f"""
import json,os,sys,time,struct
from pathlib import Path
pids=Path({str(pids)!r})
commands=Path({str(commands)!r})
previous=pids.read_text().splitlines() if pids.exists() else []
with pids.open('a') as f:f.write(str(os.getpid())+'\\n')
generation=len(previous)
H=struct.Struct('<4sBBBBIIHHI')
w,h=800,600
def request():
    data=sys.stdin.buffer.read(H.size)
    if not data:sys.exit(0)
    magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(data)
    sys.stdin.buffer.read(n)
    with commands.open('a') as f:f.write(json.dumps([generation,kind,seq,epoch,x,y])+'\\n')
    return kind,seq,epoch,x,y
def frame(seq,epoch,scroll,color,responsive=False):
    prefix=struct.pack('<HH',w,h) if responsive else b''
    sys.stdout.buffer.write(H.pack(b'BLS3' if responsive else b'BLS1',3 if responsive else 1,4,0,0,seq,epoch,scroll,600,len(prefix)+w*h*4))
    sys.stdout.buffer.write(prefix+bytes.fromhex(color+'ff')*(w*h))
    sys.stdout.buffer.flush()
kind,seq,epoch,x,y=request()
assert kind==1
frame(seq,epoch,0,'112233' if generation==0 else '778899')
kind,seq,epoch,x,y=request()
if generation==0:
    assert (kind,seq)==(2,2)
    time.sleep(1.5)
    frame(seq,epoch,0,'224466')
    kind,seq,epoch,x,y=request()
    assert (kind,seq,x,y)==(6,3,320,240),(kind,seq,x,y)
    w,h=x,y
    frame(seq,epoch,0,'335577',True)
    kind,seq,epoch,x,y=request()
    assert (kind,seq,y)==(7,4,240),(kind,seq,y)
    time.sleep(.45)
    frame(seq,epoch,y,'446688',True)
    kind,seq,epoch,x,y=request()
    assert (kind,seq,y)==(7,5,120),(kind,seq,y)
    frame(seq,epoch,y,'557799',True)
    kind,seq,epoch,x,y=request()
    assert (kind,seq)==(2,6)
else:
    assert (kind,seq,x,y)==(6,2,320,240),(kind,seq,x,y)
    w,h=x,y
    frame(seq,epoch,0,'778899',True)
    kind,seq,epoch,x,y=request()
    assert (kind,seq)==(2,3)
time.sleep(30)
""")
    wrapper.chmod(0o700)
    p,w=launch(wrapper)
    try:
        import json
        def calls():
            return [json.loads(line) for line in commands.read_text().splitlines()]
        until(p,lambda:pixel(w,250,150)==0x112233,"input fixture not painted")
        original=child_ids(p)[0]
        click(w,10,20)
        until(p,lambda:"input pending" in window_title(w),"input not cooperatively scheduled")
        until(p,lambda:len(calls())==2,"initial click did not arrive")
        resize(w,420,300);resize(w,320,240)
        click(w,40,40);click(w,41,41)  # Never replay positions on unseen frame.
        for _ in range(3):click(w,250,150,5)
        click(w,250,150,4)
        # ConfigureNotify/Expose may be delivered after the X server has
        # resized the window. Wait for the host's retained-surface repaint,
        # before the intentionally delayed reply is permitted to commit.
        until(p,lambda:pixel(w,250,150)==0x112233,"pending input did not repaint verified pixels after resize",seconds=.6)
        assert "input pending" in window_title(w)
        until(p,lambda:len(calls())==4,"coalesced resize/scroll never reached renderer")
        click(w,250,150,4)  # Reverse relative to the in-flight 240, not stale 0.
        until(p,lambda:pixel(w,250,150)==0x557799 and window_title(w)==TITLE,"reverse scroll did not commit")
        assert calls()==[[0,1,1,1,0,0],[0,2,2,1,10,20],[0,6,3,1,320,240],[0,7,4,1,0,240],[0,7,5,1,0,120]],calls()
        print("ok - one in-flight click, busy clicks not replayed, latest resize then coalesced/reversed scroll")

        # Wait for the presentation fence, then deliberately stall the next
        # click. Queue a wheel intent while busy; Escape must discard it.
        time.sleep(.05)
        click(w,10,10)
        until(p,lambda:len(calls())==6,"stalled second click not sent")
        click(w,250,150,5)
        start=time.monotonic();key(w,0xff1b)
        until(p,lambda:"input cancelled" in window_title(w),"Escape did not cancel input",seconds=2)
        assert time.monotonic()-start<2 and pixel(w,250,150)==0x557799
        reap_assert(original)
        click(w,10,10)
        time.sleep(.1)
        assert len(calls())==6 and child_ids(p)==[]
        key(w,ord('r'),4)
        until(p,lambda:len(child_ids(p))==1 and pixel(w,250,150)==0x778899,"explicit reload did not recover")
        recovered=child_ids(p)[0]
        until(p,lambda:len(calls())==8 and window_title(w)==TITLE,"recovery resize not committed")
        assert calls()[6:]==[[1,1,1,2,0,0],[1,6,2,2,320,240]],calls()
        time.sleep(.05);click(w,12,12)
        until(p,lambda:len(calls())==9,"final pending click not sent")
        close(p,w);reap_assert(recovered)
        print("ok - input cancellation retires renderer without replay; explicit reload recovers; pending close reaps")
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)

# Gate both renderer transports explicitly, so both completion orders and
# independent cancellation are deterministic without wall-clock races.
with tempfile.TemporaryDirectory(prefix="bef-host-interleave-") as tmp:
    root=Path(tmp)
    pids=root/"pids"
    commands=root/"commands"
    wrapper=root/"renderer"
    wrapper.write_text("#!/usr/bin/python3\n"+f"""
import json,os,sys,time,struct
from pathlib import Path
root=Path({str(root)!r})
pids=root/'pids'
commands=root/'commands'
previous=pids.read_text().splitlines() if pids.exists() else []
with pids.open('a') as f:f.write(str(os.getpid())+'\\n')
generation=len(previous)
H=struct.Struct('<4sBBBBIIHHI')
def gate(name):
    end=time.monotonic()+25
    while not (root/name).exists():
        if time.monotonic()>end:sys.exit(1)
        time.sleep(.01)
def request():
    data=sys.stdin.buffer.read(H.size)
    if not data:sys.exit(0)
    magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(data)
    sys.stdin.buffer.read(n)
    with commands.open('a') as f:f.write(json.dumps([generation,kind,seq,epoch,x,y])+'\\n')
    return kind,seq,epoch,x,y
def frame(seq,epoch,color):
    sys.stdout.buffer.write(H.pack(b'BLS1',1,4,0,0,seq,epoch,0,600,800*600*4))
    sys.stdout.buffer.write(bytes.fromhex(color+'ff')*(800*600))
    sys.stdout.buffer.flush()
kind,seq,epoch,x,y=request()
assert kind==1 and epoch==generation+1
colors=['112233','334455','556677','deadbe','deadbe','8899aa','aabbcc','abcdef']
if generation:gate('candidate-'+str(generation))
frame(seq,epoch+(generation==3),colors[generation])
if generation==0:
    kind,seq,epoch,x,y=request()
    assert (kind,seq)==(2,2)
    gate('old-1')
    frame(seq,epoch,'223344')
elif generation==1:
    kind,seq,epoch,x,y=request()
    assert (kind,seq)==(2,2)
    gate('never-old-2')
elif generation==2:
    kind,seq,epoch,x,y=request()
    assert (kind,seq)==(2,2)
    frame(seq,epoch,'667788')
    kind,seq,epoch,x,y=request()
    assert (kind,seq)==(2,3)
    gate('old-3')
    frame(seq,epoch,'778899')
    kind,seq,epoch,x,y=request()
    assert (kind,seq)==(2,4)
    gate('never-old-4')
elif generation==5:
    kind,seq,epoch,x,y=request()
    assert (kind,seq)==(2,2)
    gate('bad-old-5')
    frame(seq,epoch+1,'ff0000')
elif generation==6:
    kind,seq,epoch,x,y=request()
    assert (kind,seq)==(2,2)
    gate('never-old-6')
sys.stdin.buffer.read()
""")
    wrapper.chmod(0o700)
    p,w=launch(wrapper)
    try:
        import json
        def calls():
            return [json.loads(line) for line in commands.read_text().splitlines()]
        def release(name):
            (root/name).touch()
        def new_candidate(expected_gen):
            key(w,ord('r'),4)
            until(p,lambda:any(row[0]==expected_gen and row[1]==1 for row in calls()),"candidate load was not issued")
            return int(pids.read_text().splitlines()[-1])
        def accepted_click(expected_gen,expected_seq):
            time.sleep(.05)  # complete the local presentation fence
            click(w,10,20)
            until(p,lambda:any(row[:3]==[expected_gen,2,expected_seq] for row in calls()),"expected click was not issued")
        until(p,lambda:pixel(w,250,150)==0x112233,"initial interleaving fixture missing")
        original=child_ids(p)[0]
        accepted_click(0,2)
        first=new_candidate(1)
        assert set(child_ids(p))=={original,first} and pixel(w,250,150)==0x112233
        release('old-1')
        until(p,lambda:pixel(w,250,150)==0x223344 and "loading replacement" in window_title(w),"old input did not commit during stalled candidate")
        release('candidate-1')
        until(p,lambda:pixel(w,250,150)==0x334455 and child_ids(p)==[first] and window_title(w)==TITLE,"candidate did not commit after old response")
        reap_assert(original)
        print("ok - input-first and old response-first interleaving preserves visible frame order")

        second=new_candidate(2)
        accepted_click(1,2)
        click(w,250,150,5)  # queued against old generation; must not reach new one
        assert set(child_ids(p))=={first,second} and pixel(w,250,150)==0x334455
        release('candidate-2')
        until(p,lambda:pixel(w,250,150)==0x556677 and child_ids(p)==[second] and window_title(w)==TITLE,"candidate-first did not supersede old input")
        reap_assert(first)
        time.sleep(.08)
        assert [row for row in calls() if row[0]==2]==[[2,1,1,3,0,0]]
        accepted_click(2,2)
        until(p,lambda:pixel(w,250,150)==0x667788 and window_title(w)==TITLE,"new epoch input not accepted after stale completion")
        print("ok - candidate-first reaps old input, discards queued scroll and consumes stale completion once")

        third=new_candidate(3)
        accepted_click(2,3)
        release('candidate-3')
        until(p,lambda:child_ids(p)==[second] and "reload failed" in window_title(w) and "input pending" in window_title(w),"bad candidate affected old pending input")
        reap_assert(third);assert pixel(w,250,150)==0x667788
        cancelled=new_candidate(4)
        key(w,0xff1b)
        until(p,lambda:child_ids(p)==[second] and "reload cancelled" in window_title(w),"Escape did not cancel only candidate")
        reap_assert(cancelled);assert pixel(w,250,150)==0x667788
        release('old-3')
        until(p,lambda:pixel(w,250,150)==0x778899 and window_title(w)==TITLE,"old input failed after candidate failure/cancellation")
        print("ok - candidate failure and cancellation leave old input owned and able to commit")

        fifth=new_candidate(5)
        accepted_click(2,4)
        key(w,0xff1b,1)  # Shift+Escape cancels only old input, retaining candidate.
        until(p,lambda:child_ids(p)==[fifth] and "input cancelled" in window_title(w),"Shift+Escape cancelled wrong transport")
        reap_assert(second);assert pixel(w,250,150)==0x778899
        release('candidate-5')
        until(p,lambda:pixel(w,250,150)==0x8899aa and window_title(w)==TITLE,"candidate not retained after old-input cancellation")

        sixth=new_candidate(6)
        accepted_click(5,2)
        release('bad-old-5')
        until(p,lambda:child_ids(p)==[sixth] and "renderer lost" in window_title(w) and "loading replacement" in window_title(w),"old response failure affected pending candidate")
        reap_assert(fifth);assert pixel(w,250,150)==0x8899aa
        release('candidate-6')
        until(p,lambda:pixel(w,250,150)==0xaabbcc and window_title(w)==TITLE,"candidate did not recover from old renderer loss")
        seventh=new_candidate(7)
        accepted_click(6,2)
        assert set(child_ids(p))=={sixth,seventh}
        close(p,w);reap_assert(sixth);reap_assert(seventh)
        print("ok - input-only cancellation and malformed old response preserve candidate; close reaps both pending workers")
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)

# Fleet preview uses the same trusted fixture in two independently owned views.
p,w=launch(RENDERER,mode="--embedded-local-tabs")
try:
    until(p,lambda:len(child_ids(p))==2 and pixel(w,250,200)==0x123456,"two tabs did not load")
    workers=child_ids(p)
    click(w,250,200,5)
    until(p,lambda:pixel(w,250,260)==0x456789,"first tab did not scroll")
    click(w,180,15)
    until(p,lambda:pixel(w,250,260)==0x123456,"second tab inherited first tab pixels or scroll")
    click(w,45,15)
    until(p,lambda:pixel(w,250,260)==0x456789,"first tab scroll not retained")
    key(w,119,4)  # Ctrl+W closes only selected view.
    until(p,lambda:len(child_ids(p))==1 and pixel(w,250,260)==0x123456,"close did not reveal surviving peer")
    closed=set(workers)-set(child_ids(p))
    assert len(closed)==1
    reap_assert(closed.pop())
    resize(w,320,272)
    until(p,lambda:pixel(w,250,150)==0x257733,"surviving tab did not reflow")
    time.sleep(.1)
    click(w,10,52)  # external link, below the native tab strip
    time.sleep(.2)
    assert len(child_ids(p))==1 and pixel(w,250,150)==0x257733
    close(p,w)
    for pid in workers:reap_assert(pid)
    print("ok - BEF fleet tabs retain independent scroll, selection and close/reap")
finally:
    if p.poll() is None:p.terminate()
    p.wait(timeout=5)

# A gated real transport proves hidden input can finish without replacing the
# selected peer, and closing a busy tab reaps only its owned process.
with tempfile.TemporaryDirectory(prefix="bef-fleet-gui-") as tmp:
    root=Path(tmp)
    wrapper=root/"renderer"
    wrapper.write_text("#!/usr/bin/python3\n"+f"""
import os,sys,time,struct
from pathlib import Path
root=Path({str(root)!r})
pid=os.getpid()
H=struct.Struct('<4sBBBBIIHHI')
def frame(seq,epoch,color):
    sys.stdout.buffer.write(H.pack(b'BLS1',1,4,0,0,seq,epoch,0,600,800*600*4))
    sys.stdout.buffer.write(bytes.fromhex(color+'ff')*(800*600))
    sys.stdout.buffer.flush()
while True:
    data=sys.stdin.buffer.read(H.size)
    if not data:sys.exit(0)
    magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(data)
    sys.stdin.buffer.read(n)
    if kind==1:frame(seq,epoch,'112233');continue
    assert kind==2
    (root/('call-'+str(x))).write_text(str(pid))
    if x in (10,30):
        end=time.monotonic()+20
        while not (root/('release-'+str(x))).exists():
            if time.monotonic()>end:sys.exit(1)
            time.sleep(.01)
    frame(seq,epoch,'778899' if x==10 else '445566')
""")
    wrapper.chmod(0o700)
    p,w=launch(wrapper,mode="--embedded-local-tabs")
    try:
        until(p,lambda:len(child_ids(p))==2 and pixel(w,250,200)==0x112233,"fleet initial frames absent")
        click(w,10,200)
        until(p,lambda:(root/'call-10').exists(),"first tab input not accepted")
        first=int((root/'call-10').read_text())
        click(w,180,15)
        until(p,lambda:pixel(w,250,200)==0x112233,"peer initial frame absent")
        time.sleep(.1)
        click(w,20,200)
        until(p,lambda:(root/'call-20').exists() and pixel(w,250,200)==0x445566,"stalled first view blocked peer")
        second=int((root/'call-20').read_text())
        assert first!=second
        (root/'release-10').touch()
        time.sleep(.2)
        assert pixel(w,250,200)==0x445566, "hidden completion overwrote peer"
        click(w,45,15)
        until(p,lambda:pixel(w,250,200)==0x778899,"hidden completion not retained by original tab")
        time.sleep(.1)
        click(w,30,200)
        until(p,lambda:(root/'call-30').exists(),"pending input not accepted")
        key(w,119,4)
        until(p,lambda:child_ids(p)==[second] and pixel(w,250,200)==0x445566,"closing busy tab affected peer")
        reap_assert(first)
        click(w,45,15)
        until(p,lambda:len(child_ids(p))==2 and pixel(w,250,200)==0x112233,"vacated tab did not create fresh renderer")
        fresh=set(child_ids(p))-{second}
        assert len(fresh)==1 and first not in fresh
        close(p,w)
        reap_assert(second)
        reap_assert(fresh.pop())
        print("ok - stalled fleet input does not block peer; hidden completion stays scoped; close/reopen retires only its worker")
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)

# Explicit background sleep keeps cached pixels but releases one real worker.
p,w=launch(RENDERER,mode="--embedded-local-tabs")
try:
    until(p,lambda:len(child_ids(p))==2 and pixel(w,250,200)==0x123456,"two views did not load")
    workers=set(child_ids(p))
    resize(w,380,332)
    until(p,lambda:pixel(w,250,200)==0x257733,"first view did not reflow to saved viewport")
    time.sleep(.1)
    click(w,250,200,5)
    until(p,lambda:pixel(w,250,260)==0x456789,"first view did not scroll")
    click(w,180,15)
    until(p,lambda:pixel(w,250,260)==0x257733,"peer did not show")
    time.sleep(.1)
    click(w,330,15)  # explicit Sleep other button; peer remains selected
    until(p,lambda:len(child_ids(p))==1 and pixel(w,4,4)==0x35304a,"inactive view did not sleep")
    old=(workers-set(child_ids(p))).pop()
    peer=child_ids(p)[0];reap_assert(old)
    assert pixel(w,250,260)==0x257733
    click(w,45,15)
    until(p,lambda:len(child_ids(p))==2 and pixel(w,4,4)==0x31465a,"sleeping view did not resume")
    assert pixel(w,250,260)==0x456789, "resume lost retained scroll"
    fresh=(set(child_ids(p))-{peer}).pop()
    assert fresh!=old
    time.sleep(.1)
    click(w,250,200,4)
    until(p,lambda:pixel(w,250,260)==0x257733,"resumed view did not accept fresh input")
    # Keyboard path sleeps only the inactive tab. Closing the selected view
    # implicitly selects the sleeping peer and restores just that view.
    key(w,115,5)
    until(p,lambda:child_ids(p)==[fresh] and pixel(w,140,4)==0x35304a,"keyboard sleep did not retire peer")
    reap_assert(peer)
    key(w,119,4)
    until(p,lambda:len(child_ids(p))==1 and fresh not in child_ids(p) and pixel(w,140,4)==0x31465a,"closing selected view did not resume sleeping peer")
    reap_assert(fresh)
    restored_peer=child_ids(p)[0]
    assert restored_peer not in (old,peer,fresh) and pixel(w,250,260)==0x257733
    close(p,w);reap_assert(restored_peer)
    print("ok - explicit BEF sleep reaps inactive renderer; restores viewport/scroll; keyboard sleep and selected-close restore peer")
finally:
    if p.poll() is None:p.terminate()
    p.wait(timeout=5)

# Named real worker processes: sleep is never an implicit cancellation.
# The intermediate restore frame must not leak onto the selected or peer tab.
with tempfile.TemporaryDirectory(prefix="bef-sleep-gui-") as tmp:
    root=Path(tmp)
    wrapper=root/"renderer"
    wrapper.write_text("#!/usr/bin/python3\n"+f"""
import json,os,sys,time,struct
from pathlib import Path
root=Path({str(root)!r})
pid=os.getpid()
H=struct.Struct('<4sBBBBIIHHI')
offset=0
def gate(name):
    end=time.monotonic()+25
    while not (root/name).exists():
        if time.monotonic()>end:sys.exit(1)
        time.sleep(.01)
def frame(seq,epoch,color,scroll=0,responsive=False):
    prefix=struct.pack('<HH',800,600) if responsive else b''
    sys.stdout.buffer.write(H.pack(b'BLS3' if responsive else b'BLS1',3 if responsive else 1,4,0,0,seq,epoch,scroll,600,len(prefix)+800*600*4))
    sys.stdout.buffer.write(prefix+bytes.fromhex(color+'ff')*(800*600))
    sys.stdout.buffer.flush()
while True:
    data=sys.stdin.buffer.read(H.size)
    if not data:sys.exit(0)
    magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(data)
    sys.stdin.buffer.read(n)
    if kind==1:
        (root/('load-'+str(pid))).write_text(str(epoch))
        frame(seq,epoch,'112233' if epoch==1 else 'ff0000')
    elif kind==2:
        (root/('click-'+str(x))).write_text(str(pid))
        if x==10:gate('release-old')
        frame(seq,epoch,'223344' if x==10 else '445566' if x==20 else '8899aa',offset)
    elif kind==7:
        assert x==0 and y==120,(kind,x,y)
        offset=y
        if epoch>1:
            (root/('restore-'+str(epoch))).write_text(str(pid))
            gate('release-'+str(epoch))
            # The third attempted generation is malformed. A later retry
            # must preserve the original host snapshot and restore offset.
            frame(seq,epoch+(epoch==3),'778899',offset)
        else:
            (root/'scroll-old').write_text(str(pid))
            frame(seq,epoch,'334455',offset)
    else:raise AssertionError((kind,seq,epoch,x,y))
""")
    wrapper.chmod(0o700)
    p,w=launch(wrapper,mode="--embedded-local-tabs")
    try:
        until(p,lambda:len(child_ids(p))==2 and pixel(w,250,200)==0x112233,"initial sleep-test views absent")
        time.sleep(.1)
        click(w,10,200)
        until(p,lambda:(root/'click-10').exists(),"old input not accepted")
        old=int((root/'click-10').read_text())
        peer=(set(child_ids(p))-{old}).pop()
        click(w,180,15)
        time.sleep(.1)
        click(w,330,15)
        time.sleep(.15)
        assert set(child_ids(p))=={old,peer}, "sleep cancelled pending hidden input"
        assert pixel(w,4,4)!=0x35304a
        (root/'release-old').touch()
        click(w,45,15)
        until(p,lambda:pixel(w,250,200)==0x223344,"busy view failed to finish after sleep refusal")
        time.sleep(.1);click(w,250,200,5)
        until(p,lambda:(root/'scroll-old').exists() and pixel(w,250,200)==0x334455,"old scroll absent")
        click(w,180,15);time.sleep(.1);key(w,115,5)
        until(p,lambda:child_ids(p)==[peer] and pixel(w,4,4)==0x35304a,"idle background view not suspended")
        reap_assert(old)
        click(w,45,15)
        until(p,lambda:(root/'restore-2').exists() and pixel(w,4,4)==0x51462b,"restore did not reach saved scroll command")
        candidate=int((root/'restore-2').read_text())
        assert pixel(w,250,200)==0x334455, "intermediate red restore frame exposed"
        click(w,99,200)
        time.sleep(.1)
        assert not (root/'click-99').exists(), "input escaped to uncommitted resumed view"
        click(w,180,15);time.sleep(.1);click(w,20,200)
        until(p,lambda:(root/'click-20').exists() and pixel(w,250,200)==0x445566,"stalled restore blocked peer")
        assert int((root/'click-20').read_text())==peer
        click(w,45,15);time.sleep(.1);key(w,0xff1b)
        until(p,lambda:child_ids(p)==[peer] and pixel(w,4,4)==0x35304a,"cancel did not preserve suspended snapshot")
        reap_assert(candidate);assert pixel(w,250,200)==0x334455
        key(w,114,4)
        until(p,lambda:(root/'restore-3').exists(),"cancelled restoration did not retry")
        malformed=int((root/'restore-3').read_text())
        (root/'release-3').touch()
        until(p,lambda:child_ids(p)==[peer] and pixel(w,4,4)==0x35304a,"malformed restore did not return to sleep")
        reap_assert(malformed);assert pixel(w,250,200)==0x334455
        click(w,45,15)
        until(p,lambda:(root/'restore-4').exists(),"failed restoration did not retry")
        resumed=int((root/'restore-4').read_text())
        click(w,180,15)
        (root/'release-4').touch()
        until(p,lambda:pixel(w,4,4)==0x202c39,"hidden restoration did not complete")
        assert pixel(w,250,200)==0x445566, "hidden restoration painted over peer"
        click(w,45,15)
        until(p,lambda:pixel(w,250,200)==0x778899,"final restored frame absent")
        time.sleep(.1);click(w,30,200)
        until(p,lambda:pixel(w,250,200)==0x8899aa and (root/'click-30').exists(),"fresh resumed input not accepted")
        assert int((root/'click-30').read_text())==resumed
        click(w,180,15);time.sleep(.1);click(w,330,15)
        until(p,lambda:child_ids(p)==[peer] and pixel(w,4,4)==0x35304a,"repeated suspend not retired")
        reap_assert(resumed)
        click(w,45,15)
        until(p,lambda:(root/'restore-5').exists(),"close-test restore not started")
        pending=int((root/'restore-5').read_text())
        close(p,w);reap_assert(pending);reap_assert(peer)
        print("ok - gated BEF suspension refuses busy hidden view; cached pixels stay inert; resume cancel/failure/retry, peer isolation and pending close")
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)

# A dynamic native fleet opens genuine workers beyond its two startup views.
p,w=launch(RENDERER,mode="--embedded-local-tabs")
try:
    until(p,lambda:len(child_ids(p))==2 and pixel(w,250,200)==0x123456,"startup views absent")
    initial=set(child_ids(p))
    key(w,116,4)  # Ctrl+T
    until(p,lambda:len(child_ids(p))==3 and pixel(w,276,4)==0x31465a and pixel(w,250,200)==0x123456,"Ctrl+T failed to create/select a third view")
    third=(set(child_ids(p))-initial).pop()
    time.sleep(.1);click(w,250,200,5)
    until(p,lambda:pixel(w,250,260)==0x456789,"third view did not scroll")
    key(w,49,4)  # Ctrl+1
    until(p,lambda:pixel(w,4,4)==0x31465a and pixel(w,250,260)==0x123456,"Ctrl+1 did not select first")
    key(w,0xff09,5)  # Ctrl+Shift+Tab wraps to last occupied
    until(p,lambda:pixel(w,276,4)==0x31465a and pixel(w,250,260)==0x456789,"reverse tab cycle lost third view state")
    click(w,566,15)  # visible +, following three tabs and sleep control
    until(p,lambda:len(child_ids(p))==4 and pixel(w,412,4)==0x31465a and pixel(w,250,200)==0x123456,"plus failed to open fourth view")
    fourth=(set(child_ids(p))-initial-{third}).pop()
    key(w,116,4);time.sleep(.15)
    assert len(child_ids(p))==4, "capacity refused too late"
    key(w,50,4)
    until(p,lambda:pixel(w,140,4)==0x31465a and pixel(w,250,260)==0x123456,"numeric selection failed")
    click(w,398,15)  # close inactive third, not its selected peer
    until(p,lambda:len(child_ids(p))==3 and third not in child_ids(p) and pixel(w,140,4)==0x31465a,"close inactive tab affected selection")
    reap_assert(third)
    assert pixel(w,250,260)==0x123456
    key(w,116,4)
    until(p,lambda:len(child_ids(p))==4 and pixel(w,276,4)==0x31465a and pixel(w,250,260)==0x123456,"vacant slot did not open fresh view")
    fresh=(set(child_ids(p))-initial-{fourth}).pop()
    assert fresh!=third
    key(w,115,5)  # sleep exact next inactive (fourth)
    until(p,lambda:len(child_ids(p))==3 and fourth not in child_ids(p) and pixel(w,412,4)==0x35304a,"sleep targeted wrong dynamic tab")
    reap_assert(fourth)
    key(w,0xff09,4)
    until(p,lambda:len(child_ids(p))==4 and pixel(w,412,4)==0x31465a and pixel(w,250,260)==0x123456,"cycling did not resume sleeping fourth")
    resumed=(set(child_ids(p))-initial-{fresh}).pop()
    assert resumed!=fourth
    resize(w,360,300);time.sleep(.15)
    key(w,49,4)
    until(p,lambda:pixel(w,250,150)==0x257733,"narrow-window numeric navigation/reflow failed")
    key(w,119,4)
    until(p,lambda:len(child_ids(p))==3,"close selected did not reap worker")
    close(p,w)
    for worker in initial|{third,fourth,fresh,resumed}:reap_assert(worker)
    print("ok - native dynamic four-tab fleet: keyboard and plus, capacity, scoped close/reopen, targeted sleep/resume and narrow-window navigation")
finally:
    if p.poll() is None:p.terminate()
    p.wait(timeout=5)

# Dynamic slot reuse while an old transport is gated must not leak stale
# input or completion into the fresh third view, or block the fourth peer.
with tempfile.TemporaryDirectory(prefix="bef-dynamic-gui-") as tmp:
    root=Path(tmp)
    wrapper=root/"renderer"
    wrapper.write_text("#!/usr/bin/python3\n"+f"""
import os,sys,time,struct
from pathlib import Path
root=Path({str(root)!r})
pid=os.getpid()
H=struct.Struct('<4sBBBBIIHHI')
def frame(seq,epoch,color):
    sys.stdout.buffer.write(H.pack(b'BLS1',1,4,0,0,seq,epoch,0,600,800*600*4))
    sys.stdout.buffer.write(bytes.fromhex(color+'ff')*(800*600))
    sys.stdout.buffer.flush()
while True:
    data=sys.stdin.buffer.read(H.size)
    if not data:sys.exit(0)
    magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(data)
    sys.stdin.buffer.read(n)
    if kind==1:frame(seq,epoch,'112233');continue
    assert kind==2
    (root/('click-'+str(x))).write_text(str(pid))
    if x==10:
        end=time.monotonic()+25
        while not (root/'release-old').exists():
            if time.monotonic()>end:sys.exit(1)
            time.sleep(.01)
    frame(seq,epoch,'ff0000' if x==10 else '445566' if x==20 else '778899')
""")
    wrapper.chmod(0o700)
    p,w=launch(wrapper,mode="--embedded-local-tabs")
    try:
        until(p,lambda:len(child_ids(p))==2 and pixel(w,250,200)==0x112233,"dynamic gate startup absent")
        initial=set(child_ids(p));key(w,116,4)
        until(p,lambda:len(child_ids(p))==3 and pixel(w,276,4)==0x31465a and pixel(w,250,200)==0x112233,"gated third view absent")
        third=(set(child_ids(p))-initial).pop()
        time.sleep(.1);click(w,10,200)
        until(p,lambda:(root/'click-10').exists(),"third view did not accept gated input")
        assert int((root/'click-10').read_text())==third
        key(w,116,4)
        until(p,lambda:len(child_ids(p))==4 and pixel(w,412,4)==0x31465a and pixel(w,250,200)==0x112233,"fourth view did not open while third stalled")
        fourth=(set(child_ids(p))-initial-{third}).pop()
        time.sleep(.1);click(w,20,200)
        until(p,lambda:(root/'click-20').exists() and pixel(w,250,200)==0x445566,"third stalled view blocked fourth")
        assert int((root/'click-20').read_text())==fourth
        click(w,398,15)
        until(p,lambda:set(child_ids(p))==initial|{fourth} and pixel(w,412,4)==0x31465a,"closing hidden busy third altered fourth")
        reap_assert(third);assert pixel(w,250,200)==0x445566
        key(w,116,4)
        until(p,lambda:len(child_ids(p))==4 and pixel(w,276,4)==0x31465a and pixel(w,250,200)==0x112233,"new third slot did not open")
        fresh=(set(child_ids(p))-initial-{fourth}).pop();assert fresh!=third
        (root/'release-old').touch()
        time.sleep(.15)
        assert pixel(w,250,200)==0x112233,"stale red completion reached reused slot"
        click(w,30,200)
        until(p,lambda:(root/'click-30').exists() and pixel(w,250,200)==0x778899,"fresh slot did not accept its own input")
        assert int((root/'click-30').read_text())==fresh
        key(w,0xff09,4)
        until(p,lambda:pixel(w,412,4)==0x31465a and pixel(w,250,200)==0x445566,"peer surface lost after reuse")
        close(p,w)
        for worker in initial|{third,fourth,fresh}:reap_assert(worker)
        print("ok - gated third-view close/reuse retires old transport; fourth peer responsive and fresh slot never receives stale pixels/input")
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)

# A 4-worker admission ceiling refuses reload at capacity without evicting
# an existing renderer or losing the last frame. Explicit suspension frees
# exactly one worker; retry creates a fresh generation and reaps the old one.
p,w=launch(RENDERER,mode="--embedded-local-tabs")
try:
    until(p,lambda:len(child_ids(p))==2 and pixel(w,250,200)==0x123456,"budget startup missing")
    key(w,116,4)
    until(p,lambda:len(child_ids(p))==3 and pixel(w,276,4)==0x31465a and pixel(w,250,200)==0x123456,"third budget view missing")
    key(w,116,4)
    until(p,lambda:len(child_ids(p))==4 and pixel(w,412,4)==0x31465a and pixel(w,250,200)==0x123456,"fourth budget view missing")
    before=set(child_ids(p))
    time.sleep(.1);click(w,250,200,5)
    until(p,lambda:pixel(w,250,260)==0x456789,"budget fixture scroll failed")
    key(w,114,4)
    until(p,lambda:pixel(w,412,4)==0x634522,"budget denial not shown")
    assert "Worker limit 4/4 reached. Sleep or close a tab; Ctrl+R retries." in window_title(w)
    assert set(child_ids(p))==before, "denied reload replaced/evicted a worker"
    assert pixel(w,250,260)==0x456789, "denied reload lost committed pixels"
    click(w,250,200,4)
    until(p,lambda:pixel(w,250,260)==0x123456,"denied reload disabled existing input")
    key(w,115,5)
    until(p,lambda:len(child_ids(p))==3 and pixel(w,4,4)==0x35304a,"explicit sleep did not free a worker")
    parked=(before-set(child_ids(p))).pop();reap_assert(parked)
    remaining=set(child_ids(p))
    key(w,114,4)
    until(p,lambda:len(child_ids(p))==3 and set(child_ids(p))!=remaining and pixel(w,412,4)==0x31465a,"explicit retry did not replace current worker")
    old=(remaining-set(child_ids(p))).pop();reap_assert(old)
    new=(set(child_ids(p))-remaining).pop()
    assert pixel(w,250,200)==0x123456
    key(w,49,4)
    until(p,lambda:len(child_ids(p))==4 and pixel(w,4,4)==0x31465a,"guarded restore did not use freed capacity")
    restored=(set(child_ids(p))-remaining-{new}).pop()
    close(p,w)
    for worker in before|{new,restored}:reap_assert(worker)
    print("ok - native default worker budget refuses current reload without eviction, preserves input, guarded retry and restore reap exact workers")
finally:
    if p.poll() is None:p.terminate()
    p.wait(timeout=5)

# A smaller explicit cap preserves denied logical tabs and historical
# parked frames. The host cannot acquire a worker until the user frees one.
for invalid in ("0", "9", "not-a-number"):
    result=subprocess.run([str(BROWSER),"--embedded-local-tabs",str(RENDERER),invalid],input=FIXTURE,capture_output=True,timeout=3)
    assert result.returncode==1,(invalid,result.returncode)
p,w=launch(RENDERER,mode="--embedded-local-tabs",extra=("2",))
try:
    until(p,lambda:len(child_ids(p))==2 and pixel(w,250,200)==0x123456,"custom budget startup missing")
    before=set(child_ids(p))
    key(w,116,4)
    until(p,lambda:pixel(w,276,4)==0x634522 and "Worker limit 2/2" in window_title(w),"new logical view did not show typed denial")
    assert set(child_ids(p))==before and pixel(w,250,200)==0x0d1219
    key(w,115,5)
    until(p,lambda:len(child_ids(p))==1 and pixel(w,4,4)==0x35304a,"explicit park did not free budget")
    parked=(before-set(child_ids(p))).pop();reap_assert(parked)
    key(w,114,4)
    until(p,lambda:len(child_ids(p))==2 and pixel(w,276,4)==0x31465a and pixel(w,250,200)==0x123456,"denied initial load not retried")
    first_new=(set(child_ids(p))-before).pop();owned=set(child_ids(p))
    key(w,49,4)
    until(p,lambda:pixel(w,4,4)==0x634522 and "Worker limit 2/2" in window_title(w),"parked restore denial not shown")
    assert set(child_ids(p))==owned and pixel(w,250,200)==0x123456
    click(w,20,200);time.sleep(.15)
    assert set(child_ids(p))==owned, "parked cached frame accepted input"
    key(w,115,5)
    until(p,lambda:len(child_ids(p))==1 and pixel(w,140,4)==0x35304a,"peer not explicitly parked")
    key(w,114,4)
    until(p,lambda:len(child_ids(p))==2 and pixel(w,4,4)==0x31465a and pixel(w,250,200)==0x123456,"explicit guarded resume retry failed")
    final=set(child_ids(p));close(p,w)
    for worker in before|{first_new}|final:reap_assert(worker)
    print("ok - explicit two-worker cap refuses initial and parked load, preserves historical pixels, retries only after manual park")
finally:
    if p.poll() is None:p.terminate()
    p.wait(timeout=5)

# Typed navigation notices are scoped to the actual selected frame. A click
# alone cannot follow even a registered local suggestion. Explicit Ctrl+Enter
# follows only Home/Demo, then reload and park/restore retain chosen source.
p,w=launch(RENDERER,mode="--embedded-local-tabs")
try:
    until(p,lambda:len(child_ids(p))==2 and pixel(w,250,200)==0x123456,"local navigation startup missing")
    initial=set(child_ids(p));time.sleep(.1)
    click(w,10,52)
    until(p,lambda:"Navigation blocked" in window_title(w),"blocked navigation notice missing")
    key(w,0xff0d,4);time.sleep(.15)
    assert set(child_ids(p))==initial and pixel(w,250,200)==0x123456,"blocked notice acquired a renderer"
    click(w,10,92)
    until(p,lambda:"Local Demo suggested" in window_title(w),"Demo typed navigation notice missing")
    assert set(child_ids(p))==initial and pixel(w,250,200)==0x123456,"local intent followed automatically"
    key(w,50,4)
    until(p,lambda:"Local Demo suggested" not in window_title(w) and pixel(w,140,4)==0x31465a,"notice leaked to peer")
    key(w,0xff0d,4);time.sleep(.15)
    assert set(child_ids(p))==initial
    key(w,49,4)
    until(p,lambda:"Local Demo suggested" in window_title(w),"exact selected notice lost")
    time.sleep(.1);key(w,0xff0d,4)
    until(p,lambda:len(child_ids(p))==2 and set(child_ids(p))!=initial and pixel(w,250,200)==0x31566a,"explicit Demo did not navigate registered source")
    retired=(initial-set(child_ids(p))).pop();reap_assert(retired)
    peer=(initial&set(child_ids(p))).pop();demo=(set(child_ids(p))-initial).pop()
    assert "Local Demo suggested" not in window_title(w),"stale suggestion survived replacement"
    key(w,114,4)
    until(p,lambda:len(child_ids(p))==2 and demo not in child_ids(p) and pixel(w,250,200)==0x31566a,"reload lost committed Demo source")
    reap_assert(demo);reloaded=(set(child_ids(p))-{peer}).pop()
    time.sleep(.1);click(w,10,52)
    until(p,lambda:"Local Home suggested" in window_title(w),"Home suggestion missing")
    click(w,250,200,5)
    until(p,lambda:"Local Home suggested" not in window_title(w) and pixel(w,250,260)==0x536e7c,"later scroll did not invalidate Home notice")
    key(w,0xff0d,4);time.sleep(.15)
    assert set(child_ids(p))=={peer,reloaded},"stale Home notice followed"
    key(w,50,4)
    until(p,lambda:pixel(w,250,200)==0x123456,"Demo navigation affected peer source")
    key(w,115,5)
    until(p,lambda:child_ids(p)==[peer] and pixel(w,4,4)==0x35304a,"Demo park did not reap exact worker")
    reap_assert(reloaded)
    key(w,49,4)
    until(p,lambda:len(child_ids(p))==2 and pixel(w,250,260)==0x536e7c and "Local Home suggested" not in window_title(w),"Demo restore lost source or scroll")
    resumed=(set(child_ids(p))-{peer}).pop()
    click(w,250,200,4)
    until(p,lambda:pixel(w,250,200)==0x31566a,"Demo reverse scroll failed")
    time.sleep(.1);click(w,10,52)
    until(p,lambda:"Local Home suggested" in window_title(w),"new Home intent missing")
    time.sleep(.1);key(w,0xff0d,4)
    until(p,lambda:len(child_ids(p))==2 and resumed not in child_ids(p) and pixel(w,250,200)==0x123456,"explicit Home did not restore caller HTML")
    reap_assert(resumed);home=(set(child_ids(p))-{peer}).pop()
    close(p,w)
    for child in initial|{demo,reloaded,resumed,home}:reap_assert(child)
    print("ok - native typed local Home/Demo/Blocked scoped to exact selected frame; explicit follow, source reload/park/restore, stale refusal and peer continuity")
finally:
    if p.poll() is None:p.terminate()
    p.wait(timeout=5)

# A registered local navigation must use the same admission ceiling; a
# refused candidate keeps the exact current notice usable for manual retry.
p,w=launch(RENDERER,mode="--embedded-local-tabs",extra=("2",))
try:
    until(p,lambda:len(child_ids(p))==2 and pixel(w,250,200)==0x123456,"budget intent startup missing")
    before=set(child_ids(p));time.sleep(.1);click(w,10,92)
    until(p,lambda:"Local Demo suggested" in window_title(w),"budget Demo intent absent")
    time.sleep(.1);key(w,0xff0d,4)
    until(p,lambda:"Ctrl+Enter retries local intent" in window_title(w),"local follow budget denial not shown")
    assert set(child_ids(p))==before and pixel(w,250,200)==0x123456
    key(w,115,5)
    until(p,lambda:len(child_ids(p))==1 and "Local Demo suggested" in window_title(w),"manual sleep lost selected local intent")
    peer=(before-set(child_ids(p))).pop();reap_assert(peer)
    time.sleep(.1);key(w,0xff0d,4)
    until(p,lambda:len(child_ids(p))==1 and pixel(w,250,200)==0x31566a,"guarded local budget retry failed")
    demo=child_ids(p)[0];assert demo not in before
    key(w,50,4)
    until(p,lambda:len(child_ids(p))==2 and pixel(w,250,200)==0x123456,"parked peer restore failed after local navigation")
    resumed=(set(child_ids(p))-{demo}).pop();close(p,w)
    for child in before|{demo,resumed}:reap_assert(child)
    print("ok - native explicit local navigation obeys worker budget, retains exact notice and peer source after manual retry")
finally:
    if p.poll() is None:p.terminate()
    p.wait(timeout=5)

# Cancel/failure of an explicit local navigation must not change committed
# source. Subsequent ordinary reload must use the original Home document.
with tempfile.TemporaryDirectory(prefix="bef-local-follow-candidate-") as tmp:
    root=Path(tmp);counter=root/'count';counter.write_text('0')
    wrapper=root/'renderer'
    wrapper.write_text("#!/usr/bin/python3\n"+f"""
import fcntl, os, time, sys
from pathlib import Path
counter=Path({str(counter)!r})
with counter.open('r+') as f:
    fcntl.flock(f,fcntl.LOCK_EX)
    n=int(f.read())+1; f.seek(0); f.truncate(); f.write(str(n));f.flush()
if n==3: time.sleep(20)
if n==5: sys.exit(1)
os.execv({str(RENDERER)!r},[{str(RENDERER)!r}])
""")
    wrapper.chmod(0o700)
    p,w=launch(wrapper,mode="--embedded-local-tabs")
    try:
        until(p,lambda:len(child_ids(p))==2 and pixel(w,250,200)==0x123456,"cancel follow startup missing")
        initial=set(child_ids(p));time.sleep(.1);click(w,10,92)
        until(p,lambda:"Local Demo suggested" in window_title(w),"cancel Demo intent missing")
        time.sleep(.1);key(w,0xff0d,4)
        until(p,lambda:len(child_ids(p))==3,"explicit candidate did not start")
        cancelled=(set(child_ids(p))-initial).pop()
        key(w,0xff0d,4);time.sleep(.15);assert len(child_ids(p))==3
        key(w,0xff1b)
        until(p,lambda:set(child_ids(p))==initial and pixel(w,250,200)==0x123456,"cancel changed Home frame")
        reap_assert(cancelled)
        key(w,114,4)
        until(p,lambda:len(child_ids(p))==2 and set(child_ids(p))!=initial and pixel(w,250,200)==0x123456,"reload after cancelled Demo did not use Home")
        second=set(child_ids(p));time.sleep(.1);click(w,10,92)
        until(p,lambda:"Local Demo suggested" in window_title(w),"failure Demo intent missing")
        time.sleep(.1);key(w,0xff0d,4)
        until(p,lambda:counter.read_text()=='5' and pixel(w,250,200)==0x123456 and "Local Demo suggested" not in window_title(w),"failed Demo candidate did not retain Home")
        until(p,lambda:set(child_ids(p))==second,"failed Demo owned extra child")
        key(w,114,4)
        until(p,lambda:len(child_ids(p))==2 and set(child_ids(p))!=second and pixel(w,250,200)==0x123456,"reload after failed Demo did not use Home")
        final=set(child_ids(p));close(p,w)
        for child in initial|second|final|{cancelled}:reap_assert(child)
        print("ok - native cancelled/failed explicit local replacement preserves committed source, duplicate follow refused")
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)

if os.environ.get("BEF_LOCAL_NOTICE_SCREENSHOT"):
    fixture=(Path(__file__).resolve().parents[1]/"examples/embedded-local.html").read_bytes()
    # Registered demo suggestion uses actual rendered link with declared local
    # destination, appended above the packaged example for visible evidence.
    fixture=b'<a style="display:block;width:200px;height:32px;background:#224466;color:white" href="about:demo">Suggest registered Demo</a>'+fixture
    p,w=launch(RENDERER,fixture,mode="--embedded-local-tabs")
    try:
        until(p,lambda:len(child_ids(p))==2 and pixel(w,4,4)==0x31465a,"notice screenshot startup missing")
        time.sleep(.1);click(w,12,48)
        until(p,lambda:"Local Demo suggested" in window_title(w),"notice screenshot did not receive typed suggestion")
        img=x.XGetImage(d,w,0,0,800,632,0xffffffff,2)
        assert img
        raw=bytearray()
        for yy in range(632):
            raw.append(0)
            for xx in range(800):
                rgb=x.XGetPixel(img,xx,yy)
                raw.extend(((rgb>>16)&255,(rgb>>8)&255,rgb&255))
        x.XDestroyImage(img)
        def chunk(kind,data):
            return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
        Path(os.environ["BEF_LOCAL_NOTICE_SCREENSHOT"]).write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",800,632,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b""))
        close(p,w)
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)

if os.environ.get("BEF_BUDGET_SCREENSHOT"):
    fixture=(Path(__file__).resolve().parents[1]/"examples/embedded-local.html").read_bytes()
    p,w=launch(RENDERER,fixture,mode="--embedded-local-tabs")
    try:
        until(p,lambda:len(child_ids(p))==2 and pixel(w,2,34)==0x101827,"budget screenshot startup missing")
        key(w,116,4)
        until(p,lambda:len(child_ids(p))==3 and pixel(w,276,4)==0x31465a and pixel(w,2,34)==0x101827,"third screenshot view missing")
        key(w,116,4)
        until(p,lambda:len(child_ids(p))==4 and pixel(w,412,4)==0x31465a and pixel(w,2,34)==0x101827,"fourth screenshot view missing")
        key(w,114,4)
        until(p,lambda:pixel(w,412,4)==0x634522 and "Worker limit 4/4" in window_title(w),"budget screenshot denial missing")
        img=x.XGetImage(d,w,0,0,800,632,0xffffffff,2)
        assert img
        raw=bytearray()
        for yy in range(632):
            raw.append(0)
            for xx in range(800):
                rgb=x.XGetPixel(img,xx,yy)
                raw.extend(((rgb>>16)&255,(rgb>>8)&255,rgb&255))
        x.XDestroyImage(img)
        def chunk(kind,data):
            return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
        Path(os.environ["BEF_BUDGET_SCREENSHOT"]).write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",800,632,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b""))
        close(p,w)
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)

if os.environ.get("BEF_SCREENSHOT"):
    # Reproducible capture of the actual native preview, not a mock or
    # another engine; no display other than this test window is read.
    fixture=(Path(__file__).resolve().parents[1]/"examples/embedded-local.html").read_bytes()
    p,w=launch(RENDERER,fixture)
    try:
        until(p,lambda: pixel(w,2,2)==0x101827,"packaged example not painted")
        img=x.XGetImage(d,w,0,0,800,600,0xffffffff,2)
        assert img
        raw=bytearray()
        for yy in range(600):
            raw.append(0)
            for xx in range(800):
                rgb=x.XGetPixel(img,xx,yy)
                raw.extend(((rgb>>16)&255,(rgb>>8)&255,rgb&255))
        x.XDestroyImage(img)
        def chunk(kind,data):
            return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
        Path(os.environ["BEF_SCREENSHOT"]).write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",800,600,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b""))
        close(p,w)
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)
if os.environ.get("BEF_TABS_SCREENSHOT"):
    fixture=(Path(__file__).resolve().parents[1]/"examples/embedded-local.html").read_bytes()
    p,w=launch(RENDERER,fixture,mode="--embedded-local-tabs")
    try:
        until(p,lambda:pixel(w,2,34)==0x101827 and len(child_ids(p))==2,"native fleet example not painted")
        time.sleep(.1)
        img=x.XGetImage(d,w,0,0,800,632,0xffffffff,2)
        assert img
        raw=bytearray()
        for yy in range(632):
            raw.append(0)
            for xx in range(800):
                rgb=x.XGetPixel(img,xx,yy)
                raw.extend(((rgb>>16)&255,(rgb>>8)&255,rgb&255))
        x.XDestroyImage(img)
        def chunk(kind,data):
            return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
        Path(os.environ["BEF_TABS_SCREENSHOT"]).write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",800,632,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b""))
        close(p,w)
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)
if os.environ.get("BEF_SLEEP_SCREENSHOT"):
    fixture=(Path(__file__).resolve().parents[1]/"examples/embedded-local.html").read_bytes()
    p,w=launch(RENDERER,fixture,mode="--embedded-local-tabs")
    try:
        until(p,lambda:pixel(w,2,34)==0x101827 and len(child_ids(p))==2,"native fleet example not painted")
        click(w,180,15)
        until(p,lambda:pixel(w,2,34)==0x101827,"peer example not painted")
        time.sleep(.1);click(w,330,15)
        until(p,lambda:len(child_ids(p))==1 and pixel(w,4,4)==0x35304a,"screenshot view not sleeping")
        img=x.XGetImage(d,w,0,0,800,632,0xffffffff,2)
        assert img
        raw=bytearray()
        for yy in range(632):
            raw.append(0)
            for xx in range(800):
                rgb=x.XGetPixel(img,xx,yy)
                raw.extend(((rgb>>16)&255,(rgb>>8)&255,rgb&255))
        x.XDestroyImage(img)
        def chunk(kind,data):
            return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
        Path(os.environ["BEF_SLEEP_SCREENSHOT"]).write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",800,632,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b""))
        close(p,w)
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)
if os.environ.get("BEF_DYNAMIC_SCREENSHOT"):
    fixture=(Path(__file__).resolve().parents[1]/"examples/embedded-local.html").read_bytes()
    p,w=launch(RENDERER,fixture,mode="--embedded-local-tabs")
    try:
        until(p,lambda:pixel(w,2,34)==0x101827 and len(child_ids(p))==2,"native fleet example not painted")
        key(w,116,4)
        until(p,lambda:len(child_ids(p))==3 and pixel(w,276,4)==0x31465a and pixel(w,2,34)==0x101827,"third screenshot view absent")
        key(w,116,4)
        until(p,lambda:len(child_ids(p))==4 and pixel(w,412,4)==0x31465a and pixel(w,2,34)==0x101827,"fourth screenshot view absent")
        time.sleep(.1);key(w,115,5)
        until(p,lambda:len(child_ids(p))==3 and pixel(w,4,4)==0x35304a,"screenshot background view not sleeping")
        img=x.XGetImage(d,w,0,0,800,632,0xffffffff,2)
        assert img
        raw=bytearray()
        for yy in range(632):
            raw.append(0)
            for xx in range(800):
                rgb=x.XGetPixel(img,xx,yy)
                raw.extend(((rgb>>16)&255,(rgb>>8)&255,rgb&255))
        x.XDestroyImage(img)
        def chunk(kind,data):
            return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
        Path(os.environ["BEF_DYNAMIC_SCREENSHOT"]).write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",800,632,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b""))
        close(p,w)
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)
# Real responsive HTML: fresh view, registered follow and reload use the
# current narrow client geometry, with a separate worker for each view.
p,w=launch(RENDERER,mode="--embedded-local-tabs")
try:
    until(p,lambda:len(child_ids(p))==2 and pixel(w,250,200)==0x123456,"real target startup missing")
    old=set(child_ids(p))
    resize(w,360,292)
    until(p,lambda:pixel(w,250,150)==0x257733,"real narrow target missing")
    time.sleep(.1);key(w,116,4)
    until(p,lambda:len(child_ids(p))==3 and pixel(w,250,150)==0x257733,"fresh tab did not use narrow viewport")
    third=(set(child_ids(p))-old).pop()
    time.sleep(.1);click(w,10,92)
    until(p,lambda:"Local Demo suggested" in window_title(w),"narrow Demo intent missing")
    time.sleep(.1);key(w,0xff0d,4)
    until(p,lambda:len(child_ids(p))==3 and third not in child_ids(p) and pixel(w,250,150)==0x31566a,"narrow registered Demo not committed")
    demo=(set(child_ids(p))-old).pop()
    time.sleep(.1);click(w,10,52)
    until(p,lambda:"Local Home suggested" in window_title(w),"narrow Home intent missing")
    time.sleep(.1);key(w,0xff0d,4)
    until(p,lambda:len(child_ids(p))==3 and demo not in child_ids(p) and pixel(w,250,150)==0x257733,"narrow Home target not committed")
    home=(set(child_ids(p))-old).pop()
    time.sleep(.1);key(w,114,4)
    until(p,lambda:len(child_ids(p))==3 and home not in child_ids(p) and pixel(w,250,150)==0x257733,"narrow reload target not committed")
    final=(set(child_ids(p))-old).pop()
    close(p,w)
    for worker in old|{third,demo,home,final}:reap_assert(worker)
    print("ok - real responsive fleet target for new tab, registered Demo/Home and reload")
finally:
    if p.poll() is None:p.terminate()
    p.wait(timeout=5)

# Gate a responsive replacement's private resize. A default-size candidate
# must never replace the old pixels while this final viewport is pending.
with tempfile.TemporaryDirectory(prefix="bef-target-viewport-host-") as tmp:
    root=Path(tmp)
    wrapper=root/'renderer'
    wrapper.write_text("#!/usr/bin/python3\n"+f"""
import os,sys,time,struct
from pathlib import Path
root=Path({str(root)!r}); pid=os.getpid()
H=struct.Struct('<4sBBBBIIHHI')
w,h=800,600
def frame(seq,epoch,color,resize=False):
    prefix=struct.pack('<HH',w,h) if resize else b''
    sys.stdout.buffer.write(H.pack(b'BLS3' if resize else b'BLS1',3 if resize else 1,4,0,0,seq,epoch,0,600,len(prefix)+w*h*4))
    sys.stdout.buffer.write(prefix+bytes.fromhex(color+'ff')*(w*h))
    sys.stdout.buffer.flush()
while True:
    data=sys.stdin.buffer.read(H.size)
    if not data:sys.exit(0)
    magic,v,kind,flags,reserved,seq,epoch,x,y,n=H.unpack(data)
    sys.stdin.buffer.read(n)
    if kind==1:frame(seq,epoch,'112233' if epoch==1 else 'ff0000')
    elif kind==6:
        w,h=x,y
        fresh=epoch==1 and (root/'initial-pids').exists() and str(pid) not in (root/'initial-pids').read_text().split()
        if epoch>1 or fresh:
            name='new' if fresh else str(epoch)
            (root/('resize-'+name)).write_text(f'{{pid}} {{w}} {{h}}')
            end=time.monotonic()+20
            while not (root/('release-'+name)).exists():
                if time.monotonic()>end:sys.exit(1)
                time.sleep(.01)
        frame(seq,epoch,'257733' if epoch==1 else '778899',True)
    else:raise AssertionError((kind,seq,epoch,x,y))
""")
    wrapper.chmod(0o700)
    p,w=launch(wrapper,mode="--embedded-local-tabs")
    try:
        until(p,lambda:len(child_ids(p))==2 and pixel(w,250,200)==0x112233,"viewport test initial pixels missing")
        old=set(child_ids(p))
        (root/'initial-pids').write_text(' '.join(map(str,old)))
        resize(w,320,272)
        until(p,lambda:pixel(w,250,200)==0x257733,"initial viewport did not resize")
        time.sleep(.1);key(w,114,4)
        until(p,lambda:(root/'resize-2').exists(),"replacement did not ask for final viewport")
        pid,ww,hh=map(int,(root/'resize-2').read_text().split())
        assert (ww,hh)==(320,240)
        assert set(child_ids(p))==old|{pid}, "old worker released before final viewport was validated"
        assert pixel(w,250,200)==0x257733, "unconfigured candidate pixels exposed"
        resize(w,360,292)
        until(p,lambda:(root/'resize-3').exists(),"newest viewport not applied to pending candidate")
        nextpid,ww,hh=map(int,(root/'resize-3').read_text().split())
        assert (ww,hh)==(360,260)
        reap_assert(pid)
        assert set(child_ids(p))==old|{nextpid}
        assert pixel(w,250,200)==0x257733, "old pixels not retained across target change"
        key(w,0xff1b)
        until(p,lambda:set(child_ids(p))==old,"Escape did not cancel only replacement")
        reap_assert(nextpid)
        until(p,lambda:pixel(w,250,200)==0x257733,"cancel changed prior presentation")
        time.sleep(.1);key(w,114,4)
        until(p,lambda:(root/'resize-4').exists(),"replacement not retried at latest viewport")
        finalpid,ww,hh=map(int,(root/'resize-4').read_text().split())
        assert (ww,hh)==(360,260)
        assert pixel(w,250,200)==0x257733
        (root/'release-4').touch()
        until(p,lambda:len(child_ids(p))==2 and finalpid in child_ids(p) and pixel(w,250,200)==0x778899,"final target not accepted")
        peer_set=set(child_ids(p));time.sleep(.1);key(w,116,4)
        until(p,lambda:(root/'resize-new').exists(),"fresh narrow view did not configure target")
        newpid,ww,hh=map(int,(root/'resize-new').read_text().split())
        assert (ww,hh)==(360,260)
        assert set(child_ids(p))==peer_set|{newpid}
        assert pixel(w,250,200)==0x0d1219, "unconfigured new-tab pixels exposed"
        (root/'release-new').touch()
        until(p,lambda:pixel(w,250,200)==0x257733,"fresh final target not accepted")
        assert set(child_ids(p))==peer_set|{newpid}
        close(p,w)
        for child in old|{pid,nextpid,finalpid,newpid}:reap_assert(child)
        print("ok - fleet replacement retains previous native pixels until latest target; resize retargets candidate, Escape cancels; a fresh view hides unconfigured pixels")
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)

if os.environ.get("BEF_TARGET_VIEWPORT_SCREENSHOT"):
    # Distinct wide/narrow background gives visual evidence of the
    # actual selected responsive layout, not a fabricated window.
    fixture=b"""
<style>
html,body{margin:0;background:#112233;color:#f1f5f9;font-family:sans-serif}
main{margin:18px;padding:24px;background:#31465a;border-radius:12px}
h1{font-size:28px;color:#fff}
p{font-size:16px;line-height:1.5}
#marker{height:65px;background:#123456}
@media(max-width:720px){#marker{background:#257733}}
</style>
<main><h1>Responsive local preview</h1><p>The selected tab starts at the native content viewport. Previous validated pixels remain while a replacement is prepared.</p><div id="marker">Narrow viewport media rule</div><p>Trusted local HTML, four-slot fleet, no remote navigation.</p></main>
"""
    p,w=launch(RENDERER,fixture,mode="--embedded-local-tabs")
    try:
        until(p,lambda:len(child_ids(p))==2 and pixel(w,4,4)==0x31465a,"capture startup missing")
        resize(w,680,430);time.sleep(.1);key(w,116,4)
        until(p,lambda:len(child_ids(p))==3 and pixel(w,276,4)==0x31465a,"capture fresh view missing")
        # Green marker at known interior coordinates, after narrow layout.
        until(p,lambda:any(pixel(w,300,y)==0x257733 for y in range(80,390,8)),"capture responsive rule missing")
        time.sleep(.1)
        img=x.XGetImage(d,w,0,0,680,430,0xffffffff,2)
        assert img
        raw=bytearray()
        for yy in range(430):
            raw.append(0)
            for xx in range(680):
                rgb=x.XGetPixel(img,xx,yy)
                raw.extend(((rgb>>16)&255,(rgb>>8)&255,rgb&255))
        x.XDestroyImage(img)
        def chunk(kind,data):
            return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
        Path(os.environ["BEF_TARGET_VIEWPORT_SCREENSHOT"]).write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",680,430,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b""))
        close(p,w)
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)

x.XCloseDisplay(d)
