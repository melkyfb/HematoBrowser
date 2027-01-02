#!/usr/bin/env python3
"""Exercise the actual Windows HWND of the Blood-built trusted-only preview."""
import ctypes as C
from ctypes import wintypes as W
import subprocess
import shutil
import tempfile
import sys
import time
from pathlib import Path

exe = Path(sys.argv[1]).resolve()
# Branch builds have no release identity. Exercise a versioned private copy
# without inventing a tag in the distributable preview.
fixture = tempfile.TemporaryDirectory(prefix="hemato-title-")
release_stamp = exe.with_name("INSTALLER_VERSION")
if release_stamp.exists():
    version = release_stamp.read_text(encoding="ascii").strip()
else:
    version = "v0.1.0-alpha.123"
    copy = Path(fixture.name) / exe.name
    shutil.copy2(exe, copy)
    copy.with_name("INSTALLER_VERSION").write_text(version+"\n", encoding="ascii")
    exe = copy
expected_title = "HematoBrowser | Trusted Windows Preview | " + version
for args in ([], ["https://example.com"], ["--trusted-demo", "local.html"]):
    result = subprocess.run([exe, *args], capture_output=True, timeout=15)
    assert result.returncode == 2, (args, result.returncode, result.stderr)

user = C.WinDLL("user32", use_last_error=True)
gdi = C.WinDLL("gdi32", use_last_error=True)

def api(lib, name, result, *args):
    f = getattr(lib, name)
    f.restype = result
    f.argtypes = args
    return f

find = api(user, "FindWindowW", W.HWND, W.LPCWSTR, W.LPCWSTR)
pid_of = api(user, "GetWindowThreadProcessId", W.DWORD, W.HWND, C.POINTER(W.DWORD))
visible = api(user, "IsWindowVisible", W.BOOL, W.HWND)
rect = api(user, "GetClientRect", W.BOOL, W.HWND, C.POINTER(W.RECT))
get_dc = api(user, "GetDC", W.HDC, W.HWND)
release_dc = api(user, "ReleaseDC", C.c_int, W.HWND, W.HDC)
get_pixel = api(gdi, "GetPixel", W.DWORD, W.HDC, C.c_int, C.c_int)
post = api(user, "PostMessageW", W.BOOL, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
position = api(user, "SetWindowPos", W.BOOL, W.HWND, W.HWND, C.c_int, C.c_int, C.c_int, C.c_int, W.UINT)

def wait_for(predicate, message):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise AssertionError(f"preview exited {proc.returncode}: {message}")
        result = predicate()
        if result:
            return result
        time.sleep(0.05)
    raise AssertionError(message)

def find_preview():
    hwnd = find(None, expected_title)
    if not hwnd or not visible(hwnd):
        return None
    pid = W.DWORD()
    pid_of(hwnd, C.byref(pid))
    return hwnd if pid.value == proc.pid else None

def has_pixels():
    r = W.RECT()
    if not rect(hwnd, C.byref(r)) or r.right < 100 or r.bottom < 100:
        return False
    dc = get_dc(hwnd)
    if not dc:
        return False
    try:
        # COLORREF is 0x00BBGGRR; sample distinct top/bottom bands.
        # This also detects inverted rows, incorrect channel order and clipping.
        return (get_pixel(dc, r.right // 16, r.bottom // 12) == 0x563412
                and get_pixel(dc, r.right // 16, r.bottom * 37 // 60) == 0xCCBBAA)
    finally:
        release_dc(hwnd, dc)

with subprocess.Popen([exe, "--trusted-demo"], stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
    try:
        hwnd = wait_for(find_preview, "native HWND missing")
        wait_for(has_pixels, "native client pixels do not match Bloodium fixture")
        original = W.RECT()
        assert rect(hwnd, C.byref(original))
        assert position(hwnd, None, 100, 100, 600, 480, 0x0004 | 0x0010)

        def resized_pixels():
            r = W.RECT()
            return (rect(hwnd, C.byref(r)) and r.right < original.right
                    and r.bottom < original.bottom and has_pixels())

        try:
            wait_for(resized_pixels, "native client pixels failed after resize")
        except AssertionError:
            r = W.RECT()
            rect(hwnd, C.byref(r))
            dc = get_dc(hwnd)
            if dc:
                try:
                    print("resize diagnostic", (original.right, original.bottom), (r.right, r.bottom),
                          hex(get_pixel(dc, r.right // 16, r.bottom // 12)),
                          hex(get_pixel(dc, r.right // 16, r.bottom * 37 // 60)), flush=True)
                finally:
                    release_dc(hwnd, dc)
            raise
        assert post(hwnd, 0x0010, 0, 0), "WM_CLOSE failed"
        assert proc.wait(timeout=10) == 0, "preview did not exit cleanly"
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
fixture.cleanup()
print("ok: actual versioned Win32 HWND, rendered RGB/orientation, resized paint, WM_CLOSE, argument refusal")
