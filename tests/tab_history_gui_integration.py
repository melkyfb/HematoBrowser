#!/usr/bin/env python3
"""History selection through the actual X11 event loop and acquisition worker."""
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
with tempfile.TemporaryDirectory(prefix='hemato-history-') as tmp:
    log = Path(tmp) / 'calls'
    worker = Path(tmp) / 'network'
    worker.write_text(f"""#!/usr/bin/python3
import json, sys, time
from pathlib import Path
url=sys.argv[2]
with Path({str(log)!r}).open('a') as f:f.write(url+'\\n')
count=len(Path({str(log)!r}).read_text().splitlines())
if url.endswith('/first') and Path({str(log)!r}).read_text().splitlines().count(url)>=3:
    sys.exit(1)
if url.endswith('/slow'):time.sleep(.6)
color=f'#{{0x234500+count:06x}}'
sys.stdout.write(json.dumps({{'url':url,'html':'<style>html,body{{background:'+color+';margin:0}}</style><p>Address editing fixture</p>','status':200,'redirects':0}},separators=(',',':')))
""")
    worker.chmod(0o700)
    p = subprocess.Popen([str(browser), '--experimental-web-ui', str(renderer), str(worker)],
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env={**os.environ,"HEMATO_INSTALLED_VERSION":""})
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
        for segment in ['first','second','third']:
            key(ord('l'),4);type_text('https://example.com/'+segment);key(0xff0d)
            check_url('https://example.com/'+segment)
        key(ord('l'),4);type_text('https://example.com/draft')
        key(ord('h'),4)
        until(lambda: pixel(12,112)==0x202b38,'history panel not displayed')
        until(lambda: pixel(12,145)==0x33495d,'current history entry not selected')
        key(0xff54);key(0xff54)
        until(lambda: pixel(12,193)==0x33495d,'older entry not selected')
        if os.environ.get('HISTORY_SCREENSHOT'):
            img=x.XGetImage(d,w,0,0,800,250,0xffffffff,2);assert img
            raw=bytearray()
            for yy in range(250):
                raw.append(0)
                for xx in range(800):
                    rgb=x.XGetPixel(img,xx,yy)
                    raw.extend(((rgb>>16)&255,(rgb>>8)&255,rgb&255))
            x.XDestroyImage(img)
            def chunk(kind,data):
                return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
            Path(os.environ['HISTORY_SCREENSHOT']).write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',800,250,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
        key(0xff0d)
        check_url('https://example.com/first')
        key(0xff53,8)
        check_url('https://example.com/second')
        print('ok - history jump preserves forward branch; unsubmitted draft never appears')

        # The third acquisition of first fails. Jump must retain second's frame/cursor.
        key(ord('h'),4)
        until(lambda: pixel(12,169)==0x33495d,'second entry not selected')
        event(4,4,40,194,1)
        expected.append('https://example.com/first')
        until(lambda: calls()==expected,'failed worker not invoked')
        time.sleep(.3)
        assert pixel(700,140)==0x234500+len(expected)-1
        key(0xff53,8)
        check_url('https://example.com/third')
        print('ok - failed jump retains cursor and last verified pixels')

        # Favorites menu offers a discoverable History switch.
        event(4,4,756,90,1)
        until(lambda: pixel(12,112)==0x202b38,'list not open')
        event(4,4,520,122,1)
        until(lambda: pixel(12,145)==0x33495d,'history switch not visible')
        event(4,4,40,169,1)
        check_url('https://example.com/second')
        key(ord('t'),4)
        until(lambda: pixel(700,140)==0x1d3557,'new tab not home')
        key(ord('h'),4)
        until(lambda: pixel(12,145)==0x33495d,'new tab history not shown')
        key(0xff54);key(0xff0d)
        assert calls()==expected
        key(ord('w'),4)
        check_url('https://example.com/second')
        key(ord('h'),4)
        x.XResizeWindow(d,w,420,160);x.XFlush(d)
        until(lambda: pixel(12,145)==0x33495d,'selected row missing from short viewport')
        key(0xff52);event(4,4,40,145,1)
        until(lambda: len(calls())==len(expected)+1,'short viewport history click failed')
        expected.append('https://example.com/third')
        assert calls()==expected
        print('ok - list switch, independent tab history and short viewport selection')

        x.XResizeWindow(d,w,800,708);x.XFlush(d)
        until(lambda: pixel(700,140)==0x234500+len(expected),'third page not restored')
        key(ord('l'),4);type_text('https://example.com/slow');key(0xff0d)
        expected.append('https://example.com/slow')
        until(lambda: calls()==expected,'slow acquisition did not start')
        key(ord('h'),4)
        until(lambda: pixel(12,145)==0x33495d,'committed page not selected')
        time.sleep(.8)
        key(0xff0d)
        until(lambda: pixel(700,140)==0x234500+len(expected)-1,'pending page incorrectly committed')
        assert calls()==expected
        print('ok - opening history cancels pending acquisition and retains verified page')

        # History takes foreground ownership without losing the update notice.
        key(ord('u'),5)
        until(lambda: pixel(12,112)==0x202b38,'update notice missing')
        key(ord('h'),4)
        until(lambda: pixel(12,145)==0x33495d,'history did not supersede update notice')
        key(0xff1b)
        until(lambda: pixel(12,145)==0x202b38,'update notice not restored after dismiss')
        key(0xff1b)
        until(lambda: pixel(700,140)==0x234500+len(expected)-1,'notice dismissed into wrong page')
        assert calls()==expected
        print('ok - update notice and history overlay coexist without acquisition')


    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)
