#!/usr/bin/env python3
"""Bookmark selection through the actual X11 event loop and acquisition worker."""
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
        key(ord('l'),4);type_text('https://example.com/first');key(0xff0d)
        check_url('https://example.com/first')
        key(ord('d'),4)
        until(lambda: pixel(684,88)==0xb38a40,'saved bookmark indicator missing')
        assert calls()==expected
        key(ord('l'),4);type_text('https://example.com/draft')
        key(ord('d'),4)  # Toggle the verified page, never the draft.
        until(lambda: pixel(684,88)==0x202b38,'bookmark removed indicator missing')
        key(ord('d'),4)
        until(lambda: pixel(684,88)==0xb38a40,'bookmark not restored')
        key(0xff1b)
        key(ord('l'),4);type_text('https://example.com/second');key(0xff0d)
        check_url('https://example.com/second')
        key(ord('d'),4)
        until(lambda: pixel(684,88)==0xb38a40,'second bookmark not saved')
        key(ord('b'),5)
        until(lambda: pixel(12,112)==0x202b38,'bookmark popup not displayed')
        key(0xff54);key(0xff52);key(0xff0d)
        check_url('https://example.com/first')
        key(0xff51,8)
        check_url('https://example.com/second')
        print('ok - keyboard bookmark navigation uses validated acquisition and tab history')

        event(4,4,756,90,1)
        until(lambda: pixel(12,112)==0x202b38,'bookmark list button failed')
        if os.environ.get('BOOKMARK_SCREENSHOT'):
            img=x.XGetImage(d,w,0,0,800,190,0xffffffff,2)
            assert img
            raw=bytearray()
            for yy in range(190):
                raw.append(0)
                for xx in range(800):
                    rgb=x.XGetPixel(img,xx,yy)
                    raw.extend(((rgb>>16)&255,(rgb>>8)&255,rgb&255))
            x.XDestroyImage(img)
            def chunk(kind,data):
                return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
            Path(os.environ['BOOKMARK_SCREENSHOT']).write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',800,190,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
        event(4,4,40,145,1)
        check_url('https://example.com/first')
        event(4,4,690,90,1)
        until(lambda: pixel(684,88)==0x202b38,'mouse bookmark removal failed')
        key(ord('b'),5)
        until(lambda: pixel(12,112)==0x202b38,'bookmark popup absent')
        key(0xff0d)
        check_url('https://example.com/second')
        print('ok - mouse navigation/removal and saved indicator')

        key(ord('t'),4)
        until(lambda: pixel(700,140)==0x1d3557,'new tab did not show home')
        key(ord('b'),5)
        until(lambda: pixel(12,112)==0x202b38,'bookmarks not shared across tabs')
        key(0xff1b)
        until(lambda: pixel(12,112)==0x1d3557,'escape did not dismiss popup')
        x.XResizeWindow(d,w,420,708);x.XFlush(d)
        until(lambda: pixel(304,88)==0x202b38,'narrow bookmark indicator missing')
        event(4,4,375,90,1)
        until(lambda: pixel(12,112)==0x202b38,'narrow bookmark list inaccessible')
        key(0xff1b)
        assert calls()==expected
        print('ok - tabs, narrow viewport and dismiss do not navigate')

        # Save the currently displayed local home page while another page loads.
        key(ord('l'),4);type_text('https://example.com/slow');key(0xff0d)
        until(lambda: len(calls())==len(expected)+1,'slow worker not started')
        key(ord('d'),4)
        until(lambda: pixel(304,88)==0xb38a40,'pending navigation did not save displayed home')
        expected.append('https://example.com/slow')
        until(lambda: pixel(400,140)==0x234500+len(expected),'slow page did not commit')
        until(lambda: pixel(304,88)==0x202b38,'unverified pending URL was saved')
        x.XResizeWindow(d,w,420,160);x.XFlush(d)
        key(ord('b'),5);key(0xff54)  # second favorite, home, fits only one visible row
        until(lambda: pixel(12,145)==0x33495d,'selected favorite missing from short viewport')
        event(4,4,40,145,1)
        until(lambda: pixel(400,140)==0x1d3557,'short viewport did not open selected Home favorite')
        assert calls()==expected
        print('ok - in-flight acquisition saves only displayed page and short popup scrolls')
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)
