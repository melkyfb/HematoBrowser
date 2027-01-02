#!/usr/bin/env python3
"""Browser-owned update notice through the actual X11 event loop; no network input."""
import ctypes as C
import os
from pathlib import Path
from x11_test_utils import wait_viewable
import re
import struct
import subprocess
import tempfile
import time
import zlib

browser = Path(os.environ['BROWSER']).resolve()
renderer = Path(os.environ['SESSION_RENDERER']).resolve()
pattern = r'(0x[0-9a-f]+) "HematoBrowser - Bloodium HTTPS laboratory"'

def windows():
    return set(re.findall(pattern, subprocess.check_output(['xwininfo', '-root', '-tree'], text=True)))

old = windows()
with tempfile.TemporaryDirectory(prefix='hemato-bookmarks-') as tmp:
    log = Path(tmp) / 'calls'
    worker = Path(tmp) / 'network'
    worker.write_text(f"""#!/usr/bin/python3
import json, sys, time
from pathlib import Path
url=sys.argv[2]
with Path({str(log)!r}).open('a') as f:f.write(url+'\\n')
count=len(Path({str(log)!r}).read_text().splitlines())
if url.endswith('/slow'):time.sleep(.6)
color=f'#{{0x234500+count:06x}}'
sys.stdout.write(json.dumps({{'url':url,'html':'<style>html,body{{background:'+color+';margin:0}}</style><p>Address editing fixture</p>','status':200,'redirects':0}},separators=(',',':')))
""")
    worker.chmod(0o700)
    controls=Path(tmp)/'controls'
    launcher=Path(tmp)/'run-browser.sh'
    launcher.write_text(f"#!/bin/bash\nprintf '%s\\n' \"$1\" >> {str(controls)!r}\n")
    launcher.chmod(0o700)
    p = subprocess.Popen([str(browser), '--experimental-web-ui', str(renderer), str(worker)],
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env={**os.environ,"HEMATO_INSTALLED_VERSION":"","HEMATO_PORTABLE_LAUNCHER":str(launcher)})
    try:
        def until(predicate, message, seconds=5):
            deadline = time.monotonic() + seconds
            while time.monotonic() < deadline:
                if p.poll() is not None:
                    raise AssertionError(p.stderr.read())
                if predicate():
                    return
                time.sleep(.025)
            raise AssertionError(message)

        until(lambda: len(windows()-old)==1, 'window did not open')
        w = int((windows()-old).pop(),16)
        wait_viewable(p,w)
        x = C.CDLL('libX11.so.6')
        x.XOpenDisplay.restype=C.c_void_p
        d=x.XOpenDisplay(None)
        assert d
        x.XSendEvent.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_long,C.c_void_p]
        x.XFlush.argtypes=[C.c_void_p]
        x.XKeysymToKeycode.argtypes=[C.c_void_p,C.c_ulong]
        x.XKeysymToKeycode.restype=C.c_uint
        x.XGetImage.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_ulong,C.c_int]
        x.XGetImage.restype=C.c_void_p
        x.XGetPixel.argtypes=[C.c_void_p,C.c_int,C.c_int]
        x.XGetPixel.restype=C.c_ulong
        x.XDestroyImage.argtypes=[C.c_void_p]
        x.XResizeWindow.argtypes=[C.c_void_p,C.c_ulong,C.c_uint,C.c_uint]
        x.XCloseDisplay.argtypes=[C.c_void_p]
        def event(kind, mask, px=0, py=0, code=0, state=0):
            e=bytearray(192)
            struct.pack_into('<i', e, 0, kind)
            struct.pack_into('<Q', e, 24, d)
            struct.pack_into('<Q', e, 32, w)
            struct.pack_into('<ii', e, 64, px, py)
            struct.pack_into('<IIi', e, 80, state, code, 1)
            buf=(C.c_ubyte*192).from_buffer(e)
            assert x.XSendEvent(d,w,0,mask,C.byref(buf))
            x.XFlush(d)
        def key(k, state=0):
            event(2,1,code=x.XKeysymToKeycode(d,k),state=state)
        def click(px):
            event(4,4,px,20,1)
        def type_text(value):
            for c in value:
                key(ord(';'),1) if c==':' else key(ord(c))
        def calls():
            return log.read_text().splitlines() if log.exists() else []
        def pixel(px,py):
            img=x.XGetImage(d,w,px,py,1,1,0xffffffff,2)
            assert img
            color=x.XGetPixel(img,0,0)
            x.XDestroyImage(img)
            return color
        def check_url(url):
            count=len(expected)+1
            expected.append(url)
            until(lambda: len(calls())>=count, f'no acquisition for {url}')
            assert calls()==expected, calls()
            until(lambda: pixel(700,140)==0x234500+count,'fixture not committed')

        until(lambda: pixel(700,140)==0x1d3557,'home not painted')
        event(4,4,650,95,1)
        until(lambda: pixel(12,112)==0x202b38,'update notice not painted')
        assert calls()==[]
        until(lambda: pixel(22,200)==0x33495d,'portable opt-in button not painted')
        event(4,4,40,205,1)
        until(lambda: controls.exists() and controls.read_text().splitlines()==['--enable-auto-update'],'enable did not reach trusted launcher')
        event(4,4,180,205,1)
        until(lambda: controls.read_text().splitlines()==['--enable-auto-update','--disable-auto-update'],'disable did not reach trusted launcher')
        event(4,4,20,125,1)
        until(lambda: pixel(12,112)==0x1d3557,'notice did not dismiss')
        key(ord('u'),5)
        until(lambda: pixel(12,112)==0x202b38,'update shortcut failed')
        key(0xff1b)
        until(lambda: pixel(12,112)==0x1d3557,'Escape did not dismiss notice')
        assert calls()==[]
        print('ok - native Update button, shortcut, and explicit portable opt-in controls use the trusted local launcher')
        x.XCloseDisplay(d)
    finally:
        p.terminate()
        p.wait(timeout=5)
