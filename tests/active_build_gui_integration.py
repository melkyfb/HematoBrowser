#!/usr/bin/env python3
"""An already-distributed managed launcher must show the selected binary's metadata."""
import ctypes as C
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import time
from x11_test_utils import wait_viewable

browser = Path(os.environ['BROWSER']).resolve()
renderer = Path(os.environ['SESSION_RENDERER']).resolve()
network = Path(os.environ['NETWORK']).resolve()
version = 'v0.1.0-alpha.123'
source = 'a' * 40
engine = 'b' * 40
change = 'Regression fixture selected active version'
pattern = r'(0x[0-9a-f]+) "HematoBrowser - Bloodium HTTPS laboratory \| v0\.1\.0-alpha\.123"'

def windows(title_pattern):
    return set(re.findall(title_pattern, subprocess.check_output(['xwininfo', '-root', '-tree'], text=True)))

def capture(command, env, title_pattern=pattern):
    old = windows(title_pattern)
    proc = subprocess.Popen(command, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    x = C.CDLL('libX11.so.6')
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
    x.XKeysymToKeycode.argtypes = [C.c_void_p,C.c_ulong]
    x.XKeysymToKeycode.restype = C.c_uint
    x.XCloseDisplay.argtypes = [C.c_void_p]
    def until(predicate, message):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                raise AssertionError(proc.stderr.read())
            if predicate():
                return
            time.sleep(.025)
        raise AssertionError(message)
    try:
        until(lambda: len(windows(title_pattern)-old)==1, 'installed version missing from title')
        w = int((windows(title_pattern)-old).pop(), 16)
        wait_viewable(proc,w)
        def pixel(px,py):
            image=x.XGetImage(d,w,px,py,1,1,0xffffffff,2)
            assert image
            color=x.XGetPixel(image,0,0)
            x.XDestroyImage(image)
            return color
        def event(kind,mask,px=0,py=0,code=0):
            e=bytearray(192)
            struct.pack_into('<i',e,0,kind)
            struct.pack_into('<Q',e,24,d)
            struct.pack_into('<Q',e,32,w)
            struct.pack_into('<ii',e,64,px,py)
            struct.pack_into('<IIi',e,80,0,code,1)
            buf=(C.c_ubyte*192).from_buffer(e)
            assert x.XSendEvent(d,w,0,mask,C.byref(buf))
            x.XFlush(d)
        until(lambda: pixel(700,140)==0x1d3557,'home not painted')
        event(4,4,780,60,1)
        until(lambda: pixel(560,112)==0x33495d,'menu not painted')
        for code in (0xff54,0xff54):
            event(2,1,code=x.XKeysymToKeycode(d,code))
        until(lambda: pixel(560,176)==0x33495d,'About selection not painted')
        event(2,1,code=x.XKeysymToKeycode(d,0xff0d))
        until(lambda: pixel(2,120)==0x202b38,'About not painted')
        # Capture text raster exactly, including installed version, three source
        # metadata rows and recent changes. No OCR/font assumptions.
        image=x.XGetImage(d,w,0,133,800,116,0xffffffff,2)
        assert image
        result=tuple(x.XGetPixel(image,xx,yy) for yy in range(116) for xx in range(800))
        x.XDestroyImage(image)
        return result
    finally:
        x.XCloseDisplay(d)
        proc.terminate()
        proc.wait(timeout=5)

with tempfile.TemporaryDirectory(prefix='hemato-active-build-',dir='/tmp') as tmp:
    root=Path(tmp)/'managed'
    root.mkdir(mode=0o700)
    versions=root/'versions'
    versions.mkdir(mode=0o700)
    active=versions/version
    active.mkdir(mode=0o700)
    for directory,tag in ((root,'v0.1.0-alpha.122'),(active,version)):
        (directory/'bin').mkdir()
        shutil.copy2(browser,directory/'bin/hemato-browser')
        (directory/'INSTALLER_VERSION').write_text(tag+'\n')
    # Root metadata is intentionally stale and must not leak into active About.
    (root/'SOURCE_COMMIT').write_text('c'*40+'\n')
    (root/'SOURCE_BLOODIUM_COMMIT').write_text('d'*40+'\n')
    (root/'RELEASE_CHANGES').write_text('Stale base changes\n')
    (active/'SOURCE_COMMIT').write_text(source+'\n')
    (active/'SOURCE_BLOODIUM_COMMIT').write_text(engine+'\n')
    (active/'RELEASE_CHANGES').write_text(change+'\n')
    shutil.copy2(renderer,active/'bin/hemato-session-renderer')
    # No external network program can run or succeed in this fixture.
    worker=active/'bin/hemato-network'
    worker.write_text('#!/bin/sh\nexit 99\n')
    worker.chmod(0o700)
    (root/'PORTABLE_MANAGED').write_text('hemato-portable-v1\n')
    (root/'.hemato-state').write_text(f'{version}\nbase\n{version}\n')
    launcher=root/'run-browser.sh'
    shutil.copy2(Path(__file__).parent/'fixtures/legacy-alpha22-launcher.sh',launcher)
    launcher.chmod(0o700)
    home=Path(tmp)/'profile-home';home.mkdir(mode=0o700)
    env={k:v for k,v in os.environ.items() if not k.startswith('HEMATO_')}
    env['HOME']=str(home)
    # Development path legacy environment remains a known-good render oracle.
    oracle=Path(tmp)/'reference-browser'
    shutil.copy2(browser,oracle)
    expected=capture([str(oracle),'--responsive-web-ui',str(renderer),str(worker)],
        {**env,'HEMATO_INSTALLED_VERSION':version,'HEMATO_SOURCE_COMMIT':source,
         'HEMATO_SOURCE_BLOODIUM_COMMIT':engine,'HEMATO_CHANGE_1':change})
    # A stale or hostile inherited environment must not override stamped files.
    actual=capture([str(launcher)],{**env,'HEMATO_SOURCE_COMMIT':'c'*40,
        'HEMATO_SOURCE_BLOODIUM_COMMIT':'d'*40,'HEMATO_CHANGE_1':'Stale inherited changes'})
    assert actual==expected, 'legacy managed launcher lost selected build metadata'
    print('ok - exact legacy launcher selects active title and About metadata, not stale root')

    # Bounded no-follow reads must reject symlinks, a FIFO, and oversized data
    # without hanging or importing anything from the stale root or environment.
    (active/'SOURCE_COMMIT').unlink()
    (active/'SOURCE_COMMIT').symlink_to(root/'SOURCE_COMMIT')
    (active/'SOURCE_BLOODIUM_COMMIT').unlink()
    os.mkfifo(active/'SOURCE_BLOODIUM_COMMIT')
    (active/'RELEASE_CHANGES').write_text('x'*544+'\n')
    unavailable=capture([str(oracle),'--responsive-web-ui',str(renderer),str(worker)],
        {**env,'HEMATO_INSTALLED_VERSION':version})
    rejected=capture([str(launcher)],{**env,'HEMATO_SOURCE_COMMIT':source,
        'HEMATO_SOURCE_BLOODIUM_COMMIT':engine,'HEMATO_CHANGE_1':change})
    assert rejected == unavailable, 'invalid selected metadata was read or substituted'
    print('ok - symlink/FIFO/oversized selected metadata rejected safely without environment fallback')


    # The legacy launcher itself refuses a mismatched slot; direct execution
    # must also refuse to label the wrong file as the selected release.
    no_version = r'(0x[0-9a-f]+) "HematoBrowser - Bloodium HTTPS laboratory"'
    missing=capture([str(oracle),'--responsive-web-ui',str(renderer),str(worker)],env,no_version)
    direct=[str(active/'bin/hemato-browser'),'--responsive-web-ui',str(renderer),str(worker)]
    for stamp in ('v0.1.0-alpha.122\n',None):
        if stamp is None:
            (active/'INSTALLER_VERSION').unlink()
        else:
            (active/'INSTALLER_VERSION').write_text(stamp)
        actual=capture(direct,{**env,'HEMATO_INSTALLED_VERSION':version,
            'HEMATO_SOURCE_COMMIT':source,'HEMATO_SOURCE_BLOODIUM_COMMIT':engine},no_version)
        assert actual==missing, 'missing or mismatched active slot accepted inherited metadata'
    print('ok - missing and mismatched slot stamps do not produce an installed release title')
