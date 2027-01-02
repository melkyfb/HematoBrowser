"""Synchronization for test-owned native windows before sampling pixels."""
import re
import subprocess
import time


def wait_viewable(process, window, seconds=7):
    """Root-tree discovery precedes mapping; XGetImage requires IsViewable."""
    wid = hex(window) if isinstance(window, int) else window
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise AssertionError(("test window exited before mapping", process.returncode))
        result = subprocess.run(["xwininfo", "-id", wid], capture_output=True, text=True)
        if result.returncode == 0 and re.search(r"Map State:\s+IsViewable", result.stdout):
            return
        time.sleep(.025)
    raise AssertionError(f"test window {wid} did not become viewable")
