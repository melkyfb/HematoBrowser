#!/usr/bin/env python3
"""Address editing through the actual X11 event loop and acquisition worker."""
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
with tempfile.TemporaryDirectory(prefix='hemato-address-') as tmp:
    log = Path(tmp) / 'calls'
    worker = Path(tmp) / 'network'
    worker.write_text(f"""#!/usr/bin/python3
import json, sys
from pathlib import Path
url=sys.argv[2]
with Path({str(log)!r}).open('a') as f:f.write(url+'\\n')
count=len(Path({str(log)!r}).read_text().splitlines())
color=f'#{{0x234500+count:06x}}'
sys.stdout.write(json.dumps({{'url':url,'html':'<style>html,body{{background:'+color+';margin:0}}</style><p>Address editing fixture</p>','status':200,'redirects':0}},separators=(',',':')))
""")
    worker.chmod(0o700)
    p = subprocess.Popen([str(browser), '--experimental-web-ui', str(renderer), str(worker)],
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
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

        expected=[]
        until(lambda: pixel(700,140)==0x1d3557,'home not painted')
        key(ord('l'),4)
        type_text('https://example.com/strt')
        key(0xff51);key(0xff51)  # Left, Left
        type_text('a');key(0xff0d)
        check_url('https://example.com/start')
        print('ok - arrow navigation inserts into the middle of the address')

        key(ord('l'),4)
        key(0xff57)  # End collapses the full-address selection
        for _ in range(5):key(0xff08)
        type_text('next');key(0xff0d)
        check_url('https://example.com/next')
        print('ok - Ctrl+L selects existing URL and End preserves it for editing')

        key(ord('l'),4);key(ord('a'),4)
        type_text('https://example.com/nexxt')
        key(0xff57);key(0xff51);key(0xffff)  # End, Left, Delete t
        key(0xff08);type_text('t');key(0xff0d)
        check_url('https://example.com/next')
        print('ok - Ctrl+A replacement, Delete and Backspace edit at caret')

        key(ord('l'),4);key(0xff57)
        for _ in range(4):key(0xff51,1)  # Shift+Left
        type_text('other');key(0xff0d)
        check_url('https://example.com/other')
        print('ok - Shift selection is replaced without changing the prefix')

        key(ord('l'),4);type_text('http://example.com/')
        key(0xff1b);key(0xff0d)  # Escape restores committed URL; no navigation
        time.sleep(.25)
        assert calls()==expected
        key(ord('l'),4);key(0xff0d)
        check_url('https://example.com/other')
        print('ok - Escape restores committed address; untouched selection submits it')

        key(ord('l'),4);type_text('http://example.com/');key(0xff0d)
        time.sleep(.25)
        assert calls()==expected
        print('ok - HTTP remains rejected before any acquisition')

        click(330);click(346)  # First click selects all, second positions before 'r'
        key(0xffff);type_text('x');key(0xff0d)
        check_url('https://example.com/othex')
        print('ok - repeated address click positions caret in the visible text')

        key(ord('l'),4);type_text('https://example.com/draft')
        key(ord('l'),4);key(0xff57);type_text('s');key(0xff0d)
        check_url('https://example.com/drafts')
        print('ok - Ctrl+L reselects an in-progress draft rather than losing it')

        key(ord('l'),4)
        until(lambda: pixel(204,14)==0x355a77,'selection highlight missing')
        if os.environ.get('ADDRESS_SCREENSHOT'):
            # Actual X11 chrome pixels, no synthetic rendering or desktop capture.
            img=x.XGetImage(d,w,0,0,800,108,0xffffffff,2)
            assert img
            raw=bytearray()
            for yy in range(108):
                raw.append(0)
                for xx in range(800):
                    rgb=x.XGetPixel(img,xx,yy)
                    raw.extend(((rgb>>16)&255,(rgb>>8)&255,rgb&255))
            x.XDestroyImage(img)
            def chunk(kind,data):
                return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
            Path(os.environ['ADDRESS_SCREENSHOT']).write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',800,108,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
        key(0xff1b)

        key(ord('l'),4);type_text('https://example.com/unsubmitted')
        key(ord('t'),4)
        until(lambda: pixel(700,140)==0x1d3557,'new tab did not show home')
        assert calls()==expected
        key(ord('w'),4)
        check_url('https://example.com/drafts')
        print('ok - switching tabs discards an unsubmitted edit and restores the verified URL')

        key(ord('l'),4);type_text('https://example.com/'+('x'*100))
        key(0xff50)  # Home: caret must stay visible at start
        until(lambda: pixel(202,14)==0x65c4ef,'caret not painted at Home')
        key(0xff57)
        until(lambda: pixel(652,14)==0x65c4ef,'end caret is not inside field')
        x.XResizeWindow(d,w,420,708);x.XFlush(d)
        until(lambda: pixel(268,14)==0x65c4ef,'end caret did not fit narrow resize')
        key(0xff50)
        until(lambda: pixel(202,14)==0x65c4ef,'caret did not survive narrow Home')
        key(0xff1b)
        x.XCloseDisplay(d)
        print('ok - long address caret stays bounded and follows Home after resize')
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)
