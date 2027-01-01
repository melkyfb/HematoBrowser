#!/usr/bin/env python3
"""Verify the product consumes the pinned standalone engine and no duplicate sources."""
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parents[1]
engine = root / "vendor/bloodium"

def git(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args], text=True).strip()

entry = git(root, "ls-files", "--stage", "vendor/bloodium").split()
assert len(entry) == 4 and entry[0] == "160000" and entry[2] == "0", entry
assert entry[1] == git(engine, "rev-parse", "HEAD"), "engine checkout differs from gitlink"
assert git(engine, "status", "--porcelain", "--untracked-files=no") == "", "tracked engine source modified"
assert git(root, "config", "-f", ".gitmodules", "--get", "submodule.vendor/bloodium.url") == "https://github.com/melkyfb/Bloodium.git"
assert not any((root / p).exists() for p in ("engine", "gfx", "net", "core", "extensions", "bloodium")), "duplicate engine directories"

def members(path):
    body = path.read_text().split("members:", 1)[1]
    return re.findall(r'"([^"]+)"', body)

engine_members = set(members(engine / "workspace.blood"))
host_members = members(root / "workspace.blood")
assert len(host_members) == len(set(host_members)), "duplicate workspace members"
assert set("vendor/bloodium/" + path for path in engine_members) == {
    path for path in host_members if path.startswith("vendor/bloodium/")
}, "engine workspace does not match product workspace"
assert "app/browser" in host_members and "app/browser" not in engine_members
for path in host_members:
    assert (root / path / "package.blood").is_file(), path
print(f"ok: pinned standalone engine {entry[1]} with {len(engine_members)} shared packages")
