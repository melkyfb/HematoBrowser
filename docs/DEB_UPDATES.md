# Authenticated DEB release provenance

Tagged releases after this milestone attest the exact Linux x86-64 DEB
in the same GitHub/Sigstore bundle as the Linux TAR.GZ and BIN. The signing
job independently checks the SHA-256 companion, package name
`hemato-browser`, Debian version derived from the exact release tag,
architecture `amd64`, installed version and source revision stamps, and
the Bloodium gitlink stamp against the validated archive. It verifies
each subject using the fixed repository identity, workflow, tagged source
commit and hosted-runner policy before publishing the release.

The shared bundle filename remains unchanged for existing portable clients.
A prior release bundle that attests only TAR.GZ/BIN cannot authenticate
the DEB; checksum alone is not authentication. This provenance infrastructure
does not itself install packages. The explicit authorized DEB upgrade
boundary is described below; automatic system upgrades remain disabled.

## Explicit authenticated package-manager upgrade

The native Linux package launcher exposes Install DEB only for the installed
amd64 `hemato-browser` DEB under the fixed root-owned `/opt/hemato-browser`
location and matching dpkg database version. RPM, TAR and managed portable
BIN paths are unchanged. Clicking Update calls a bounded read-only check in
the installed native updater. It distinguishes no newer eligible release,
current running/installed version mismatch, missing update assets, unavailable
metadata, missing/untrusted or unsupported system GitHub CLI, and unavailable
fixed OS authorization executable. Install DEB appears only when these
prerequisites and the exact newest same-channel asset names are present.
Readiness is not publisher authentication; a separate Install DEB click is
required before the unprivileged worker downloads or authenticates the selected
package. No background check, install or administrator prompt is triggered by
readiness.

The worker accepts only the newest eligible same-channel release, checked
against the official repository's HTTPS metadata, exact tag commit, fixed
DEB/digest/bundle asset names, bounded single CDN redirect and download size.
It requires trusted system GitHub CLI 2.102 or newer; older or unsigned
packages fail closed. The exact DEB SHA-256, Sigstore subject, immutable
repository identity, signer workflow, source ref/commit and hosted-runner
predicate are checked. Package control identity, architecture and version,
bounded canonical GNU tar and source/engine stamps are verified. Only
ordinary generated control fields and the known dependency pattern are
accepted; Conflicts, Replaces, Provides, Breaks, Essential, Pre-Depends and
other unrelated-package directives are refused. No new maintainer scripts,
special files, unsafe symlinks or unexpected system destinations are
accepted; no package data is extracted for this preflight.

Only after unprivileged verification does the worker invoke the fixed
root-owned updater through `pkexec --disable-internal-agent`, with a
minimal fixed environment. The desktop OS authorization agent, not the
browser or any webpage, presents administrator approval. No sudo, silent
elevation or automatic DEB update. If authorization is dismissed, the native worker maps documented pkexec exit
126 to an explicit cancellation message, including a broken handoff pipe;
exit 127 means authorization unavailable or denied, not a claimed dialog
cancellation. Other verification/package-manager errors are reported distinctly
without raw process output. The existing installation remains available for
ordinary package-manager maintenance where the failed action did not begin a
package-manager transaction.

The elevated worker receives a bounded byte frame over stdin (30-second
receipt deadline), never a user-supplied filesystem path. It checks actual
installed dpkg state, current release metadata and source identity again,
checks existing destination ancestry and a root-owned sticky staging parent,
writes its own root-owned private stage, independently verifies the checksum,
publisher provenance and package data/control layout, and then invokes
fixed `/usr/bin/dpkg --refuse-downgrade --skip-same-version --install` on
that copy. The exact authenticated tag, source and engine stamps and
essential runtime layout are verified again after completion by root and the user worker.
A synthetic headless smoke runs only as the original ordinary user.
No frontend timeout interrupts the package manager after authorization;
restart the browser after successful installation. The package-manager
transaction follows normal dpkg behavior, including existing package scripts
and trusted system triggers; an unrelated package lock,
missing dependency or administrator refusal is a failure, not automatic
dependency installation or a promise of rollback.

The tests use the real native worker, real dpkg/dpkg-deb and a private
package database in an unprivileged user/mount/network namespace. The test
namespace's fixed GitHub API/verifier binaries are synthetic fixtures;
they exercise rejection, replay, cleanup, receipt timeout, and package
manager behavior without writing to the host. The first genuine DEB provenance was published in alpha24; the reviewed
native root worker independently verified that official signed artifact and
upgraded a synthetic alpha23 package to the actual alpha24 DEB using real
dpkg in a private user and mount namespace, checking exact source and engine
stamps and native smoke. Older prior-tag bundles cannot authenticate their DEB.
The actual official alpha25 package was subsequently upgraded to official
alpha26 using its own native updater and the real private dpkg database; exact
runtime files, aliases, source/engine stamps, smoke and replay rejection passed.
Actual graphical desktop polkit interaction remains unverified; neither test
installed anything into the live user system.
