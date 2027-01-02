#!/usr/bin/env python3
"""Exercise native archive preflight and the per-user portable launcher.

The launcher fixture's already-installed worker is a local test stub. There is
no product verifier bypass or network-derived executable in this test.
"""
import io
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

UPDATER=Path(os.environ["UPDATER"]).resolve()
LAUNCHER=Path(__file__).resolve().parent.parent/"packaging/linux/run-browser.sh"
TAG="v0.1.0-alpha.2"
COMMIT="a"*40
ENGINE="b"*40
ROOT="hemato-browser-linux-x86_64"
required={
    "INSTALLER_VERSION": (TAG+"\n").encode(),
    "SOURCE_COMMIT": (COMMIT+"\n").encode(),
    "SOURCE_BLOODIUM_COMMIT": (ENGINE+"\n").encode(),
    "run-browser.sh": b"#!/bin/sh\nexit 0\n",
    **{"bin/"+name:b"fixture" for name in [
        "hemato-browser","hemato-headless","hemato-session-renderer","hemato-network","hemato-updater"]},
    "examples/hello.html": b"<h1>fixture</h1>",
}

def tar_fixture(path, payload=None, extra=None):
    with tarfile.open(path,"w:gz",format=tarfile.GNU_FORMAT) as tf:
        for name,content in (required if payload is None else payload).items():
            info=tarfile.TarInfo(ROOT+"/"+name)
            info.size=len(content)
            info.mode=0o700 if name.startswith("bin/") or name.endswith(".sh") else 0o600
            tf.addfile(info,io.BytesIO(content))
        if extra:
            for info,content in extra:
                tf.addfile(info,io.BytesIO(content) if content is not None else None)

def inspect(path,ok):
    p=subprocess.run([UPDATER,"--inspect-tar",path,TAG,COMMIT],capture_output=True,timeout=25)
    assert (p.returncode==0)==ok,(p.returncode,p.stderr)

def file_info(name,content=b"bad",mode=0o600):
    info=tarfile.TarInfo(name);info.size=len(content);info.mode=mode
    return info,content

def special(name,kind,link=""):
    info=tarfile.TarInfo(name);info.type=kind;info.linkname=link
    return info,None

with tempfile.TemporaryDirectory(prefix="hemato-updater-") as tmp:
    work=Path(tmp)
    fixture=work/"good.tar.gz"
    tar_fixture(fixture);inspect(fixture,True)
    for name,payload,extras in [
        ("wrong-tag",dict(required,INSTALLER_VERSION=b"v0.1.0-alpha.1\n"),None),
        ("wrong-commit",dict(required,SOURCE_COMMIT=b"c"*40+b"\n"),None),
        ("traversal",None,[file_info(ROOT+"/../escape")]),
        ("absolute",None,[file_info("/etc/escape")]),
        ("duplicate",None,[file_info(ROOT+"/bin/hemato-browser")]),
        ("ancestor",None,[file_info(ROOT+"/bin")]),
        ("symlink",None,[special(ROOT+"/pwn",tarfile.SYMTYPE,"/tmp")]),
        ("hardlink",None,[special(ROOT+"/link",tarfile.LNKTYPE,ROOT+"/bin/hemato-browser")]),
        ("fifo",None,[special(ROOT+"/fifo",tarfile.FIFOTYPE)]),
        ("setuid",None,[file_info(ROOT+"/x",mode=0o4755)]),
        ("pax",None,[special(ROOT+"/pax",tarfile.XHDTYPE)]),
        ("too-many",None,[file_info(ROOT+f"/f{i}") for i in range(256)]),
    ]:
        path=work/(name+".tar.gz")
        tar_fixture(path,payload,extras);inspect(path,False)
    stage=work/"stage";stage.mkdir(mode=0o700);(stage/"keep").write_text("existing")
    result=subprocess.run([UPDATER,"--stage",TAG,stage],capture_output=True,timeout=5)
    assert result.returncode!=0 and (stage/"keep").read_text()=="existing"
    print("ok - native preflight validates exact metadata and rejects traversal, links, duplicate paths, special modes and archive quotas before extraction")

    def setup_root(path,managed=True):
        path.mkdir(mode=0o700)
        shutil.copy(LAUNCHER,path/"run-browser.sh")
        (path/"run-browser.sh").chmod(0o700)
        (path/"INSTALLER_VERSION").write_text("v0.1.0-alpha.1\n")
        (path/"bin").mkdir()
        if managed: (path/"PORTABLE_MANAGED").write_text("hemato-portable-v1\n")
        browser=path/"bin/hemato-browser"
        browser.write_text('#!/bin/sh\nprintf "launched %s\\n" "$HEMATO_INSTALLED_VERSION"\n')
        browser.chmod(0o700)
        # Already-installed fixture worker: always stage exactly the fixed
        # synthetic candidate; a real install ships the native verifier.
        worker=path/"bin/hemato-updater"
        worker.write_text(f'''#!/bin/bash
set -eu
[[ $1 == --stage ]]
if [[ $2 != v0.1.0-alpha.1 ]]; then exit 10; fi
dir="$3/{ROOT}"
/usr/bin/mkdir -p "$dir/bin"
printf '%s\\n' '{TAG}' > "$dir/INSTALLER_VERSION"
/usr/bin/cp -- "$(/usr/bin/dirname "$0")/hemato-browser" "$dir/bin/hemato-browser"
/usr/bin/cp -- "$0" "$dir/bin/hemato-updater"
printf '%s\\n' '{TAG}'
''')
        worker.chmod(0o700)

    def run(root,*args,ok=True):
        p=subprocess.run([root/"run-browser.sh",*args],capture_output=True,text=True,timeout=10,
                         env={**os.environ,"HEMATO_PORTABLE_LAUNCHER":"/invalid"})
        assert (p.returncode==0)==ok,(p.returncode,p.stdout,p.stderr)
        return p.stdout

    managed=work/"managed";setup_root(managed)
    assert "Current: base" in run(managed,"--update-status")
    assert "Auto: disabled" in run(managed,"--update-status")
    run(managed,"--enable-auto-update")
    assert "Auto: enabled" in run(managed,"--update-status")
    assert run(managed).strip()=="launched "+TAG
    assert (managed/"versions"/TAG/"bin/hemato-browser").is_file()
    assert (managed/"INSTALLER_VERSION").read_text()=="v0.1.0-alpha.1\n"
    assert (managed/".hemato-state").read_text().splitlines()==[TAG,"base",TAG]
    run(managed,"--rollback")
    assert run(managed).strip()=="launched v0.1.0-alpha.1"
    assert "Auto: disabled" in run(managed,"--update-status")
    # Previously activated version remains the anti-rollback watermark.
    assert (managed/".hemato-state").read_text().splitlines()==["base",TAG,TAG]
    run(managed,"--update-now")
    assert (managed/".hemato-state").read_text().splitlines()==["base",TAG,TAG]
    assert not list(managed.glob(".update.*"))

    for mode in ("unsigned","downgrade","cross-channel","invalid-tag"):
        root=work/mode;setup_root(root)
        worker=root/"bin/hemato-updater"
        if mode=="unsigned": worker.write_text("#!/bin/sh\nexit 11\n")
        else:
            new={"downgrade":"v0.1.0-alpha.0","cross-channel":"v0.1.0","invalid-tag":"../../pwn"}[mode]
            worker.write_text(f"#!/bin/sh\nprintf '%s\\n' '{new}'\n")
        worker.chmod(0o700)
        run(root,"--update-now",ok=False)
        assert not (root/".hemato-state").exists() and not list((root/"versions").iterdir())
        assert run(root).strip()=="launched v0.1.0-alpha.1"
    unmanaged=work/"unmanaged";setup_root(unmanaged,False)
    run(unmanaged,"--enable-auto-update",ok=False)
    assert not (unmanaged/"versions").exists()
    dangerous=work/"dangerous";setup_root(dangerous)
    outside=work/"outside";outside.mkdir()
    (dangerous/"versions").symlink_to(outside,target_is_directory=True)
    run(dangerous,"--update-now",ok=False)
    assert not list(outside.iterdir())
    print("ok - opt-in per-launch activation switches one atomic state, keeps rollback and high watermark, rejects failed/downgrade/cross-channel workers, and leaves unmanaged installs untouched")
