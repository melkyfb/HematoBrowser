# Distribution and automatic update architecture

**Status: opt-in authenticated Linux portable activation, explicit authorized
DEB upgrades, and advisory discovery.** The native Update panel (Ctrl+Shift+U) checks the installed
channel and offers Enable auto / Disable auto when launched from a managed
per-user BIN installation. Enabling automatic updates checks on the next
launch; it never replaces the executable of a running browser. Eligible
package-managed Linux amd64 DEB installations can explicitly select Install DEB
and authorize the system package upgrade. RPM, manually extracted archives,
and Windows remain advisory/manual. There is no privileged background updater,
silent elevation or package-manager enrollment. GitHub releases are the
origin; tagged workflow releases now attach GitHub/Sigstore build provenance
for the validated Linux archive, portable BIN and DEB. SHA-256 alone is not
publisher authentication; RPM and Windows packages are not attested by this
bundle.

## Explicit authenticated DEB updates

The installed native Linux launcher must identify a real `hemato-browser`
amd64 dpkg installation under root-owned `/opt/hemato-browser`, with matching
installed version and available polkit launcher. Click **Update**, then
**Install DEB** to explicitly request the eligible newest same-channel official
release. A read-only native readiness check displays current/no newer release, missing prerequisites or unavailable metadata; the explicit install button is shown only when the eligible DEB assets and local prerequisites are present. This is not proof of authenticity until the installation verification step. This requires a trusted administrator-installed `/usr/bin/gh` version
2.102 or later and a graphical OS authorization agent. The worker verifies
exact DEB, checksum and publisher provenance before requesting system
administrator approval through the fixed `pkexec` handoff. The elevated
worker independently verifies the bounded private bytes, package layout,
installed version and source identity, then invokes fixed `dpkg` without
automatic dependency enrollment or downgrade. Restart after success. The
package manager remains responsible for transaction semantics; the portable
rollback mechanism does not apply. Older releases without DEB-specific
provenance, incompatible verifier or missing/cancelled authorization fail
closed. No silent sudo, automatic DEB activation or APT repository enrollment.

Actual native X11 readiness, explicit action and distinct cancellation/denial/
failure outcomes are tested with a private fixture. Hostile package fixtures,
a real isolated signed alpha24 install, and genuine alpha25→alpha26 official
DEB upgrade using the previous version's worker passed. Real desktop polkit
interaction remains unverified; no live user installation was performed.
See [DEB updates](DEB_UPDATES.md) for privilege and validation boundaries.

## Managed portable installation and trusted update policy

A new BIN installation creates a private user-owned root (0700), with a
managed-install marker. Existing flat archives, older BIN installations and
system package payloads do not silently enroll. Install the new BIN in a
new directory once, then either click **Update → Enable auto** in the
browser or use the launcher:

```sh
./run-browser.sh --enable-auto-update
./run-browser.sh --update-status
./run-browser.sh --update-now
./run-browser.sh --disable-auto-update
./run-browser.sh --rollback
```

The explicit opt-in is stored locally. Normal launch checks the highest
accepted version against the newest eligible GitHub release in the same
channel, preserving the prior version on network, verifier, integrity,
archive, disk, or smoke-test failure. `--update-now` is an explicit
one-shot transaction; restart the browser afterwards. Rollback selects the
previous retained local version, disables automatic updates and does not
lower the highest-version watermark.

### Trusted verification

- Use a **system-installed GitHub CLI 2.102.0 or newer** at `/usr/bin/gh`,
  from the user's independently trusted package distribution. The worker
  never downloads its own verifier, searches PATH, reads the user's
  existing GitHub CLI configuration, or requests a token. Older versions
  are refused, including the patched
  [case-sensitive ref check](https://github.com/cli/cli/security/advisories/GHSA-4mq3-hpgx-9cx8).
- The tagged release job waits on Linux and Windows build/installer tests,
  verifies the archive SHA-256 and exact `INSTALLER_VERSION` /
  `SOURCE_COMMIT`, then generates a keyless GitHub Actions build
  provenance attestation using a pinned action and OIDC. Release publishing
  verifies that bundle before exposing the archive and
  `.sigstore.json` companion. No private signing secret is introduced.
- The native worker accepts only the fixed public repository, its
  immutable ID **1519974709**, exact release workflow
  `.github/workflows/distributions.yml`, exact tag ref and resolved
  commit SHA, SLSA provenance predicate, and GitHub-hosted runner.
  GitHub CLI's built-in Sigstore trust roots authenticate the bundle;
  `--bundle` avoids account access, and a new private HOME/config/cache
  plus empty inherited environment prevent credentials/proxy leakage.
  See [GitHub verification policy](https://cli.github.com/manual/gh_attestation_verify)
  and [repository ID guidance](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/verify-attestations-offline).
- Each release asset uses an exact HTTPS GitHub download path, with at most
  one redirect to `release-assets.githubusercontent.com`, no credentials
  or proxy, bounded transfer time, 64 MiB compressed archive, 4 MiB bundle,
  and 512-byte digest. The expected checksum is parsed with the exact
  filename and the bytes hashed by system sha256sum; only then is the
  independently authenticated provenance accepted.
- A release with no bundle (including historical unsigned alphas) is
  refused for automatic installation. The checker does not backtrack to
  an older signed release or trust the bundle's own unverified claims.

### Staging and activation

The native updater exclusively stages to a fresh private user-owned
directory. After authenticating bytes, it bounds decompression to 128 MiB
and preflights the entire tar tree (256 members maximum, regular files and
directories only, no links, special files, extended records, duplicate
paths, traversal, conflicting ancestors or setuid modes). The exact
version and authenticated source commit plus a valid engine stamp and
required executables must be present. Native extraction applies restrictive
permissions and never interprets archive owners. A bounded local headless
smoke test uses only the verified bundled synthetic fixture.

The launcher holds an exclusive per-root lock, moves the verified candidate
into an immutable new version directory, then atomically replaces a single
state file containing active, previous and highest accepted version. The
original payload and previous version remain local; existing versions are
never overwritten. Failed or interrupted staging cannot change the active
pointer. Explicit rollback restores the previous local version only. This
checkpoint does not claim full power-loss durability or automatic
post-launch health recovery; the previous version is available for manual
rollback.

The trusted initial installer must be obtained and independently verified
by the user. The signing policy authenticates the accepted GitHub workflow
and repository, not protection against a compromised authorized workflow
or maintainer. Tagged release protection, workflow review and future
supply-chain audit remain necessary.

## Advisory discovery (all Linux installation formats)

- The browser-owned Update button and Ctrl+Shift+U show a native outcome
  panel and the official GitHub release page. A versioned installation
  explicitly checks its own channel (alpha or stable); no navigation or
  page data can request or configure the update worker.
- The launcher obtains the exact version from local `INSTALLER_VERSION`.
  Tagged Linux archives include this same version and launcher; installer
  assembly refuses a tag inconsistent with the archive. An unversioned
  launcher disables discovery rather than treating a compile date or
  arbitrary Git revision as a release version.
- Discovery runs the distribution's `/usr/bin/curl` directly as a bounded
  child process, with a fixed GitHub API endpoint for the newest ten
  releases, OS CA validation, HTTPS-only transport, no redirects, empty
  environment, disabled curl config and proxy, no auth, cookies or page
  input. Only a successful HTTP 200, UTF-8 response of at most 2 MiB
  within six seconds is considered. No external dependencies enter the
  renderer or Bloodium engine.
- The bounded SemVer parser uses the same version range as installer
  packaging, ignores equal/older releases, draft/mismatched channel
  releases and wrong repository URLs. It requires both the exact Linux
  x86-64 portable archive and matching SHA-256 companion. It displays
  only a validated tag and the fixed official release location. The check
  is currently synchronous with the explicit UI action; timeout is
  bounded and the existing page is preserved.
- The CLI diagnostic `hemato-browser --check-updates` uses the same
  locally supplied `HEMATO_INSTALLED_VERSION` as the launcher. Missing or
  invalid versions fail closed. No downloads, checksum comparison,
  extraction, package manager invocation or installation occur in this
  diagnostic. Manual downloads remain available at the
  [official release page](https://github.com/melkyfb/HematoBrowser/releases).
- Advisory metadata alone is never installation authorization. The
  separate managed portable and explicit DEB workers enforce the
  authenticated provenance and staging gates above. APT/DNF repository
  enrollment, RPM and Windows activation remain future work.

## Decisions

- Build all native archives and installers from the same tagged, reviewed
  source revision. A release must pass both native CI jobs and the
  corresponding installer tests. Retain the source commit and installer
  version in each payload.
- Use versioned GitHub Releases as the distribution origin:
  `melkyfb/HematoBrowser`. No downloading arbitrary repository source,
  executing scripts from main, or following a URL supplied by a web page.
- Separate the update channel (explicit opt-in alpha; stable when available),
  bounded metadata discovery, signature verification, user-visible consent
  and installer hand-off. Version comparison must be semantic, not
  lexicographic. Ignore drafts, mismatched platform/architecture and
  downgrades. An alpha cannot silently enroll itself in another channel.
- SHA-256 detects accidental corruption but a compromised release account
  can replace both artifact and digest. Establish a separately managed
  signing identity before trusting remote update metadata or executables.
  Publish signed, versioned manifests containing channel, version,
  source commit, artifact filename, length, digest, expiry and minimum
  compatible installation schema; bootstrap a pinned verification trust
  root outside the downloaded manifest. Plan key rotation/revocation,
  anti-rollback and expiry checks (e.g. TUF-style signed metadata).
- A lightweight user-scoped update agent may check the fixed origin on a
  schedule, only after opt-in, with network timeouts, file size caps,
  backoff and no page-derived inputs. No background privileged process,
  no browser-cookie access, no update when offline; notify the user and
  preserve current installation on any verification error. No telemetry.
- The engine and renderers must not invoke package managers. Keep
  discovery and hand-off in a separate, constrained host boundary.

## Platform installation

| Format | Proposed update route after signing is ready |
| --- | --- |
| DEB | Implemented explicit authenticated DEB upgrade via normal OS administrator approval and fixed dpkg; signed APT repository enrollment remains future work. |
| RPM | Signed RPM and DNF repository metadata with an explicitly installed trusted key and normal DNF upgrade. Verify support on target distributions independently. |
| Portable BIN | Implemented for new managed installations: verified archive provenance + SHA-256, private staging, native extraction and smoke test, atomic active/previous/highest state, explicit opt-in and rollback. |
| Windows MSI/EXE | Authenticode-sign MSI, bootstrapper and executable payloads. Verify publisher, signed manifest, channel and version. Hand the locally verified MSI/EXE to Windows Installer with the normal consent/UAC boundary. Use rollback and versioned stable upgrade identities, with no hidden elevation. |

Keep normal downloads available for users who disable background checks.
The current BIN continues to refuse overwriting an existing path; the
managed launcher performs authenticated updates in new version directories.
The current MSI and Burn EXE
already carry stable family upgrade identities, but code-signing, trust
bootstrap and verified automatic update hand-off remain future work.

## Gates before enabling update execution

1. Protect release tags and CI publishing, establish signing keys and a
   documented revocation/rotation policy; produce signed manifests and
   detached or platform-relevant signatures.
2. Publish signed APT/DNF metadata from immutable releases and test install,
   upgrade, removal, downgrade rejection and signature failure across
   supported distributions. Test Windows upgrade/repair/uninstall on
   actual Windows, including an unsigned/tampered publisher failure.
3. Test portable staging, atomic activation, disk-full/network-loss/power-
   loss behavior, previous version retention and rollback. Simulate
   unsigned, expired, wrong-channel, replayed and oversized manifests.
4. Audit key handling, update origin policy, privilege separation and
   supply-chain dependencies. Enable a user-facing check-for-updates
   interface first; only then consider opt-in automatic downloads and
   explicit installation, with consent rules and recovery clearly visible.

The first portable authenticity, private staging and atomic activation
gates are implemented, as is explicit DEB upgrade with authenticated private
staging and independent privileged verification. RPM, APT/DNF repository
updates and Windows activation remain future work. Historical releases without
the exact artifact's provenance and installations without a supported trusted
GitHub CLI remain ineligible for authenticated update execution.
