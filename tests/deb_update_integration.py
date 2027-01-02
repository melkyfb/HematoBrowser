#!/usr/bin/env python3
"""Real root-mode worker and dpkg in an isolated user+mount namespace.

The network and signature verifier are explicit fixture stubs installed
only inside the namespace; the native worker, sha256sum, dpkg-deb, dpkg
and package database are real. No host package or privilege change.
"""
import hashlib
import json
import lzma
import os
from pathlib import Path
import struct
import shutil
import subprocess
import tempfile
import time

UPDATER = Path(os.environ["UPDATER"]).resolve()
RUNTIME = Path(os.environ.get("DEB_RUNTIME_BIN", str(UPDATER.parent))).resolve()
REPO_ROOT = Path(__file__).resolve().parent.parent
RUNTIME_NAMES = ["hemato-browser","hemato-broker","hemato-headless","hemato-renderer","hemato-session-renderer","hemato-network","hemato-sandbox-probe"]
TAG = "v0.1.0-alpha.2"
COMMIT = "a" * 40
ENGINE = "b" * 40
NAME = "hemato-browser-linux-x86_64.deb"
BUNDLE = "hemato-browser-linux-x86_64.tar.gz.sigstore.json"
URL = "https://github.com/melkyfb/HematoBrowser/releases"
REPO = "1519974709"


def package(work, alpha, *, name="hemato-browser", arch="amd64", stamp=None, bad=None):
    root = work / f"source-{alpha}-{name}-{arch}-{stamp or 'valid'}-{bad or 'clean'}"
    (root / "DEBIAN").mkdir(parents=True)
    (root / "opt/hemato-browser").mkdir(parents=True)
    (root / "DEBIAN/control").write_text(
        f"Package: {name}\nVersion: 0.1.0~alpha.{alpha}\nArchitecture: {arch}\n"
        "Maintainer: Test <test@example.invalid>\nDescription: synthetic isolated fixture\n"
    )
    data = root / "opt/hemato-browser"
    (data / "INSTALLER_VERSION").write_text(f"{stamp or f'v0.1.0-alpha.{alpha}'}\n")
    (data / "SOURCE_COMMIT").write_text(COMMIT + "\n")
    (data / "SOURCE_BLOODIUM_COMMIT").write_text(ENGINE + "\n")
    (data/"bin").mkdir()
    shutil.copyfile(UPDATER,data/"bin/hemato-updater")
    for binary in RUNTIME_NAMES:
        shutil.copyfile(RUNTIME/binary, data/"bin"/binary)
    shutil.copyfile(REPO_ROOT/"packaging/linux/run-browser.sh",data/"run-browser.sh")
    (data/"examples").mkdir()
    shutil.copyfile(REPO_ROOT/"vendor/bloodium/examples/hello.html",data/"examples/hello.html")
    (root/"usr/bin").mkdir(parents=True)
    (root/"usr/share/applications").mkdir(parents=True)
    (root/"usr/bin/hemato-browser").symlink_to("../../opt/hemato-browser/run-browser.sh")
    (root/"usr/bin/hemato-headless").symlink_to("../../opt/hemato-browser/bin/hemato-headless")
    shutil.copyfile(REPO_ROOT/"packaging/linux/hemato-browser.desktop",root/"usr/share/applications/hemato-browser.desktop")
    for entry in root.rglob("*"):
        if not entry.is_symlink(): entry.chmod(0o755 if entry.is_dir() else 0o644)
    root.chmod(0o755)
    for executable in (data/"bin").iterdir(): executable.chmod(0o755)
    (data/"run-browser.sh").chmod(0o755)
    if bad == "script":
        postinst = root / "DEBIAN/postinst"
        postinst.write_text("#!/bin/sh\nexit 99\n")
        postinst.chmod(0o755)
    elif bad == "replaces":
        with (root/"DEBIAN/control").open("a") as control: control.write("Replaces: unrelated-package\n")
    elif bad == "path":
        etc = root / "etc"
        etc.mkdir(mode=0o755)
        outside = etc / "unexpected"
        outside.write_text("denied")
        outside.chmod(0o644)
    elif bad == "link":
        (data / "untrusted-link").symlink_to("/etc/passwd")
    elif bad == "writable":
        (data / "SOURCE_COMMIT").chmod(0o666)
    elif bad == "missing-binary":
        (data/"bin/hemato-network").unlink()
    elif bad == "nonexecutable":
        (data/"bin/hemato-browser").chmod(0o644)
    elif bad == "missing-alias":
        (root/"usr/bin/hemato-browser").unlink()
    elif bad == "shared-dir-mode":
        (root/"usr/bin").chmod(0o700)
    output = work / (root.name + ".deb")
    subprocess.run(["dpkg-deb", "--root-owner-group", "--build", root, output], check=True, capture_output=True)
    data=output.read_bytes()
    output.unlink()
    shutil.rmtree(root)
    return data


def frame(data, *, tag=TAG, commit=COMMIT, digest=None, bundle=b"fixture-provenance"):
    return (b"HDU1" + bytes([len(tag)]) + tag.encode() + commit.encode()
            + (digest or hashlib.sha256(data).hexdigest()).encode()
            + struct.pack("<I", len(bundle)) + bundle + data)


with tempfile.TemporaryDirectory(prefix="hemato-deb-namespace-") as tmp:
    work = Path(tmp)
    old = package(work, 1)
    candidate = package(work, 2)
    wrong_name = package(work, 2, name="different-browser")
    wrong_stamp = package(work, 2, stamp="v0.1.0-alpha.9")
    wrong_arch = package(work, 2, arch="all")
    invalid_layouts = [package(work,2,bad=kind) for kind in ("script","replaces","path","link","writable","missing-binary","nonexecutable","missing-alias","shared-dir-mode")]
    inspect_file = work / "candidate.deb"
    inspect_file.write_bytes(candidate)
    preflight = subprocess.run([UPDATER, "--inspect-deb", inspect_file, TAG, COMMIT], capture_output=True)
    assert preflight.returncode == 0, (preflight.returncode, preflight.stdout, preflight.stderr)
    # Construct a GNU tar/dpkg parser differential without installing it.
    malformed = bytearray(subprocess.check_output(["dpkg-deb","--fsys-tarfile",inspect_file]))
    offset = 0
    while malformed[offset:offset+512] != bytes(512):
        header = malformed[offset:offset+512]
        size = int(header[124:136].strip(b"\x00 "),8)
        if header[:100].split(b"\x00",1)[0].endswith(b"/INSTALLER_VERSION"):
            header[124]=0  # leading NUL before octal digits
            header[148:156]=b"        "
            header[148:156]=f"{sum(header):06o}\0 ".encode()
            malformed[offset:offset+512]=header
            break
        offset += 512 + ((size+511)//512)*512
    else:
        raise AssertionError("missing numeric-header mutation target")
    def ar_member(name,data):
        h=(f"{name + '/':<16}{0:<12}{0:<6}{0:<6}{100644:<8}{len(data):<10}\x60\n").encode()
        assert len(h)==60
        return h+data+(b"\n" if len(data)%2 else b"")
    bad_numeric=b"!<arch>\n"+ar_member("debian-binary",b"2.0\n")+ar_member(
        "control.tar.xz", lzma.compress(subprocess.check_output(["dpkg-deb","--ctrl-tarfile",inspect_file])))+ar_member("data.tar.xz",lzma.compress(malformed))
    invalid_layouts.append(bad_numeric)
    for index, payload in enumerate(invalid_layouts):
        rejected = work / f"bad-{index}.deb"
        rejected.write_bytes(payload)
        result = subprocess.run([UPDATER, "--inspect-deb", rejected, TAG, COMMIT], capture_output=True)
        assert result.returncode != 0, (index, result.stdout, result.stderr)
    old_file = work / "old.deb"
    old_file.write_bytes(old)
    metadata = json.dumps([{
        "tag_name": TAG, "draft": False, "prerelease": True,
        "html_url": URL + "/tag/" + TAG,
        "assets": [{"name": n, "browser_download_url": URL + "/download/" + TAG + "/" + n}
                   for n in [NAME, NAME + ".sha256", BUNDLE,
                             "hemato-browser-linux-x86_64.tar.gz",
                             "hemato-browser-linux-x86_64.tar.gz.sha256"]],
    }])
    curl = work / "curl"
    curl.write_text("#!/usr/bin/python3\n" + f"""
import sys,json
url=sys.argv[-1]
assert '--disable' in sys.argv and '--noproxy' in sys.argv
if url=='https://api.github.com/repos/melkyfb/HematoBrowser/releases?per_page=10':
 print({metadata!r})
elif url=='https://api.github.com/repos/melkyfb/HematoBrowser/commits/{TAG}':
 print(json.dumps({{'sha':{COMMIT!r}}}))
else: sys.exit(1)
print('200',end='')
""")
    gh = work / "gh"
    gh.write_text("#!/usr/bin/python3\n" + f"""
import sys, hashlib, os
from pathlib import Path
if sys.argv[1:]==['--version']:
 print('gh version 2.102.0 (fixture)');sys.exit(0)
args=sys.argv[1:]
assert args[:2]==['attestation','verify']
assert args[3:]==['--repo','melkyfb/HematoBrowser','--bundle',str(Path(args[2]).parent/{BUNDLE!r}),
 '--signer-workflow','melkyfb/HematoBrowser/.github/workflows/distributions.yml',
 '--source-ref','refs/tags/{TAG}','--source-digest',{COMMIT!r},'--deny-self-hosted-runners',
 '--predicate-type','https://slsa.dev/provenance/v1','--format','json','--jq',
 '.[].verificationResult.signature.certificate.sourceRepositoryIdentifier']
assert os.getuid()==0 and 'GH_TOKEN' not in os.environ
root=Path(args[2]).parent
assert root.stat().st_mode&0o777==0o700 and root.stat().st_uid==0
assert Path(args[2]).name=={NAME!r}
assert (root/{BUNDLE!r}).read_bytes()==b'fixture-provenance'
if hashlib.sha256(Path(args[2]).read_bytes()).hexdigest() not in {set(hashlib.sha256(x).hexdigest() for x in (candidate,wrong_name,wrong_stamp,wrong_arch,*invalid_layouts))!r}:sys.exit(1)
print({REPO!r})
""")
    curl.chmod(0o755)
    gh.chmod(0o755)
    # A genuine private dpkg database, writable /opt and log, and read-only
    # everything else. Neither test stub is a product escape hatch.
    db = work / "db"
    db.mkdir()
    (db / "status").write_text("")
    opt = work / "opt"
    opt.mkdir(mode=0o755)
    opt.chmod(0o755)
    logs = work / "logs"
    logs.mkdir()
    scratch=work/"scratch"
    scratch.mkdir()
    scratch.chmod(0o1777)
    usr=work/"usr"
    usr.mkdir(mode=0o755)
    usr.chmod(0o755)
    usrbin=usr/"bin"
    usrbin.mkdir(mode=0o755)
    usrbin.chmod(0o755)
    share=usr/"share"
    share.mkdir(mode=0o755)
    share.chmod(0o755)
    # Read-only real tools and libraries, but private root-owned shared
    # destination directories. Host root maps to nobody inside this
    # namespace, so bind the package-owned ancestors explicitly.
    for tool in Path("/usr/bin").iterdir():
        if tool.name not in ("hemato-browser","hemato-headless","curl","gh"):
            (usrbin/tool.name).symlink_to("/tmp/real-usr/bin/"+tool.name)
    for entry in Path("/usr/share").iterdir():
        if entry.name!="applications":
            (share/entry.name).symlink_to("/tmp/real-usr/share/"+entry.name)
    shutil.copy2(curl,usrbin/"curl")
    shutil.copy2(gh,usrbin/"gh")
    applications=share/"applications"
    applications.mkdir(mode=0o755)
    applications.chmod(0o755)
    bwrap = ["bwrap", "--unshare-user", "--uid", "0", "--gid", "0",
             "--unshare-net", "--die-with-parent", "--ro-bind", "/", "/",
             "--dev", "/dev", "--proc", "/proc", "--bind", str(scratch), "/tmp",
             "--bind", str(db), "/var/lib/dpkg", "--bind", str(opt), "/opt",
             "--bind", str(logs), "/var/log", "--ro-bind", "/usr", "/tmp/real-usr",
             "--bind", str(usr), "/usr"]
    for name in ("lib", "lib64", "libexec", "sbin", "local"):
        if Path("/usr",name).exists():
            (usr/name).mkdir(mode=0o755)
            bwrap += ["--ro-bind", "/usr/"+name, "/usr/"+name]
    bwrap += ["--ro-bind", str(old_file), "/tmp/old.deb"]
    # The updater path may itself be under /tmp, which our isolated tmpfs
    # masks; bind the binary explicitly.
    bwrap += ["--ro-bind", str(UPDATER), "/tmp/hemato-updater"]
    env = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LANG": "C", "HOME": "/tmp"}

    def run(args, data=None):
        return subprocess.run(bwrap + ["--"] + args, input=data, capture_output=True,
                              env=env, timeout=80)

    first = run(["/usr/bin/dpkg", "--install", "/tmp/old.deb"])
    assert first.returncode == 0, (first.stdout, first.stderr)
    stamp = opt / "hemato-browser/INSTALLER_VERSION"
    assert stamp.read_text() == "v0.1.0-alpha.1\n"
    # Existing writable or symlinked package destinations fail before input.
    existing=opt/"hemato-browser/examples"
    existing.chmod(0o777)
    assert run(["/opt/hemato-browser/bin/hemato-updater","--install-deb-stdin"],frame(candidate)).returncode!=0
    existing.chmod(0o755)
    existing.rename(existing.with_name("examples-old"))
    existing.symlink_to("/tmp")
    assert run(["/opt/hemato-browser/bin/hemato-updater","--install-deb-stdin"],frame(candidate)).returncode!=0
    existing.unlink()
    existing.with_name("examples-old").rename(existing)
    # A stalled stream must be bounded before any package operation.
    started=time.monotonic()
    with subprocess.Popen(bwrap+["--","/opt/hemato-browser/bin/hemato-updater","--install-deb-stdin"],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env) as stalled:
        try:
            assert stalled.wait(timeout=40)==12
            assert 25 <= time.monotonic()-started < 40
        finally:
            if stalled.poll() is None:
                stalled.kill()
                stalled.wait()
    assert stamp.read_text()=="v0.1.0-alpha.1\n"
    # A missing sticky bit or noncanonical optional verifier cannot
    # authorize a root transaction, even when supplied a good frame.
    scratch.chmod(0o0777)
    assert run(["/opt/hemato-browser/bin/hemato-updater","--install-deb-stdin"],frame(candidate)).returncode!=0
    scratch.chmod(0o1777)
    ghcopy=usrbin/"gh"
    ghcopy.rename(usrbin/"gh-real")
    ghcopy.symlink_to("gh-real")
    assert run(["/opt/hemato-browser/bin/hemato-updater","--install-deb-stdin"],frame(candidate)).returncode!=0
    ghcopy.unlink()
    (usrbin/"gh-real").rename(ghcopy)
    assert stamp.read_text()=="v0.1.0-alpha.1\n"
    for bad in [
        b"bad", frame(candidate, digest="0" * 64),
        frame(candidate + b"tampered"), frame(wrong_name), frame(wrong_stamp),
        frame(wrong_arch), frame(candidate, tag="v0.1.0-alpha.1"),
        frame(candidate, commit="c"*40), frame(candidate, bundle=b"invalid"),
        *(frame(data) for data in invalid_layouts),
    ]:
        outcome = run(["/opt/hemato-browser/bin/hemato-updater", "--install-deb-stdin"], bad)
        assert outcome.returncode != 0, (outcome.returncode, outcome.stdout, outcome.stderr)
        assert stamp.read_text() == "v0.1.0-alpha.1\n"
        assert not list(scratch.glob("hemato-deb.*"))
    result = run(["/opt/hemato-browser/bin/hemato-updater", "--install-deb-stdin"], frame(candidate))
    assert result.returncode == 0, (result.returncode, result.stdout, result.stderr)
    assert stamp.read_text() == TAG + "\n"
    assert not list(scratch.glob("hemato-deb.*"))
    query = run(["/usr/bin/dpkg-query", "-W", "-f=${Version}", "hemato-browser:amd64"])
    assert query.stdout == b"0.1.0~alpha.2", query
    replay = run(["/opt/hemato-browser/bin/hemato-updater", "--install-deb-stdin"], frame(candidate))
    assert replay.returncode != 0 and stamp.read_text() == TAG + "\n"
    print("ok - real isolated dpkg upgrade from private owner-checked bytes; malformed, tampered, wrong identity/stamp/arch, arbitrary paths, scripts, symlinks, writable files, downgrade and replay rejected")
