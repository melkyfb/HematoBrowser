#!/usr/bin/env python3
"""Deterministic X11 presentation oracle on a synthetic public page.

Delay the image upload in a test-only interposer after flushing preceding
requests. The committed window must retain its previous page while the next
image is being uploaded, even if the X server is slow.
"""
import ctypes as C
import os
import re
import signal
import struct
import subprocess
import tempfile
import time
from pathlib import Path

browser = Path(os.environ["BROWSER"]).resolve()
renderer = Path(os.environ["SESSION_RENDERER"]).resolve()
pattern = r'(0x[0-9a-f]+) "HematoBrowser - Bloodium HTTPS laboratory"'

def windows():
    return set(re.findall(pattern, subprocess.check_output(["xwininfo", "-root", "-tree"], text=True)))

with tempfile.TemporaryDirectory(prefix="bloodium-scroll-gui-") as tmp:
    path = Path(tmp)
    arm, trace, calls = (path / name for name in ("arm", "trace", "calls"))
    source, shim, worker = (path / name for name in ("delay.c", "delay.so", "network"))
    source.write_text(r"""
#define _GNU_SOURCE
#include <X11/Xlib.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

int XPutImage(Display *d, Drawable dst, GC gc, XImage *im,
              int sx, int sy, int dx, int dy, unsigned w, unsigned h) {
    typedef int (*Put)(Display *, Drawable, GC, XImage *, int, int, int, int, unsigned, unsigned);
    Put real = (Put)dlsym(RTLD_NEXT, "XPutImage");
    const char *arm = getenv("SCROLL_TEST_ARM");
    if (arm && access(arm, F_OK) == 0) {
        XSync(d, False);
        FILE *f = fopen(getenv("SCROLL_TEST_TRACE"), "a");
        if (!f) abort();
        fprintf(f, "%lu\n", dst);
        fclose(f);
        usleep(250000);
    }
    return real(d, dst, gc, im, sx, sy, dx, dy, w, h);
}
""")
    subprocess.run(["cc", "-shared", "-fPIC", str(source), "-o", str(shim), "-ldl", "-lX11"], check=True)
    colors = ["224466", "336699", "4477aa", "5588bb", "6699cc", "77aadd", "88bbee", "99ccff"]
    html = '<style>html,body{margin:0;background:#ddeeff}div{height:40px;width:100%}</style>'
    html += "".join(f'<div style="background:#{color}"></div>' for color in colors * 4)
    worker.write_text(f"""#!/usr/bin/python3
import json,sys
from pathlib import Path
with Path({str(calls)!r}).open("a") as f: f.write(sys.argv[2]+"\\n")
print(json.dumps({{"url":sys.argv[2],"html":{html!r},"status":200,"redirects":0}},separators=(",",":")),end="")
""")
    worker.chmod(0o700)
    old = windows()
    env = dict(os.environ, LD_PRELOAD=str(shim), SCROLL_TEST_ARM=str(arm), SCROLL_TEST_TRACE=str(trace))
    p = subprocess.Popen([str(browser), "--experimental-web-ui", str(renderer), str(worker)],
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
    try:
        for _ in range(100):
            fresh = windows() - old
            if len(fresh) == 1: break
            if p.poll() is not None: raise AssertionError(p.stderr.read())
            time.sleep(.05)
        assert len(fresh) == 1
        win = int(fresh.pop(), 16)
        # XCreateSimpleWindow makes the window discoverable before XMapWindow.
        # XGetImage requires a viewable window, so wait for the actual map.
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            info=subprocess.check_output(["xwininfo","-id",hex(win)],text=True)
            if "Map State: IsViewable" in info:
                break
            if p.poll() is not None: raise AssertionError(p.stderr.read())
            time.sleep(.02)
        else:
            raise AssertionError("browser window did not become viewable")
        x = C.CDLL("libX11.so.6")
        x.XOpenDisplay.restype = C.c_void_p
        d = x.XOpenDisplay(None)
        assert d
        x.XGetImage.argtypes = [C.c_void_p,C.c_ulong,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_ulong,C.c_int]
        x.XGetImage.restype = C.c_void_p
        x.XGetPixel.argtypes = [C.c_void_p,C.c_int,C.c_int]
        x.XGetPixel.restype = C.c_ulong
        x.XDestroyImage.argtypes = [C.c_void_p]
        x.XSendEvent.argtypes = [C.c_void_p,C.c_ulong,C.c_int,C.c_long,C.c_void_p]
        x.XFlush.argtypes = [C.c_void_p]
        x.XSync.argtypes = [C.c_void_p,C.c_int]
        x.XKeysymToKeycode.argtypes = [C.c_void_p,C.c_ulong]
        x.XKeysymToKeycode.restype = C.c_uint
        x.XCloseDisplay.argtypes = [C.c_void_p]
        def pixel():
            img = x.XGetImage(d, win, 700, 128, 1, 1, 0xffffffff, 2)
            assert img
            color = x.XGetPixel(img,0,0)
            x.XDestroyImage(img)
            return color
        def wait_color(expected):
            deadline = time.monotonic()+15
            while time.monotonic()<deadline:
                if pixel() == expected: return
                time.sleep(.02)
            raise AssertionError(f"expected {expected:06x}, got {pixel():06x}")
        def event(kind, mask, px=0, py=0, key=0, shift=0, flush=True):
            e=bytearray(192)
            struct.pack_into("<i",e,0,kind);struct.pack_into("<Q",e,24,d);struct.pack_into("<Q",e,32,win)
            struct.pack_into("<ii",e,64,px,py);struct.pack_into("<IIi",e,80,shift,key,1)
            buf=(C.c_ubyte*192).from_buffer(e)
            assert x.XSendEvent(d,win,0,mask,C.byref(buf))
            if flush: x.XFlush(d)
        def key(k, shift=0): event(2,1,key=x.XKeysymToKeycode(d,k),shift=shift)
        key(ord("l"),4)
        for c in "https://example.com/scroll":
            if c==":": key(ord(";"),1)
            else: key(ord(c))
        key(0xff0d)
        initial=int(colors[0],16)
        final=int(colors[3],16)
        wait_color(initial)
        arm.touch()
        event(4,4,700,128,5)
        deadline=time.monotonic()+15
        while not trace.exists() and time.monotonic()<deadline: time.sleep(.005)
        assert trace.exists(), "scroll did not start image upload"
        observed=pixel()
        assert observed==initial, f"old frame was erased before upload: expected {initial:06x}, got {observed:06x}"
        assert int(trace.read_text().splitlines()[0])!=win, "upload targeted the visible window, not a backing drawable"
        seen=set()
        while time.monotonic()<deadline:
            value=pixel()
            assert value in {int(color,16) for color in colors}, f"unexpected intermediate pixel {value:06x}"
            seen.add(value)
            if value==final: break
            time.sleep(.01)
        assert final in seen, "final scroll position never appeared"
        assert any(int(c,16) in seen for c in colors[1:3]), "wheel scroll skipped all intermediate positions"
        arm.unlink()
        event(4,4,700,128,4)
        wait_color(initial)
        # Two wheel notches already queued must reach 240px in at most
        # one three-step animation. A single XFlush on the test connection
        # does NOT guarantee this: the server may deliver the first event
        # and schedule the browser before handling the second request.
        # Stop only this test-owned browser, confirm the stop, and round-trip
        # XSync on the sender before resuming so both events are queued.
        trace.unlink()
        arm.touch()
        p.send_signal(signal.SIGSTOP)
        try:
            deadline=time.monotonic()+5
            while time.monotonic()<deadline:
                pid,status=os.waitpid(p.pid,os.WUNTRACED|os.WNOHANG)
                if pid==p.pid:
                    assert os.WIFSTOPPED(status), "browser exited before queued-event test"
                    break
                time.sleep(.005)
            else:
                raise AssertionError("browser did not stop before queued-event test")
            event(4,4,700,128,5,flush=False)
            event(4,4,700,128,5,flush=False)
            x.XSync(d,False)
            assert not trace.exists(), "browser painted while both wheel events were queued"
        finally:
            # Resume even if sending or synchronization fails; the outer
            # cleanup can then terminate/reap the browser normally.
            p.send_signal(signal.SIGCONT)
        wait_color(int(colors[6],16))
        arm.unlink()
        assert len(trace.read_text().splitlines()) <= 3, "queued scroll input was not coalesced"
        assert calls.read_text().splitlines()==["https://example.com/scroll"], "scroll fetched the page again"
        x.XCloseDisplay(d)
        print("ok - retained old visible frame during delayed upload, intermediate scroll frames, reverse scroll, coalesced wheel burst without fetching")
    finally:
        if p.poll() is None: p.terminate()
        p.wait(timeout=5)
