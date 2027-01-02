#!/usr/bin/env python3
"""Persistent favorites through actual native X11 entry point and private HOME."""
import ctypes as C
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import shutil
import struct
import subprocess
import tempfile
import time
import zlib

from x11_test_utils import wait_viewable

BROWSER = Path(os.environ["BROWSER"]).resolve()
RENDERER = Path(os.environ["SESSION_RENDERER"]).resolve()
TITLE = r'(0x[0-9a-f]+) "HematoBrowser - Bloodium HTTPS laboratory'
HEADER = b"HEMATO_BOOKMARKS_V1\n"
PROFILE = ".hemato-browser-profile"
FILENAME = "bookmarks-v1"

x = C.CDLL("libX11.so.6")
x.XOpenDisplay.restype = C.c_void_p
d = x.XOpenDisplay(None)
assert d
x.XSendEvent.argtypes = [C.c_void_p,C.c_ulong,C.c_int,C.c_long,C.c_void_p]
x.XFlush.argtypes = [C.c_void_p]
x.XKeysymToKeycode.argtypes = [C.c_void_p,C.c_ulong]
x.XKeysymToKeycode.restype = C.c_uint
x.XGetImage.argtypes = [C.c_void_p,C.c_ulong,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_ulong,C.c_int]
x.XGetImage.restype = C.c_void_p
x.XGetPixel.argtypes = [C.c_void_p,C.c_int,C.c_int]
x.XGetPixel.restype = C.c_ulong
x.XDestroyImage.argtypes = [C.c_void_p]
x.XInternAtom.argtypes = [C.c_void_p,C.c_char_p,C.c_int]
x.XInternAtom.restype = C.c_ulong
x.XCloseDisplay.argtypes = [C.c_void_p]

def windows():
    return set(re.findall(TITLE,subprocess.check_output(["xwininfo","-root","-tree"],text=True)))

def until(p,predicate,message,seconds=5):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        if p.poll() is not None:
            raise AssertionError((message,p.returncode,p.stderr.read()))
        if predicate():return
        time.sleep(.025)
    raise AssertionError(message)

def pixel(w,px,py):
    img=x.XGetImage(d,w,px,py,1,1,0xffffffff,2)
    assert img
    result=x.XGetPixel(img,0,0)
    x.XDestroyImage(img)
    return result

def key(w,keysym,state=0):
    e=bytearray(192)
    struct.pack_into("<i",e,0,2)
    struct.pack_into("<Q",e,24,d)
    struct.pack_into("<Q",e,32,w)
    struct.pack_into("<IIi",e,80,state,x.XKeysymToKeycode(d,keysym),1)
    buf=(C.c_ubyte*192).from_buffer(e)
    assert x.XSendEvent(d,w,0,1,C.byref(buf))
    x.XFlush(d)

def type_text(w,value):
    shifted={':':';','?':'/','#':'3','_':'-'}
    for c in value:
        key(w,ord(shifted.get(c,c)),1 if c in shifted else 0)

def close(p,w):
    e=(C.c_ulong*24)()
    e[0]=33;e[2]=1;e[3]=d;e[4]=w
    e[5]=x.XInternAtom(d,b"WM_PROTOCOLS",0);e[6]=32
    e[7]=x.XInternAtom(d,b"WM_DELETE_WINDOW",0)
    assert x.XSendEvent(d,w,0,0,C.byref(e))
    x.XFlush(d)
    assert p.wait(timeout=5)==0

def launch(home,worker,persistent=True,launcher=None,env_overrides=None,responsive=False,executable=None):
    before=windows()
    if launcher is not None:
        args=[str(launcher)] if persistent else [str(launcher),"--session-only"]
    else:
        args=[str(executable or BROWSER),"--responsive-web-ui" if responsive else "--experimental-web-ui",str(RENDERER),str(worker)]
        if persistent:args.append("--persistent-bookmarks")
    env={k:v for k,v in os.environ.items() if not k.startswith("HEMATO_")}
    env.update({"HOME":str(home),**(env_overrides or {})})
    p=subprocess.Popen(args,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        until(p,lambda:len(windows()-before)==1,"persistent browser did not open")
        w=int((windows()-before).pop(),16)
        wait_viewable(p,w)
        until(p,lambda:pixel(w,700,140)==0x1d3557,"home not painted")
        return p,w
    except BaseException:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)
        raise

def save(w):
    key(w,ord("d"),4)

def navigate(p,w,url,log):
    old=log.read_text().splitlines()
    key(w,ord("l"),4)
    type_text(w,url)
    key(w,0xff0d)
    until(p,lambda:log.read_text().splitlines()==old+[url],"expected one verified acquisition")
    until(p,lambda:pixel(w,700,140)==0x234500+len(old)+1,"expected committed page pixels")

def mode(path):
    return stat.S_IMODE(path.stat().st_mode)

def assert_state(condition,message):
    assert condition,message

with tempfile.TemporaryDirectory(prefix="hemato-private-favorites-",dir="/tmp") as tmp:
    root=Path(tmp)
    log=root/"calls";log.write_text("")
    worker=root/"network"
    worker.write_text("#!/usr/bin/python3\n"+f"""
import json,sys
from pathlib import Path
log=Path({str(log)!r})
url=sys.argv[2]
with log.open('a') as f:f.write(url+'\\n')
color=f'#{{0x234500+len(log.read_text().splitlines()):06x}}'
sys.stdout.write(json.dumps({{'url':url,'html':'<style>html,body{{background:'+color+';margin:0}}</style><p>Persistent bookmark fixture</p>','status':200,'redirects':0}},separators=(',',':')))
""")
    worker.chmod(0o700)
    home=root/"home";home.mkdir(mode=0o700)
    profile=home/PROFILE
    stored=profile/FILENAME
    p,w=launch(home,worker)
    try:
        assert not profile.exists(), "startup created profile without a Save"
        navigate(p,w,"https://example.com/one",log)
        save(w)
        until(p,lambda:stored.is_file() and pixel(w,684,88)==0xb38a40,"favorite not saved visibly and on disk")
        assert stored.read_bytes()==HEADER+b"https://example.com/one\n"
        assert mode(profile)==0o700 and mode(stored)==0o600
        assert stored.stat().st_nlink==1
        navigate(p,w,"https://example.com/two",log)
        save(w)
        until(p,lambda:stored.read_bytes()==HEADER+b"https://example.com/one\nhttps://example.com/two\n","second favorite not saved")
        close(p,w)
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)
    assert not list(profile.glob(".bookmarks-v1.tmp-*"))
    p,w=launch(home,worker)
    try:
        prior=log.read_text().splitlines()
        key(w,ord("b"),5)
        until(p,lambda:pixel(w,12,112)==0x202b38,"favorites popup missing after restart")
        assert log.read_text().splitlines()==prior,"opening favorites unexpectedly acquired URLs"
        if os.environ.get("BOOKMARK_PROFILE_SCREENSHOT"):
            img=x.XGetImage(d,w,0,0,800,210,0xffffffff,2)
            assert img
            raw=bytearray()
            for yy in range(210):
                raw.append(0)
                for xx in range(800):
                    rgb=x.XGetPixel(img,xx,yy)
                    raw.extend(((rgb>>16)&255,(rgb>>8)&255,rgb&255))
            x.XDestroyImage(img)
            def chunk(kind,data):
                return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
            Path(os.environ["BOOKMARK_PROFILE_SCREENSHOT"]).write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",800,210,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b""))
        key(w,0xff0d)
        until(p,lambda:log.read_text().splitlines()==prior+["https://example.com/one"],"stored favorite did not restore")
        until(p,lambda:pixel(w,684,88)==0xb38a40,"restored favorite indicator missing")
        save(w)
        until(p,lambda:stored.read_bytes()==HEADER+b"https://example.com/two\n","favorite removal not durable")
        navigate(p,w,"https://example.com/private?token=abc",log)
        previous=stored.read_bytes()
        save(w);time.sleep(.2)
        assert stored.read_bytes()==previous and pixel(w,684,88)!=0xb38a40,"query-bearing URL persisted"
        close(p,w)
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)
    print("ok - actual Save/restart/Favorites/Remove, private modes, no acquisition on opening list, query refusal")

    # Existing session-only direct mode ignores persistent profile and does
    # not mutate it. A private profile should never be consulted implicitly.
    p,w=launch(home,worker,persistent=False)
    try:
        before=stored.read_bytes();save(w)
        until(p,lambda:pixel(w,684,88)==0xb38a40,"session-only bookmark not saved")
        assert stored.read_bytes()==before
        close(p,w)
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)

    # Contention is nonblocking and a stale running instance refreshes the
    # latest committed data rather than silently overwriting another window.
    p,w=launch(home,worker)
    q,v=launch(home,worker)
    try:
        save(w)
        until(p,lambda:stored.read_bytes()==HEADER+b"https://example.com/two\nabout:home\n","first instance failed to commit")
        latest=stored.read_bytes()
        save(v);time.sleep(.2)
        assert stored.read_bytes()==latest,"stale instance overwrote latest favorites"
        until(q,lambda:pixel(v,684,88)==0xb38a40,"stale instance did not refresh")
        fd=os.open(profile,os.O_RDONLY|os.O_DIRECTORY)
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            save(v);time.sleep(.2)
            assert stored.read_bytes()==latest,"busy lock changed file"
        finally:os.close(fd)
        save(v)
        until(q,lambda:stored.read_bytes()==HEADER+b"https://example.com/two\n","explicit retry did not remove favorite")
        close(q,v);close(p,w)
    finally:
        for proc in (p,q):
            if proc.poll() is None:proc.terminate()
            proc.wait(timeout=5)
    print("ok - stale instance refresh/retry and nonblocking profile lock protect data")

    def refused(case_home, verify):
        p,w=launch(case_home,worker)
        try:
            save(w);time.sleep(.2)
            assert pixel(w,684,88)!=0xb38a40,"refused persistent Save presented success"
            verify()
            close(p,w)
        finally:
            if p.poll() is None:p.terminate()
            p.wait(timeout=5)

    def fresh(name):
        h=root/name;h.mkdir(mode=0o700)
        pr=h/PROFILE;pr.mkdir(mode=0o700)
        return h,pr,pr/FILENAME

    for name,payload in [("corrupt",b"not a profile\n"),("oversized",b"x"*20000),
                         ("duplicate",HEADER+b"about:home\nabout:home\n"),
                         ("query",HEADER+b"https://example.com/?token=x\n"),
                         ("noncanonical",HEADER+b"https://EXAMPLE.COM/\n")]:
        h,pr,f=fresh(name);f.write_bytes(payload);f.chmod(0o600)
        refused(h,lambda f=f,payload=payload: assert_state(f.read_bytes()==payload,"invalid profile overwritten"))
    h,pr,f=fresh("symlink")
    decoy=root/"untouched";decoy.write_bytes(b"private fixture");decoy.chmod(0o600)
    f.symlink_to(decoy);refused(h,lambda: assert_state(f.is_symlink() and decoy.read_bytes()==b"private fixture","symlink followed"))
    h,pr,f=fresh("hardlink")
    os.link(decoy,f);refused(h,lambda: assert_state(decoy.read_bytes()==b"private fixture" and f.stat().st_nlink==2,"hardlink changed"))
    h,pr,f=fresh("fifo");os.mkfifo(f,0o600)
    refused(h,lambda: assert_state(stat.S_ISFIFO(f.lstat().st_mode),"FIFO changed"))
    h,pr,f=fresh("weak-file");f.write_bytes(HEADER);f.chmod(0o644)
    refused(h,lambda: assert_state(mode(f)==0o644 and f.read_bytes()==HEADER,"weak permissions changed"))
    h,pr,f=fresh("weak-dir");pr.chmod(0o755)
    refused(h,lambda: assert_state(mode(pr)==0o755 and not f.exists(),"weak directory changed"))
    h=root/"dir-link";h.mkdir(mode=0o700);(h/PROFILE).symlink_to(profile)
    snapshot=stored.read_bytes()
    refused(h,lambda: assert_state((h/PROFILE).is_symlink() and stored.read_bytes()==snapshot,"linked directory changed"))
    alias=root/"home-link";alias.symlink_to(home)
    refused(alias,lambda: assert_state(alias.is_symlink() and stored.read_bytes()==snapshot,"linked HOME changed"))
    ancestor=root/"writable-ancestor";ancestor.mkdir(mode=0o700);ancestor.chmod(0o770)
    h=ancestor/"home";h.mkdir(mode=0o700)
    refused(h,lambda: assert_state(not (h/PROFILE).exists(),"unsafe ancestor accepted"))
    print("ok - malformed/oversize/duplicate/query/noncanonical records, symlink/hardlink/FIFO/mode and HOME/dir/ancestor refusal without overwrite")

    # Exercise the real packaged launcher, not just the direct lab flag.
    bundle=root/"bundle";bundle.mkdir()
    bins=bundle/"bin";bins.mkdir()
    (bins/"hemato-browser").symlink_to(BROWSER)
    (bins/"hemato-session-renderer").symlink_to(RENDERER)
    (bins/"hemato-network").symlink_to(worker)
    launcher=bundle/"run-browser.sh"
    shutil.copy2(Path(__file__).resolve().parents[1]/"packaging/linux/run-browser.sh",launcher)
    launcher.chmod(0o700)
    for persistent in (True,False):
        h=root/("launch-profile" if persistent else "launch-session");h.mkdir(mode=0o700)
        p,w=launch(h,worker,persistent,launcher)
        try:
            assert not (h/PROFILE).exists()
            save(w)
            until(p,lambda:pixel(w,684,88)==0xb38a40,"packaged launcher Save indicator missing")
            if persistent:
                assert (h/PROFILE/FILENAME).read_bytes()==HEADER+b"about:home\n"
            else:
                assert not (h/PROFILE).exists(),"session-only launcher persisted a favorite"
            close(p,w)
        finally:
            if p.poll() is None:p.terminate()
            p.wait(timeout=5)
    print("ok - actual packaged launcher defaults to explicit-save persistence; --session-only opt-out")

    # Old managed BIN installations retain the historical launcher during
    # activation. Verify the actual selected binary and stamped slot, not
    # merely the presence of an inherited launcher environment variable.
    managed=root/"legacy-managed";managed.mkdir(mode=0o700)
    versions=managed/"versions";versions.mkdir(mode=0o700)
    tag="v0.1.0-alpha.123"
    active=versions/tag;active.mkdir(mode=0o700)
    for directory,version in ((managed,"v0.1.0-alpha.22"),(active,tag)):
        (directory/"bin").mkdir(mode=0o700)
        shutil.copy2(BROWSER,directory/"bin/hemato-browser")
        (directory/"INSTALLER_VERSION").write_text(version+"\n")
        (directory/"SOURCE_COMMIT").write_text("a"*40+"\n")
        (directory/"SOURCE_BLOODIUM_COMMIT").write_text("b"*40+"\n")
    (active/"bin/hemato-session-renderer").symlink_to(RENDERER)
    (active/"bin/hemato-network").symlink_to(worker)
    (managed/"PORTABLE_MANAGED").write_text("hemato-portable-v1\n")
    (managed/".hemato-state").write_text(tag+"\nbase\n"+tag+"\n")
    (managed/"PORTABLE_MANAGED").chmod(0o600)
    (managed/".hemato-state").chmod(0o600)
    legacy=managed/"run-browser.sh"
    shutil.copy2(Path(__file__).parent/"fixtures/legacy-alpha22-launcher.sh",legacy);legacy.chmod(0o700)
    for optout in (False,True):
        h=root/("legacy-session" if optout else "legacy-profile");h.mkdir(mode=0o700)
        p,w=launch(h,worker,True,legacy,{"HEMATO_BOOKMARKS_SESSION_ONLY":"1"} if optout else None)
        try:
            assert not (h/PROFILE).exists()
            save(w)
            until(p,lambda:pixel(w,684,88)==0xb38a40,"legacy launcher Save indicator missing")
            if optout:
                assert not (h/PROFILE).exists(),"old launcher session-only opt-out ignored"
            else:
                assert (h/PROFILE/FILENAME).read_bytes()==HEADER+b"about:home\n"
            close(p,w)
        finally:
            if p.poll() is None:p.terminate()
            p.wait(timeout=5)
    h=root/"forged-env";h.mkdir(mode=0o700)
    p,w=launch(h,worker,False,None,{"HEMATO_PORTABLE_LAUNCHER":str(legacy),"HEMATO_INSTALLED_VERSION":tag},True)
    try:
        save(w)
        until(p,lambda:pixel(w,684,88)==0xb38a40,"direct responsive session Save failed")
        assert not (h/PROFILE).exists(),"fake inherited launcher enabled persistent profile"
        close(p,w)
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)
    # Even the real selected executable cannot take the legacy profile
    # path if its managed state does not name that slot.
    (managed/".hemato-state").write_text("base\n"+tag+"\n"+tag+"\n")
    h=root/"stale-slot";h.mkdir(mode=0o700)
    p,w=launch(h,worker,False,None,{"HEMATO_PORTABLE_LAUNCHER":str(legacy),"HEMATO_INSTALLED_VERSION":tag},True,active/"bin/hemato-browser")
    try:
        save(w)
        until(p,lambda:pixel(w,684,88)==0xb38a40,"mismatched slot session Save failed")
        assert not (h/PROFILE).exists(),"mismatched managed state enabled persistent profile"
        close(p,w)
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)
    print("ok - actual legacy managed BIN selected slot persists explicit Saves; opt-out, forged env and mismatched slot remain ephemeral")

x.XCloseDisplay(d)
