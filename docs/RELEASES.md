# Bloodium / HematoBrowser pre-alpha distributions

These are experimental test packages, not production browsers. Do not use them
for untrusted web pages, accounts, passwords or personal browsing. No audited TLS, full web standards or production sandbox
assurance. In addition to trusted local fixtures and loopback HTTP, Linux
supports opt-in static public HTTPS through a dedicated worker with remote
scripting disabled and a 64 KiB HTML cap. This is not general web browsing.

| Archive | Platform | Included |
| --- | --- | --- |
| `hemato-browser-linux-x86_64.tar.gz` | Linux x86-64, X11/XWayland | Native GUI laboratory, headless engine, render/broker/network, trusted BEF preview, embed CLI and extension test executables, examples |
| `hemato-browser-linux-x86_64.deb` | Compatible glibc-based Debian/Ubuntu/Pop!_OS x86-64 | System package, desktop launcher and CLI, managed by APT/dpkg |
| `hemato-browser-linux-x86_64.rpm` | Compatible glibc-based RPM distributions x86-64 | System package, desktop launcher and CLI, managed by DNF/RPM |
| `hemato-browser-linux-x86_64.bin` | Compatible glibc-based Linux x86-64 | Per-user portable installer; no root or package-manager changes |
| `hemato-browser-windows-x86_64-headless.zip` | Windows 10/11 x86-64 | Native headless engine CLI and examples only. No GUI, seccomp, extension lab, or browser security boundary on Windows. |
| `hemato-browser-windows-x86_64-preview.zip` | Windows 10/11 x86-64 | Separate opt-in native Win32 trusted static preview; fixed built-in fixture only, no public browser or Windows sandbox. |
| `hemato-browser-windows-x86_64-headless.msi` | Windows x86-64 | Headless CLI only, system-managed Windows Installer package |
| `hemato-browser-windows-x86_64-headless.exe` | Windows x86-64 | Offline graphical **installer** for the same headless MSI (not a graphical browser) |

## Installers

The installer pipeline starts after the standalone alpha.5 archives and is
separate from those release assets. When a release includes installers, use
the format for your OS. Do not mix package managers or install both Windows
formats as separate applications. The prerelease installers are unsigned;
verify the accompanying SHA-256, understand the provenance limitation, and
only run a release you trust.

**Linux DEB / RPM** (requires administrator approval for system installation):

```sh
sha256sum -c hemato-browser-linux-x86_64.deb.sha256
sudo apt install ./hemato-browser-linux-x86_64.deb
# Or, on compatible RPM distributions:
sha256sum -c hemato-browser-linux-x86_64.rpm.sha256
sudo dnf install ./hemato-browser-linux-x86_64.rpm
```

Launch **Bloodium (Laboratory)** from the desktop menu or run `hemato-browser`
from a terminal. This opens the bounded responsive static HTTPS laboratory;
do not enter credentials. `hemato-headless --help` runs the CLI. Installed
payload: `/opt/hemato-browser`; the opt-in trusted BEF example is
`/opt/hemato-browser/run-embedded-demo.sh`. The desktop launcher remains
the separate static HTTPS laboratory. Remove through
`sudo apt remove hemato-browser` or `sudo dnf remove hemato-browser`.
DEB dependency metadata derives the minimum glibc symbol/loader ABI from
the compiled executables; RPM uses native ELF dependency generation. These
are glibc, X11/XWayland, x86-64 packages, not a universal guarantee for every
distribution (Alpine/musl and ARM are not supported). Native CI covers Ubuntu
24.04; RPM package extraction and dependency checks do not establish
Fedora/RHEL/openSUSE installation interoperability.

**Linux portable BIN:** user-local installation to a new directory, no sudo.

```sh
sha256sum -c hemato-browser-linux-x86_64.bin.sha256
chmod +x hemato-browser-linux-x86_64.bin
./hemato-browser-linux-x86_64.bin --install-dir "$HOME/.local/share/hemato-browser"
"$HOME/.local/share/hemato-browser/run-browser.sh"
```

The BIN checks its embedded payload hash, rejects existing destinations
and never overwrites a previous installation. It requires system glibc
and libX11. It does not change PATH, register desktop entries, or add a
system package. To uninstall, delete only the installed directory after
preserving anything you have placed there.

**Windows native preview ZIP:** extract independently and run `hemato-windows-preview.exe --trusted-demo` from PowerShell. See [Windows preview safeguards](WINDOWS_PREVIEW.md). The UI preview is not part of either headless installer.

**Windows headless EXE / MSI:** double-click one of the two verified installers.
The EXE is an offline WiX Burn bootstrapper carrying the exact MSI, not a
second implementation. MSI exposes normal Windows Installer management;
there is no browser GUI, file association, PATH modification, remote
updates, user account, or sandbox. The installer requires administrator
approval and writes to `C:\Program Files\Bloodium Headless Laboratory`.
In PowerShell after installation:

```powershell
$root = Join-Path $env:ProgramFiles 'Bloodium Headless Laboratory'
& "$root/hemato-headless.exe" --dump-dom "$root/examples/hello.html"
& "$root/hemato-headless.exe" --no-js --screenshot preview.png "$root/examples/hello.html"
```

Uninstall using Windows Settings > Installed apps. WiX product and bundle
upgrade identities are fixed to their respective families; MSI's numeric
version preserves alpha order. An older installer is not the update path.

**Update policy:** see [distribution and update architecture](UPDATES.md).
New managed per-user Linux BIN installations can opt in to authenticated
portable activation on the next launch, with provenance validation, private
staging and explicit rollback. Historical unsigned releases, old/unmanaged
archives, DEB/RPM and Windows cannot automatically install updates.

## Portable archives

Extract the archive into a directory you own. Linux requires a compatible
system C runtime and `libX11.so.6`; no root privileges are necessary for use.
On Linux run `./run-demo.sh` for the registered local interactive fixture.
Run `./run-embedded-demo.sh` for the independent BEF native preview of trusted,
static local HTML (no remote content, scripts, credential input or browser
navigation); the bundled example demonstrates resize, scroll and blocked links.
The BEF mode and CLI demonstration are Linux-only in this distribution.
For the static public HTTPS laboratory (no credentials or remote scripts):

```sh
./bin/hemato-browser --experimental-web-ui "$PWD/bin/hemato-session-renderer" "$PWD/bin/hemato-network"
```

For the command-line engine:

```sh
./bin/hemato-headless --dump-dom examples/hello.html
./bin/hemato-headless --no-js --screenshot preview.png examples/hello.html
```

On Windows use PowerShell in the extracted directory:

```powershell
.\hemato-headless.exe --dump-dom examples\hello.html
.\hemato-headless.exe --no-js --screenshot preview.png examples\hello.html
```

The Python test harness is not included or needed to launch the binaries.
`SOURCE_COMMIT` identifies the source revision. Verify downloaded archives
against their `.sha256` files before extraction (`sha256sum -c` on Linux;
`Get-FileHash -Algorithm SHA256` on Windows). SHA-256 checks for corruption;
it is not a code-signing certificate. Tagged Linux archive/BIN publication
uses GitHub/Sigstore build provenance; other packages remain unsigned and
independent security review remains a release gate.

## Build/distribution pipeline

The workflow pins Blood v0.0.28 and the exact upstream toolchain archive
hashes, builds from source on Linux and Windows, and runs the appropriate
native regression suite before generating installers from those same
checksummed archives. The Linux engine gate includes the pinned BEF
standalone fleet, explicit suspend/resume and metadata snapshot regressions
(fair polling, view identity, fault isolation, restoration, inventory and
child cleanup). The native host has separate one-view and two-tab trusted-local
previews with explicit background sleep and selection-driven restoration;
it does not automatically suspend tabs or consume the new inventory API. Linux CI inspects/extracts DEB/RPM, launches the
installed-path CLI and GUI, and checks the portable install/corruption
policy. Windows CI uses WiX 3.14.1 to build an MSI and an offline EXE
containing it, then exercises actual installation, CLI and uninstall from
each entry point on a disposable Windows runner. Installer SHA-256 files
and archives are published together only if all mandatory gates pass.
Branch CI uses a non-release version (v0.1.0-alpha.0); only tagged jobs
can publish release versioned assets.
A `v0.*` tag may publish a pre-release only after **both** platform jobs pass.
Normal branch pushes never create public GitHub releases. Use prerelease tags
only on source revisions approved for this laboratory distribution.

For local reproducibility use `bash scripts/release-linux.sh dist` (requires
xvfb, libX11 development files and Python), or `pwsh -File scripts/release-windows.ps1 -OutDir dist`
(native Windows with MSVC SDK, Clang/LLD and Python). `RELEASE_GUI_TESTS=0` is
only for local Linux packaging inspection; it is never set in release CI.
The checked-in historical executable is not used.

To reproduce installer generation after the archive build:

```sh
# Requires rpm/rpmbuild, cpio, dpkg-deb, readelf, desktop-file-validate.
bash scripts/package-linux-installers.sh dist v0.1.0-alpha.0
VALIDATE_INSTALLER_GUI=1 bash tests/linux_installer_integration.sh dist v0.1.0-alpha.0
```

```powershell
# Native Windows, WiX 3.14.1 toolchain. Test only on a disposable runner.
pwsh -File scripts/package-windows-installers.ps1 -OutDir dist -Version v0.1.0-alpha.0
pwsh -File tests/windows_installer_integration.ps1 -OutDir dist
```

The packaging scripts assert the archive's SHA-256 and `SOURCE_COMMIT`
match the current checkout. All installers retain this provenance and
add `INSTALLER_VERSION`. The MSI version maps SemVer to a numeric build
of `PATCH * 1000 + N` for alpha.N (N <= 998), or `PATCH * 1000 + 999` for
stable; out-of-range versions are rejected rather than wrapped.

## Independent engine provenance

New distributions after the repository split record both `SOURCE_COMMIT` (HematoBrowser) and `SOURCE_BLOODIUM_COMMIT` (the exact gitlink revision). The CI checkout initializes the pinned submodule and validates its layout and package list before building. Prior tags and distributions are unchanged.


The experimental Linux HTTPS GUI supports process-local favorites: Ctrl+D / Save toggles the committed page, Ctrl+Shift+B / List opens the eight-entry list, Up/Down and Enter or a click selects an entry, Escape dismisses. Favorites are not persisted or synced. The release GUI gate includes native bookmark regression coverage.


The Linux trusted-local BEF host uses the pinned multi-view API with an application-scoped view issuer; it remains a single-window preview. The packaged engine's two-view regression suite checks independent renderer ownership and wrong-view token refusal. The pin also carries flex column alignment improvements.


The Linux experimental HTTPS GUI offers per-tab history (Ctrl+H or List → History). It uses only existing committed navigation entries and jumps to their index without creating a new history branch. History remains memory-only, and the release GUI gate exercises the native picker.


The current engine pin includes soft-wrap inter-word text justification and cooperative trusted-local BEF candidate loading. The Linux package runs the upstream pending-load regression suite; the native product preview now uses cooperative reload for trusted local fixtures. At that pin, initial startup and individual input dispatch remained synchronous. Neither complete CSS Text parity nor general asynchronous BEF product navigation was claimed.


The native trusted-local BEF preview supports Ctrl+R cooperative reload and Escape cancellation. The prior verified document remains interactive while a replacement candidate polls, and a failed or cancelled candidate cannot replace it. Close reaps all owned renderer processes. The existing native GUI regression exercises actual child lifetimes, pending-input behavior, timeout and recovery.


The next engine pin adds inherited and signed CSS word spacing plus cooperative BEF input dispatch. The Linux release gate includes the upstream input lifecycle test. At that pin HematoBrowser retained synchronous individual input dispatch and cooperative trusted-local reload.


The native trusted-local BEF preview now schedules cooperative click, scroll and resize when no fixture replacement is pending. It holds the prior validated pixels, coalesces resize/wheel intent, refuses busy positional clicks rather than replaying them, and retires uncertain renderer input on Escape. Ctrl+R explicitly recovers; during replacement, old-document input falls back to bounded synchronous dispatch. Native integration tests enforce exact request order/epochs, previous-pixel retention, cancellation and close cleanup.


The next Bloodium pin adds independent final/forced-line CSS alignment and interleaved same-view cooperative old-input/candidate loading. The Linux distribution validates the engine's superseded-input and renderer-ownership lifecycle. The native host still uses its established cooperative idle-input and reload scheduler with synchronous old-document input during replacement; interleaved product scheduling is intentionally deferred.


Native trusted-local BEF now polls old input and replacement concurrently in the X11 loop. Ctrl+R can begin a candidate while old input is pending; Escape cancels candidate first, Shift+Escape cancels old input independently. A winning candidate consumes the superseded-input notification and discards old queued wheel intents; invalid or cancelled operations leave the other transport independent. Startup remains synchronous and fail-closed. The release GUI gate checks both frame orders, independent failures/cancellation, fresh token input and child reaping.


### Trusted-local fleet preview

Linux now includes a separate `--embedded-local-tabs` mode in the existing
browser executable. It opens two real independently owned BEF views of the
explicit stdin fixture, supports tab selection, per-view scroll, idle reload
and close/reopen, and keeps pending work isolated. See the README for the
command and limitations. No changes to public HTTPS privilege or updater.


### Explicit background sleep in the trusted-local fleet preview

The Linux two-tab BEF preview now offers `Sleep other` / Ctrl+Shift+S to
retire an idle background renderer. Selecting the sleeping tab restores the
same view identity with a fresh validated generation and restored viewport
and scroll. Cached pixels are never interactive while sleeping/restoring;
failed or cancelled restore can be retried. No automatic tab suspension,
public-web permission change or Windows fleet UI.


### Dynamic trusted-local BEF fleet navigation

The Linux native fleet preview starts with two views and permits up to four
allocated, independently owned slots. Ctrl+T/+ opens, Ctrl+Tab and Ctrl+1–4
select, Ctrl+W or header x closes; reused slots receive fresh identities.
The named Sleep tab N control targets the next inactive slot, refusing busy
views and retaining suspended slots until explicitly closed. This remains
a trusted-local static fixture preview, not general public-web browser tabs.


### Standalone object geometry and worker-admission API

The exact Bloodium pin includes bounded CSS object-fit/object-position
geometry for explicitly sized decoded images and an optional per-call BEF
worker-budget admission API. Native fixtures cover image geometry and
non-destructive budget denial, cancellation and restoration. The host still
uses its existing four logical slots and does not claim configurable worker
admission, automatic eviction, full CSS conformance or production browsing.


### Concrete grid geometry and guarded embedded lifecycle

The pinned engine includes bounded fixed and percentage grid columns, mixed
tracks and percentage gaps; the release gate checks 31 native pixel samples.
Optional guarded BEF load/resume starts reject stale and cross-view tokens
before worker admission; the native fixture validates both denial and cleanup.
The host retains existing load/resume policy and does not yet adopt the optional
guards. This is not full CSS Grid or production browsing compatibility.


### Named CSS Grid positions and observation-guarded disposal

Pins bounded rectangular named grid areas and single-name placement alongside
the existing concrete tracks. Native verification covers 22 pixel geometry
samples. The optional BEF metadata-guarded suspend/close API refuses stale,
cross-view and busy observations without mutation and reaps only the named
view on success. The host continues using existing cooperative lifecycle
policy; these additive APIs do not grant additional browser permissions.


### Typed local navigation notices and trusted click dispatch

Pins optional exact-frame Home/Demo/Blocked notices and bounded trusted-local
document/element capture, target and bubble click phases. The native Linux
release gate checks notice isolation and three observable click paint states.
The guarded four-slot host keeps its existing admission and lifecycle policy
and does not yet consume navigation notices. No arbitrary destination, new
script authority or remote JavaScript is enabled.


### Trusted static bundles and initial DOM readiness

Pins optional bounded in-memory resource bundles for trusted static BEF load
/ resume and initial readiness/Window listener dispatch in the separate
trusted classic-script laboratory. Native bundle validation and six readiness
pixel samples are gated. The host still supplies plain trusted HTML and does
not adopt bundle APIs; public remote JavaScript remains disabled. No filesystem,
network, credential authority or full event-loop compatibility is added.


### Transactional initial viewport and virtual page tasks

Pins optional prepublication candidate viewport/scroll targets and bounded
trusted-local FIFO microtasks and one-shot virtual timers. Native target-frame
and task scheduler fixtures are gated; the host retains its existing explicit
typed local navigation and worker policy, with no new targeted-start adoption.
No wall-clock delivery, remote JavaScript, full event loop, arbitrary URLs or
new network privileges.


### Bounded region capture and trusted checkable inputs

Pins optional exact-frame compact RGBA8 region capture from host-owned pixels
and trusted-local checkbox/radio checkedness, cancellation and input/change.
Native capture and 18-pixel checkable fixtures are gated. The fleet keeps
transactional viewport and explicit local follow; it does not yet adopt region
capture. No OS screenshots, public JavaScript, keyboard/text form entry,
network submission or credential authority.
