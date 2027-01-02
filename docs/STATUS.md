# Compatibility status — pre-alpha

Canonical requirements and gates: [technical specification v2](SPECIFICATION_V2.md) and [browser-first acceptance roadmap](BROWSER_FIRST.md).

Scope: trusted local/loopback laboratory plus explicit static public HTTPS CLI experiment; no production/untrusted browsing. This is not a standards-conformance or production-readiness report. Original specification phases P0/A are incomplete. B is partial. C/D are pending.

| Feature | Current scope | Missing or blocked |
| --- | --- | --- |
| HTML/DOM | Tolerant tokenizer, implied tags, common entities, arena IDs with generations, DOM mutations | Full WHATWG insertion modes, streaming, Encoding Standard, WPT |
| CSS | Subset of selectors, shorthands, cascade, inline styles, linked CSS, inherited custom properties, partial media queries and UA defaults | Complete CSS syntax and CSSOM, dynamic pseudo-classes, broader properties |
| Layout/paint | Blocks, inlines, wrapping, gap-aware flex and fractional grid, CPU text/background/border, bounded PNG/JPEG/WebP, direct TrueType, WOFF1 and bounded static and one-axis weight WOFF2 (including transformed glyf/loca) | Comprehensive grid, tables, floats, margin collapse, SVG, transformed hmtx, multi-axis WOFF2 and full weight selection, Unicode shaping, transforms, compositor |
| JS | AST tree-walking subset, functions, closures, arrays, DOM queries and listeners; step/depth budgets | ECMAScript grammar/semantics, bytecode, GC, real timers/jobs, Promise, modules, Test262 |
| Wasm | None | Decoder, validator, interpreter, isolated memory and tests |
| Network | HTTP/1.1 GET, strict framing, 32 KiB headers, 16 MiB decompression cap, bounded loopback worker with five-second broker deadline and same-origin redirects; experimental HTTPS CLI using pinned unaudited Blood TLS 1.3, no remote JS | HTTP/2/3, full Fetch policies and streams, kernel network isolation, deadlines in legacy direct headless mode, cookies/cache |
| Browser UI | X11/XWayland fixed 800×600 compatibility mode and opt-in bounded viewport reflow up to 1920×1200 with adaptive public chrome, separate navigation status, standard keyboard shortcuts, four bounded tabs with independent histories/snapshots, eight favorites with opt-in direct/default packaged Linux local persistence, page clicks/scroll, experimental static HTTPS with cancellable acquisition and same-origin link/resource policy; separate trusted Windows static preview | Native Wayland, Windows interactive browsing beyond a trusted static preview, general URL navigation, persistent inactive tab renderers, async renderer, full CSS responsiveness, complete hit testing |
| Security | Bounded one-shot broker/renderer IPC, trusted-lab mode, child deadline and mandatory Linux seccomp and per-process CPU/address-space/core limits with negative probes | Complete audited sandbox, Windows containment, persistent authenticated broker, origin enforcement, quotas, security policies, privacy, audited TLS |
| Release | Linux X11 and Windows headless pre-alpha artifact CI; DEB/RPM/BIN and MSI/Burn EXE installer pipeline; separately gated Windows preview ZIP | Native distribution coverage, complete Windows browser GUI, dependency/SBOM audit, signed distribution and updates |

Direct use of `bloodium.render` retains explicit script opt-in and requires trusted, bounded input; it is not a policy-enforcing API. Only explicit static HTML HTTPS CLI experiments; no real credentials until the security gates are proven. The Python integration fixture executes only against loopback and does not form part of the browser runtime.

## Verification of initial Bloodium extraction

31 December 2026, Linux x86-64 / Blood 0.0.28: clean source build of `app.headless.main`, 51 unit tests (including 3 new engine facade tests), and 24 loopback/file integration checks passed. Workspace `blood check` passed. Lint of the new engine/test files returned zero findings; existing CLI lint warnings predate the extraction. The rebuilt headless ELF declares only `libc.so.6` in DT_NEEDED (not proof of transitive source purity). GUI and Windows were not validated by this change.

## Latest implementation: IPC v1

55 unit tests, 24 headless integration checks, 21 IPC integration checks; Linux source builds of headless, broker and renderer passed. IPC lint and workspace check passed. See [protocol details and limitations](IPC_V1.md). No OS sandbox or Windows/GUI claim. The v2 PDF is an architecture baseline, not a live test report.

## Latest implementation: Linux seccomp filter

The dedicated renderer installs a closed x86-64 Linux syscall filter with no_new_privs, TSYNC and inherited FD closure before input. Tests validate kernel-level denial of file/network/fork/exec, executable mmap/mprotect, actual FD closure and continued rendering. Direct headless remains trusted-only. See [sandbox architecture and current blockers](SANDBOX_LINUX.md).


## Latest implementation: graphical laboratory preview

58 Blood unit tests, 24 headless, 21 IPC, 4 sandbox, 7 raster transport and 3 live X11/XWayland checks passed (117 total aggregated checks). Linux release builds and workspace check passed. The preview displays verified RGBA pixels from the isolated renderer; test samples a pixel from the app's own live window and verifies window-manager close. The external UI package and its failed C shim were removed. This is not a production GUI. See [desktop preview](DESKTOP_PREVIEW.md).


## Latest implementation: local navigation shell

61 Blood unit tests and 65 integration groups (24 headless, 21 IPC, 4 sandbox, 7 raster, 3 previous GUI, 6 navigation), 126 aggregated checks. The address bar allows only about:home and about:demo (trusted stdin fixture). Real mouse/key integration verifies visible result, back/forward, reload, rejection of unsupported addresses and recovery from a malformed renderer frame. The shared broker validates every fresh subprocess response before history or display changes. No arbitrary file/network URLs or interactivity inside rendered HTML yet.


## Latest implementation: persistent local document sessions

64 Blood unit tests and 76 integration groups (24 headless, 21 IPC, 4 sandbox, 7 raster, 3 previous GUI, 6 navigation, 7 session protocol/rendering, 4 persistent GUI), 140 aggregated checks. BLS1 isolates document state in a dedicated seccomp child. Clicks update JavaScript listeners and layout across messages, scroll keeps the same document state and clips raster allocation, and reload/navigation disposes of the prior child. A regression fix binds JavaScript closures to their originating program, including later scripts/events. The UI sends viewport coordinates only and validates correlated bounded RGBA frames. This is trusted local testing, not general web navigation or complete IPC/site security. See [session protocol](SESSION_PROTOCOL.md).


## Latest implementation: typed link intents and kernel resource ceilings

66 Blood unit tests plus 89 integration groups (24 headless, 21 IPC, 8 sandbox, 7 raster, 3 original GUI, 6 navigation, 7 persistent session, 4 persistent GUI, 2 link protocol, 4 link GUI, 3 policy-injection), 155 aggregated checks. Registered internal anchors navigate in a fresh child and participate in history, with preventDefault and scripts-disabled behavior verified. The broker rejects forged navigation intents on load/scroll. Both renderer modes now enforce address-space, CPU and core-dump limits before reading input. The actual kernel denies oversized memory mapping and prlimit; stricter inherited limits are preserved. No arbitrary web navigation or production security claim.


## Latest implementation: strict HTTP and isolated loopback acquisition

73 Blood unit tests plus 110 integration groups (89 previously recorded and
21 new loopback HTTP groups), 183 aggregated checks. URL utility regression also verifies UTF-8 path and percent-encoding boundaries. HTTP now rejects ambiguous
or malformed framing, truncated/extra Content-Length, invalid chunk termination,
unsupported encodings and invalid status/header syntax. Gzip and deflate cap
decoded output before allocation. Opaque URL origins are never treated as equal.
A dedicated network child is invoked by an explicit broker command with a
five-second deadline, bounded stdout, empty environment, resource ceilings and
no-new-privileges. Only the canonical literal IPv4 loopback origin and its
same-origin redirects are permitted. The synthetic cross-origin server receives
zero requests. The acquired HTML can be rendered by a separate seccomp-filtered
child, with scripts disabled by default. No GUI web navigation, TLS, or
kernel-enforced network sandbox claim. See [network lab](NETWORK_LAB.md).


## Chrome extension platform (first laboratory milestone)

76 Blood unit tests and 120 integration groups (110 previously recorded and
10 new manifest/realm groups), 196 aggregated checks. MV3 manifest parsing,
duplicate-key validation, resource path validation, requested host/API
permissions, match/exclusion patterns and simulated exact-origin grant previews
are implemented in Blood. A separate seccomp-filtered synthetic content-script
realm demonstrates isolated globals and atomic DOM snapshot commit/rollback.
No real extension is installed; no Chrome API, background worker runtime,
persistent content realm or Chrome Web Store support yet. See [MV3 compatibility
roadmap](EXTENSIONS_MV3.md). Browser design unchanged.


## Extension registry and storage backend laboratory

85 Blood unit tests and 123 integration groups (120 previously recorded plus
3 broker-registry lab groups), 208 aggregated checks. The trusted in-memory
registry accepts bounded synthetic text bundles only, validates resource
paths and references, allocates distinct local installation identities,
grants/revokes per-installation storage/origins with revision-bound principals,
and binds content tickets to the current tab/epoch/URL. Per-installation
transactional JSON storage has a 64 KiB/128-key lab quota, not Chrome's quota.
The real seccomp lab tests two same-name installs, distinct values under an
identical key, content ticket execution and revocation. No persisted profile,
actual installation, Chrome JS API bindings or background worker runtime yet.
See [extension roadmap](EXTENSIONS_MV3.md).


## Trusted extension profile persistence laboratory

87 Blood unit tests and 128 integration groups (123 previously recorded plus
5 profile lab groups), 215 aggregated checks. Strict canonical versioned
snapshots retain exact synthetic packages, monotonic installation serials and
isolated JSON settings across real executable restarts. A fresh broker instance
revalidates all records and restores no grants or old handles. A dedicated
trusted filesystem module uses bounded no-follow regular-file reads, mode-0600
atomic replacement, stable file and directory sync, with staged failure
reporting. Integration tests cover two identical names, wrong/missing profiles,
corrupted/oversized/symlinked state, injected grant fields, invalid serials and
uninstall persistence. Only disposable trusted profiles are supported; real
profile identity allocation, directory anchoring, encryption/authentication,
crash fault injection, Chrome JS bindings and background workers remain pending.
See [extension roadmap](EXTENSIONS_MV3.md).


## Native read-only Chrome API laboratory

91 Blood unit tests and 130 integration groups (128 previously recorded plus
2 native API groups), 221 aggregated checks. A document-bound trusted broker
context exposes fresh `chrome.runtime.getManifest()` objects and callback-based
`chrome.storage.local.get()` only inside a synthetic isolated extension realm.
Storage requires an explicit grant, callbacks run after script completion with
a 128-call cumulative budget, and unsupported methods roll back DOM changes.
Real seccomp integration verifies two installations, different values, deferred
callbacks, absence of Chrome APIs in pages, revocation and failure rollback.
No write API, Promise/event-loop fidelity, live broker IPC, real install,
background service worker or production profile support. See [MV3 roadmap](EXTENSIONS_MV3.md).


## Native transactional Chrome storage laboratory

96 Blood unit tests and 132 accumulated integration groups (130 previously
recorded plus 2 native transaction groups), 228 aggregated checks. A bounded
plain object literal subset enables callback-based `chrome.storage.local.set`,
`remove` and `clear` in an explicit writable synthetic realm. JSON conversion
rejects cycles, unsupported values and quota overflow; callback failures leave
both DOM and broker storage unchanged. Broker revalidates current document
ticket and storage grant before atomically replacing only the selected store.
Native seccomp tests cover read-after-write, remove/clear, different installation
values, snapshot recovery and rollback; ordinary page scripts still have no
Chrome API global. Durable profile save remains a separate trusted operation.
No real extension, production messaging, event/Promise fidelity or live IPC yet.


## Native distributions (CI gate)

The release workflow pins the verified upstream Blood v0.0.28 platform
archives and SHA-256 hashes, builds and tests Linux and Windows separately,
packages source-revision metadata and hashes, and only publishes a tagged
pre-release when both native build/test jobs succeed. Linux includes the
registered local X11/XWayland GUI and laboratories; Windows is explicitly
headless CLI only, with no GUI or renderer sandbox. Windows compatibility is
not claimed until its native CI succeeds. See [distribution instructions](RELEASES.md).


## Runtime messaging broker laboratory

101 Blood unit tests and 134 accumulated integration groups (132 previously
recorded plus two mailbox groups), 235 aggregated checks. A revision-bound,
per-installation FIFO accepts only the active content ticket with a declared
background worker. JSON and sender metadata are independently validated and
bounded; only the same installation's authorized principal can drain messages.
Navigation, closed tabs, grants, disable/uninstall and fresh profile recovery
invalidate queued data. No public JavaScript messaging API, actual background
worker or production IPC yet. All browser UI and released tags remain unchanged.
See [extension roadmap](EXTENSIONS_MV3.md).


## One-message background worker laboratory

105 Blood unit tests and 136 accumulated integration groups (134 previously
recorded plus two classic worker groups), 241 aggregated checks. A broker
dispatches one current queued message to the immutable classic background
script in a fresh DOM-less interpreter realm. Native
`chrome.runtime.onMessage.addListener` and synchronous `sendResponse` now
execute bounded JSON messages with trusted sender tab/URL. Rejected events
return no response and are consumed at most once. Verified same-installation
routing, fresh worker globals, absent page capabilities, invalid/repeated or
asynchronous responses and stale navigation. Content-side
`chrome.runtime.sendMessage`, actual service worker lifetime, storage and
live browser IPC are still pending. See [extension roadmap](EXTENSIONS_MV3.md).


## End-to-end native content messaging laboratory

111 Blood unit tests and 138 accumulated integration groups (136 previously
recorded plus two content round-trip groups), 249 aggregated checks.
`runtime.sendMessage(message, callback)` now submits bounded JSON from a
synthetic content realm to its own classic worker via the trusted broker's
single-request mailbox exchange, then resolves the exact next callback after
script completion. Nested messages and content storage transactions work.
Unexpected/replayed replies, invalid payloads, external targets, stale
tickets, worker or callback errors and occupied mailboxes fail closed;
DOM/storage stay unchanged and unrelated pending messages are preserved.
No real async worker process, concurrent routing, Promise support,
`runtime.lastError` or production extension installation yet.
See [extension roadmap](EXTENSIONS_MV3.md).

## Bounded worker lifetime laboratory

115 Blood unit tests and 139 accumulated integration groups (138 previously
recorded plus one native lifecycle group), 254 aggregated checks.
A broker-owned classic worker handle retains its globals and listener across
up to 16 events, bound to an opaque installation revision. Explicit close,
event failure, exhaustion and detected revocation discard the realm; an
expired handle cannot consume another queued message. Each event has a unique
response capability, so a retained old closure cannot answer the next event.
Native content-message transactions reuse the realm for nested messages and
dispose of it at completion or failure. Worker state is not persisted or
shared across transactions. The single-message helper remains intentionally
fresh. No asynchronous service worker scheduler, live extension IPC, Chrome
Web Store integration or production extension compatibility is claimed.

## Correlated overlapping request laboratory

119 Blood unit tests and 140 accumulated integration groups (139 previously
recorded plus one correlated request group), 259 aggregated checks.
Broker-owned handles bind outstanding requests to the originating document,
installation, profile instance and revision; queued, dispatched and completed
requests share a 16-entry cap. Out-of-order reply collection, cancellation,
stale navigation, duplicate or foreign completion and revision changes are
tested. A single-owner pump executes bounded classic worker events; real
content realms receive individual callbacks even when replies are collected in
reverse order. No background threading, automatic timeouts, live IPC or
automatic persistent content-session routing is claimed.

## Resumable content transaction laboratory

123 Blood unit tests and 141 accumulated integration groups (140 previously
recorded plus one resumable transaction group), 264 aggregated checks.
A trusted content task owns its VM, document ticket and one outstanding
correlation/callback mapping. It yields while awaiting a reply and resumes
the exact callback without a caller-supplied JavaScript ID, including nested
requests. Cancellation, worker failure or stale navigation discard the
candidate. A commit checks the trusted document identity, revision, serialized
DOM and full storage snapshot before either state changes. Conflicting
transactions fail closed instead of overwriting newer content or settings.
The native seccomp lab drives two independent pending tasks and proves
storage conflict rejection. Single-owner laboratory only: browser-wide
revision ownership, idle/deadline timers, background execution, scheduling
and live IPC remain pending.


## Browser-first: bounded public HTTPS CLI

128 Blood unit tests and 143 accumulated integration groups (141 previously
recorded plus two net-new CLI checks), 271 aggregated checks when CI verifies
all platform jobs. The headless CLI can fetch static public UTF-8 HTML via
the pinned first-party Blood HTTP/TLS 1.3 package using system trust roots,
verified names, default denial of private IPs, per-phase timeouts, 2 MiB body
cap, maximum five redirects with no downgrade, and no credentials. Remote
JavaScript remains disabled. Cleartext HTTP is restricted to explicit
same-origin loopback fixtures. No general GUI navigation, resource fetching,
audited TLS or production browsing yet. The dependency lock pins the official
Blood v0.0.28 commit and BLAKE3 hashes; CI fetches the locked packages before
offline builds. See [network laboratory](NETWORK_LAB.md).


## Browser-first: HTTPS worker and graphical navigation

130 Blood unit tests and 151 accumulated integration groups (143 previously
recorded plus four public HTTPS broker and four GUI groups), 281 aggregated
checks after CI. The explicit web laboratory mode opens public static HTML
via a distinct bounded network worker and a separate Linux seccomp renderer.
The broker validates the canonical final address and bounded JSON result;
no downgrade, credentials, page-initiated networking or scripts. The address
bar accepts HTTPS, protects the existing page on failure, and records only
the validated final URL for history/reload. Tested locally on Pop!_OS using
a synthetic worker and real example.com through the actual XWayland window.

The GUI now explicitly owns one network fetch handle, polls it in bounded
10 ms slices (or nonblocking on a busy X11 event queue), and keeps the previous
address/frame/history until a validated, successful response and renderer
frame arrive. Escape, newer navigation, or window close abort and reap the
owned worker. Deadline expiration does likewise. Segmented responses are
accepted only after EOF and successful process exit; mismatched generations
cannot commit. Local GUI tests cover stalled workers, supersession, segmented
output, expiration and close. The BLS2 static load now transfers up to 64 KiB in correlated, bounded
chunks, validates UTF-8 only after assembly, and rejects malformed or truncated
streams. Legacy BLS1 remains for small/trusted fixtures. A stopped renderer
is aborted after a bounded input write deadline. Renderer operations remain
synchronous (five seconds for write, then five seconds for response);
asynchronous rendering and larger resource streaming are next. The network worker has resource and descriptor
limits, not kernel-level network confinement. The TLS provider is unaudited.

## Browser-first: TLS and bounded response verification

The public worker sets the renderable 64 KiB body budget at the HTTP transport
entry point; the trusted headless laboratory retains its 2 MiB budget.
Committed offline fixtures exercise the actual pinned TLS service: an
authenticated successful TLS 1.3 HTTP response and five failure cases (wrong
hostname, untrusted issuer, distrusted leaf, expired and future certificate).
The actual default HTTP client also rejects test DNS answers resolving to
loopback; the production path retains system roots and real DNS, with no
trust overrides. These tests are not evidence of a complete PKI/crypto audit.
No remote JS, credentials or private browsing. See [network lab](NETWORK_LAB.md).

Post-alpha.4 layout polish: bounded Grid item alignment and row-local
measurement, with single-row preferred artwork height. See
[rendering fidelity](RENDERING_FIDELITY.md) for verified tests and limits.

Post-alpha.5 development: visual author-font priority within the existing
two-font budget, 64x96 external glyph coverage, atomic inline margin boxes
and exact-fit rounding tolerance. 218 Blood tests and local session, resize,
link and public web checks passed. See [rendering fidelity](RENDERING_FIDELITY.md).

Post-alpha.6: bounded CSS letter-spacing flows from computed style into
intrinsic/line layout and glyph placement without scaling ink. 222 Blood
tests and local session, viewport, link and font reference checks passed.

Post-alpha.6: short plain text can use bounded balanced wrapping with a
dynamic-programming line plan. 225 Blood tests and local session, viewport,
link and variable-font differential checks passed.

Post-alpha.6 Firefox reference milestone: true glyph vertical em, flex
cross-axis alignment, border-box height limits, positioned-parent padding box,
numeric shorthand weight and ch/lh/static viewport units. 231 Blood tests
passed; same-bundle Firefox reference and real renderer frames verified.

Post-alpha.6: three bounded author weight variants (400/550/700), with
nearest-weight selection and six real-font differential comparisons.
231 Blood tests and session/viewport/link checks passed.

Post-alpha.6: flex auto margins and basis, mixed auto/fr grid tracks,
anonymous text and bounded row spans. 234 Blood tests and local native
session/viewport/link/font reference checks passed; credentials render
with their labels and placeholders.

Post-alpha.6: geometry and line-height resolve after the final font size,
including inherited absolute line heights. 235 Blood tests pass, and
same-bundle Firefox/Bloodium desktop/mobile first-fold geometry is close.

Post-alpha.6: second public-page Firefox comparison (LendLoop case study),
block auto margin centering, adjacent sibling margin collapse, and 29
bounded author punctuation/symbol candidates. 237 Blood tests passed.

Post-alpha.6: bounded pseudo-element strings, directional arrow fallback,
column flex cross-axis alignment and leaf-only quarter-turn painting
with matching inverse hit testing. 242 Blood tests passed; LendLoop's
mobile flow diagram now closely matches the static Firefox reference.

Post-alpha.6: independent HTTPS IANA page validates a bounded rectangular
native table profile with shared columns and row groups. 244 tests and
session/viewport/link checks passed. Previous four reference captures
are unchanged; IANA still exposes modern CSS and Unicode gaps.

Post-alpha.6: typed CSS calc scalar products, row-reverse Flexbox,
bounded preferred-width automatic flex minimum, OKLCH and modern RGB.
249 tests and local native integrations passed; IANA content/sidebar
now align horizontally with the Firefox reference.

Post-alpha.6: unsized missing image alt text and equal-coverage upright
author font priority. 251 tests passed; fresh IANA HTTPS acquisition and
all four previous screenshots verified. Resource limits are unchanged.

Post-alpha.6: bounded larger raw TrueType acquisition, two-font aggregate
2.5 MiB, unchanged WOFF/WOFF2 caps and up to 32 source-selected simple-script
glyphs. 253 tests passed; IANA Noto and IBM Plex Mono fetched/rendered,
Russian and Greek label glyphs now visible; complex scripts remain pending.

Next development branch: same-origin inert external SVG image subset,
strict bounded XML token parser, separate transparent raster and active
construct rejection. 256 tests passed; existing six site captures are
unchanged. The legacy IANA SVG DTD is deliberately rejected.

Next development branch: bounded float-only sibling groups with
left/right placement, clear, row wrapping, intrinsic width and height.
258 tests passed; IANA header is closer to Firefox without changing
the four previous portfolio/LendLoop screenshots. Mixed text floats
remain pending.

Next development branch: bounded decorated single-word inline fragments,
horizontal margins/padding/borders and link hit boxes without inflated
line heights. 260 tests passed; IANA header link positions align with
the static Firefox reference, no prior portfolio/LendLoop regression.

Next development branch: float-only overflow containment at formatting
contexts and author-font normal line height from real metrics. 262
tests passed; IANA header and table start within 1 and 2 pixels of
Firefox respectively; previous four portfolio/LendLoop frames unchanged.

Next development branch: horizontal logical CSS sizing, normal-flow
relative offsets, empty clipping with hit-test suppression and
query-aware reference asset localization. 267 tests passed; fresh W3C
standards and example.com captures rendered, with all six prior site
viewports unchanged. CJK/punctuation fallback, SVG details and fuller
clipping remain open.

Next development branch: bounded scanline SVG compound path fills and
smooth cubic/quadratic commands. 269 tests passed; the W3C search and
account icons now render while all six prior site viewports are
byte-identical. SVG transforms, full clipping and anti-aliasing remain
open.

Next development branch: embedded fallback glyphs for Unicode
punctuation and symbols. 270 tests passed; W3C dashes render with the
correct glyphs and original Latin-1 atlas bytes remain identical.
CJK, bidi and general font fallback remain pending.

After PR #11: uniform solid rounded border painting and rounded direct
image content masks. 272 tests passed; W3C primary button rounded
correctly. Full descendant overflow clipping is still pending.

After PR #11: bounded nested overflow clipping of pixels and link
targets at the padding edge, including uniform circular corners and
sibling scope restoration. 274 tests passed; W3C avatar renders in its
circular frame. General overflow/scroll/positioned semantics remain open.

After PR #11: per-glyph proportional fallback from missing author glyphs
to the bundled regular/bold face with shared coverage and metrics.
275 tests passed; LendLoop arrows use actual fallback glyphs. General
font stacks, CJK face coverage and shaping remain pending.

Next stage: selected BMP East Asian scalars in author fonts (Han, kana,
precomposed Hangul and punctuation/forms). 276 tests passed on #12 base;
real licensed Chinese/Japanese sample rendered and all eight prior
public-site frames byte-identical. Bundled CJK fallback is pending.

Independent inline layout stage: pre-wrap/pre-line preserve forced
breaks, wrap at ordinary opportunities, and respect per-text-node
intrinsic line width. 280 tests and native session/viewport/link
passed; eight public-site frames remain byte-identical. Full CSS
Text whitespace conformance remains pending.

Next stage: on-demand trusted portable East Asian subset with 5,361
mapped scalars, embedded as a bounded compile-time asset. 277 Blood
tests passed, native session/viewport/link integrations passed; W3C
and IANA Chinese/Japanese text renders without site-supplied CJK fonts.
Four portfolio and LendLoop frames remain byte-identical. No host-font
file access or author budget changes; Hangul fallback remains pending.

After PR #14: bounded decoded-DOM glyph selection, including numeric
character references and image alternative text, with initial parsed
document reused by the session renderer. 278 Blood tests passed; native
session/viewport/link tests passed, including equal literal and
character-reference frames. All eight W3C/IANA/portfolio/LendLoop
captures are byte-identical to PR #14. Computed visibility and dynamic
font selection remain pending.


## Native scroll presentation

The Linux X11/XWayland shell uploads validated viewport pixels to a
server-side pixmap with dimensions bounded by the existing 1920×1200
viewport limit. A single XCopyArea presents the complete page region;
only uncovered window margins are filled separately. Expose/chrome
updates reuse the backing pixels instead of re-uploading the image.
Wheel input preserves its 120-pixel travel and drains queued input
into one target with at most three progressive, correlated scroll
frames. Slow renderer replies or an approaching IPC message cap reduce
the remaining animation steps; clicks, key input and viewport changes
discard pending motion. The renderer still paints a full viewport for
each committed step; tile cache, damage tracking, native touchpad
smooth-scroll events, GPU acceleration and asynchronous compositing
remain future work.

An X11 integration regression deliberately delays XPutImage after
flushing earlier drawing requests. It verifies the previous page
remains visible, the upload destination is offscreen, intermediate
document offsets are visible, reverse scrolling restores the original
position, and scrolling does not fetch the page again.


## Initial incremental vertical raster reuse

The persistent renderer keeps at most one raster for a reusable document
(maximum 1920×1200 RGBA, 9,216,000 bytes retained). Integer vertical scroll
with overlap moves existing pixel rows in-place using the standard
overlap-safe copy and paints only the exposed strip. A repeated offset
reuses the raster without repainting; a jump of at least one viewport,
a resize, or a JavaScript-driven document/layout mutation requires a
full repaint. Viewport-dependent fixed-position subtrees, inline SVG
work budgets and quarter-turn scratch layers use the existing full paint
path with no retained cache. Eligibility is evaluated once per layout,
with a bounded traversal. No IPC, CPU, memory or sandbox limit increased.

The native response still transports full validated RGBA frames. The row
count measures paint area, not presentation FPS; tile indexing, GPU
layers and asynchronous/damage-only transport remain future work.

Linux release-build local comparison against the alpha.9 renderer,
11 scroll offsets per fixture, verified 110 byte-identical RGBA frames:
two synthetic fixtures and four captured public bundle snapshots at
800×600 and 1600×900. One synthetic 1600×900 run recorded a median
IPC round trip of 59.67 ms before and 11.53 ms after; W3C's captured
1600×900 fixture recorded 15.87 ms and 7.87 ms respectively. This is
an illustrative local measurement, not a browser FPS guarantee.
The fixed/inline-SVG fallback cases may not get a speedup.

Reproduce synthetic checks with two release-build session renderers:

```sh
python3 tests/scroll_raster_benchmark.py --baseline /path/to/old-renderer --candidate /path/to/new-renderer
```

Use `--bundle /path/to/public-document.json` optionally for authorized
local snapshots (no network). CI additionally checks a continuous BLS3
scroll chain against a separate renderer forced to fully reflow.


## Fixed-position and SVG scroll damage

The scroll renderer now computes a bounded row-damage profile once per
unchanged layout. New exposure, visible fixed boxes (including descendants
and text overhang), the previous fixed pixels moved by scrolling, and the
complete visible vertical spans of inline SVGs are marked. The retained
RGBA rows are shifted once; up to eight disjoint dirty bands are painted
from the original paint order and overwrite the stale rows. A fixed
overlay or combination of damage covering the viewport, more than eight
bands, more than 128 SVG spans, unknown geometry, or quarter-turn scratch
layers uses full rendering instead. The existing resize/JavaScript
invalidation and viewport/memory/protocol bounds are unchanged.

SVG samples and clip-dependent work accounting remain in the full logical
viewport; only destination rows are translated into the dirty band. This
prevents altered path/text sample rounding and work-budget changes when
a visible SVG intersects a band. The same original layout/paint order
handles transparency, overlapping normal content, and ancestor clips.
This is software row-damage composition, not a full GPU layer compositor
or dirty-region IPC.

Native differential tests cover headers and footers, descendants beyond
their fixed parents, moving clips, full overlays, SVG text/paths,
clip-dependent SVG work limits, and both scroll directions.
Local release-build comparison against PR #19 used the benchmark's
`--sweep` option: 330 RGBA frames byte-identical across two synthetic
fixtures and four public bundle snapshots at 800×600 and 1600×900,
including deep jumps, clamping and reverse scrolling. In that run,
melky.tech's captured 1600×900 bundle had a median renderer IPC round
trip of 21.58 ms before and 9.86 ms after (33 offsets). LendLoop's
1600×900 bundle measured 12.96 ms and 8.73 ms. These are single-machine
illustrative measurements; simple pages may show little improvement
and no end-to-end frame-rate or browser-parity claim is made.

## Compact scroll damage transport

An opt-in kind-7 scroll request permits a BLS4 damage-band reply. The
broker retains one previously verified viewport, checks that the base
request, epoch, dimensions, scroll bounds and destination are correlated,
validates up to eight complete row bands and the exact payload length,
and reconstructs the full raster before presenting it. All exposed rows
must be present; malformed, stale, overlapping or incomplete patches
fail closed. Full BLS1/BLS3 replies remain the fallback, and the original
kind-3 scroll command remains unchanged. No sandbox/resource cap changed.

Reproducible release-build comparison against the same renderer using
full replies: 16 compact patches and 6 full fallbacks on a two-viewport
synthetic sequence; 29,048,080 of 43,930,172 IPC bytes saved (66.1%).
For the locally captured melky.tech public bundle, 49 patches and 17
fallbacks saved 135,080,796 of 253,441,716 bytes (53.3%); captured W3C
saved 194,232,908 bytes (76.6%). Every reconstructed frame equaled its
full-reference RGBA byte for byte, including jumps, reversal,
dimension negotiation and clamped/repeated offsets.

```sh
SESSION_RENDERER=/path/to/hemato-session-renderer python3 tests/scroll_patch_integration.py
# Optional capture already held locally; no network fetch:
SESSION_RENDERER=/path/to/hemato-session-renderer python3 tests/scroll_patch_integration.py --bundle /path/to/public-document.json
```

Native GUI regression also injects a correlated patch omitting exposed
rows and confirms old pixels remain visible and the child is reaped.
Only renderer-to-broker bytes are saved; X11 still receives complete
validated raster uploads, and a small additional bounded broker base
is retained. Savings are not a measured end-to-end FPS guarantee.


## Native address editor

The browser host now owns a bounded single-line address editor, independently of Bloodium. Ctrl+L retains and selects the committed URL (or the in-progress draft), a repeat click places the caret, Home/End and Left/Right move it, Shift extends the selection, Ctrl+A selects all, and Delete/Backspace operate at the caret or on the selection. Enter still invokes the existing local/HTTPS allowlist, and Escape and tab changes restore committed navigation state. Long addresses keep the caret inside the field, including after window resize. Existing input limits (32 local / 2048 public typed ASCII bytes), remote-script disablement and acquisition policy are unchanged; clipboard/paste, IME/Unicode editing, drag selection and accessibility APIs remain pending.

The X11 integration fixture sends native keyboard/mouse events only to its own window and checks the exact worker request, verified rendered page, rejected HTTP navigation, selection pixels and narrow-window caret. It also captures the actual selected address chrome through the X11 pixel API when `ADDRESS_SCREENSHOT` is set. No user desktop or live network is required.


## HematoBrowser as native BEF consumer

The opt-in X11 `--embedded-local-ui` entry point hosts one native Bloodium Embedded Framework session (`bloodium.embed.open`, `load_trusted`, `dispatch`, `close`). Its surface is paired with the actual displayed frame token. Only bounded clicks, wheel offsets and negotiated resize commands are dispatched. It ignores pointer input pending resize; if a validated frame cannot be allocated or a session fails, dispatch stops and the last visible frame is retained. Navigation intents are reported in the trusted host title, never opened. The session is consumed on any normal exit, including initial load or display failure. No separate network worker, browser chrome, keyboard text input or script opt-in exists in this mode.

The Linux distribution bundles a trusted local fixture and `run-embedded-demo.sh`, plus the upstream CLI embed example; native X11 tests exercise actual reflow, scroll, link refusal, child retirement and no-display exit. Existing standalone browser modes, Windows headless packaging and security boundaries are unchanged. No CEF ABI, production security or general web compatibility is claimed.


## Native bookmarks

The original browser bookmarks stage introduced a bounded list of eight canonical committed pages, shared across tabs for the lifetime of the process. Ctrl+D or Save toggles membership; the saved state is independent of the current address draft or pending HTTPS destination. Ctrl+Shift+B or List opens a browser-owned overlay with selected row, keyboard navigation, pointer selection and Escape dismissal. A selection navigates through the existing validated local/HTTPS path and tab history. That initial stage had no persistence, sync, clipboard access, remote scripts, added network permissions or changes to Bloodium; local persistence is documented in the later milestone. The native X11 suite verifies exact mock worker requests, committed frame pixels, toggling, removing, reopening across tabs, pending navigation and narrow/short viewports.


## Native Linux release discovery

The browser-owned Update control and Ctrl+Shift+U check the exact locally
installed release version against the fixed official GitHub API via a
separate bounded OS curl process. Version comparisons, channel/draft
filtering and exact repository and Linux archive/digest names limit the
advisory result. The native panel gives the validated version and official
release location for manual installation. Tagged Linux archives now
carry the installer version; matching installers preserve it.

This is explicit update discovery only, not download or execution.
No signing trust root exists yet. See [UPDATES.md](UPDATES.md) for
network and metadata bounds, unsigned-artifact limits and remaining
activation gates.
## BEF view identity and flexbox engine pin

HematoBrowser updates to the standalone Bloodium main revision containing the BEF multi-view API and CSS flex column alignment fixes. The native trusted-local preview still owns one X11 window and session, using a consumed application-scoped view issuer. Each returned frame token carries the view identity, generation and sequence; any rejected dispatch, including a wrong-view token, disables further input rather than attempting to reroute it. The release gate runs Bloodium's independent two-view integration tests to verify cross-view rejection, isolated renderer loss, load rollback and child cleanup. This is not yet a migration of the product's four tabs to persistent BEF views, nor a CEF-compatible ABI or general web embedder.

## Windows native preview

Separate Win32 preview source uses direct Blood FFI and a bounded pure-engine RGBA fixture, with independent DIB conversion regressions. The Windows CI packaging gate builds and runs an actual HWND pixel/resize/close test before publishing a separate preview ZIP. Headless installers are unchanged; this is not a Windows renderer sandbox or public browser. See [Windows preview](WINDOWS_PREVIEW.md).


## Native tab history picker

Ctrl+H or List → History opens a view of the active tab's pre-existing bounded history, newest first. There is no new URL database, cross-tab record, persistence or sync. The current marker and keyboard selection are distinct; an index-based jump restores the corresponding committed entry through the existing validated navigation path without truncating Forward history. Failed acquisition never commits the jump, and opening the picker discards drafts and cancels pending acquisition. Native tests cover keyboard/mouse, tab independence, failure retention, narrow viewports and pending cancellation.


## Bloodium inter-word justification and cooperative load pin

HematoBrowser pins standalone Bloodium main `9dd72e75476ce5d71b48a8759becbec807ab2a0d` (PRs #6 and #7). The renderer supports initial inter-word justification on soft-wrapped horizontal LTR lines with positive free width, while explicit-break, final and overlong lines remain unstretched. CSS Text parity is not claimed. The additive BEF begin/poll/cancel candidate API preserves the current committed local document and owns/reaps candidate children. The native host at that pin initially used synchronous `load_trusted` and dispatch; see the cooperative reload milestone below for its subsequent integration. Release validation includes the independently packaged pending-load regressions; history, update discovery, Windows preview and browser controls remain unchanged.


## Native cooperative trusted-local reload

The native BEF window preserves synchronous initial validation before opening, so invalid inputs and renderer startup still fail closed. Ctrl+R begins a cooperative candidate using exactly the original trusted stdin HTML. The event loop polls one bounded pipe operation, at most 10ms idle and 1ms per 16-input-event burst, continues to accept mouse/resize commands using the old displayed frame token, and ignores duplicate reloads. Escape cancels only the candidate. A malformed, timed-out or cancelled replacement retains the committed surface and renderer; successful replacement pairs the new frame token with validated pixels and coalesces viewport resize. If allocation or renderer dispatch fails, the host stops sending stale tokens; explicit reload can recover. WM close consumes the session and reaps both children. Native X11 regression checks delayed candidate input, retained pixels, resize/scroll, duplicate reload, cancellation, wrong epoch, timeout, successful swap, recovery and close cleanup. At the reload milestone, initial startup and individual input dispatch remained synchronous. See subsequent native cooperative input milestone; no hard-real-time guarantee, URL acquisition, remote scripts, credentials, persistent product BEF tabs or Windows BEF host was added.


## Bloodium inherited word spacing and cooperative input pin

The host pins standalone Bloodium main `e285a90e7a9def37a81fd70d10ac6308684bde60` containing PRs #8 and #9. Inherited CSS `word-spacing` recognizes normal and supported absolute/font-relative lengths, resolves font-relative values after font size, applies bounded signed ASCII space advances independently of letter spacing, and shares the metrics across wrapping/intrinsic width/preformatted and justified positioning. Unsupported percentages and non-ASCII word separators remain outside the subset; no complete CSS Text claim.

The engine's additive cooperative input API schedules and polls one correlated click/scroll/resize command per view, commits only validated complete frames, and retires the renderer on cancellation/failure to avoid replaying unobserved input. The release gate adds the upstream input lifecycle fixture, while at that pin the HematoBrowser native preview retained synchronous dispatch and its existing cooperative trusted-fixture reload. See subsequent host integration; no persistent BEF tabs, remote scripts, credentials or extra networking authority was introduced by the pin.


## Native cooperative trusted-local input

When no replacement is pending, the BEF native X11 window schedules one click, absolute scroll or resize with the public begin/poll dispatch API. It preserves the prior accepted offscreen surface and token until a complete response is validated. Polling advances at most one pipe operation with a 10ms idle budget and 1ms after 16 queued events. The most recent resize is coalesced separately from one bounded absolute wheel target, which accumulates relative to any in-flight scroll intent and is re-clamped to the last verified extent. Resize precedes queued scroll. Positional clicks during busy/queued geometry are dropped, never replayed against a different frame. An X11 display-server fence drains already queued click events before reaccepting positional input after presentation; this is not a hard real-time compositor guarantee.

Escape during an accepted pending input deliberately retires the renderer and discards unsent wheel intents; old pixels remain presentation-only until explicit Ctrl+R recovery. Ctrl+R during pending input is refused, not automatically replayed. Malformed/timed-out dispatch follows the existing renderer-lost behavior. At that milestone the engine disallowed concurrent cooperative input during fixture replacement, so the host retained its original bounded synchronous old-document input path. Initial startup remains synchronous and fail-closed. The new native test verifies exact request epochs/sequences and click rejection, latest resize, coalesced/reversed scroll, cancellation and cleanup. No public HTTPS scheduling, remote URL/script/credential access, new capabilities, or persistent BEF tabs are introduced.


## Bloodium final-line alignment and interleaved load/input pin

The host pins standalone Bloodium main `a98d873c357b07b3ff76f767b8d914becec2b111` including PRs #10 and #11. The renderer recognizes independent inherited `text-align-last: auto | start | end | left | right | center | justify`; final and forced-break lines use explicit alignment, soft-wrapped lines follow `text-align`, and default auto retains start-aligned final lines for justified content. The horizontal LTR subset still excludes complete CSS Text parity.

The engine now permits one cooperative old-document input and one replacement candidate in the same view. A committed replacement supersedes old input, reaps its renderer and exposes exactly one stale-frame completion which must be consumed or cancelled before a new input may start; old response/link intent cannot be published after the new generation. The Linux release gate exercises the standalone interleaving regression. At that pin HematoBrowser retained cooperative input in idle views and compatible synchronous old-document input during candidate reload; see subsequent host adoption. No product behavior, lockfile, workspace dependencies, networking privilege or remote script policy changes in this pin.


## Native same-view interleaved BEF host

The X11 trusted-local host adopts the engine's independent old-input and replacement transports without changing its public HTTPS mode. Ctrl+R begins one replacement of the exact original stdin fixture even while a correlated old input operation is pending. Each native-loop poll tick advances at most one pipe operation for each active transport, splitting the existing wait budget when both are active (5ms each on idle, 0.5ms each after a 16-event burst; singly 10ms/1ms). Existing synchronous startup, process creation/cleanup and X11 display fencing prevent any hard-real-time claim.

An old-input completion may update only the still-current view before replacement. Candidate validation first retires the old input renderer; the host consumes the exactly-once StaleFrame notification separately, clears old queued wheel and in-flight intent, commits the new correlated token and reflows the current window. The presentation fence resolves only after any no-op/reflow intents, before accepting new positional clicks. Unexpected supersession outcomes fail closed rather than displaying old pixels. An invalid or cancelled candidate leaves the pending old input and queue intact; an invalid old input marks its renderer Lost but keeps any candidate owned and able to commit. Escape prioritizes cancellation of the candidate; Shift+Escape independently targets old input. Close consumes the session and reaps both owned workers. No action replay, arbitrary URL access, remote scripts, credentials, new capability, persistent BEF tabs or general asynchronous public-browser rendering is introduced.

The native trusted gated-renderer regression verifies both completion orders, stale wheel discard, fresh-generation first click, malformed candidate and malformed old-input independence, Escape/Shift+Escape cancellation, and close cleanup. Previous real-document native reload/scroll/resize, queue and history/update tests remain part of the release gate.

## Authenticated portable update activation

Linux managed BIN installs can opt in from the native Update panel or
launcher. On the next launch the native host updater discovers the newest
same-channel release, binds the exact GitHub repository ID, release workflow,
tag and commit through verified Sigstore build provenance, checks SHA-256,
preflights and extracts a bounded private tar tree, and smoke-tests the
candidate. The launcher atomically commits one active/previous/highest state,
retains the prior version and supports explicit rollback. Historical unsigned
releases, obsolete GitHub CLI, and package-manager installs fail closed for
automatic installation. See [UPDATES.md](UPDATES.md).


## Bloodium break-spaces and bounded fleet pin

The host pins standalone Bloodium main `81b1c80797de67126c75574274492ad8190e683e`
including PRs #12 and #13. The cascade now distinguishes
`white-space:break-spaces` from `pre`, preserving ASCII whitespace
and allowing a break after each preserved separator. Leading and
trailing spaces, whitespace-only lines, forced breaks and scoped
intrinsic measurements are covered by native tests. Tab stops,
Unicode line breaking and mixed-node intrinsic sizing remain incomplete.

The additive [BEF fleet API](https://github.com/melkyfb/Bloodium/blob/81b1c80797de67126c75574274492ad8190e683e/docs/BEF_FLEET.md)
owns 1–16 trusted local views with a rotating cursor and alternating
same-view candidate/input scheduling. It advances one pending
operation per tick; view identities remain isolated, and closing a
view or the whole fleet consumes owned renderer workers. The Linux
release harness runs the upstream `embed_fleet_integration.py` suite
alongside the existing same-view regression. At that pin the native host continued
to own a single BEF Session directly; see the subsequent two-view preview. No new browser tabs,
remote browsing, scripts, credentials, networking capabilities or
Windows renderer containment are introduced.


## Native trusted-local fleet tab preview

The separate opt-in X11 `--embedded-local-tabs` entry point owns a bounded
two-view BEF Fleet, two independent validated frame tokens and backing pixmaps.
Both views consume the same explicit stdin HTML; selection, resize, click,
scroll, idle reload, per-view cancellation, close/reopen and whole-window
cleanup are host-owned. Cooperative round-robin polling advances hidden
and selected views; results route solely by the returned ViewIdentity and
each frame token is checked again before adoption. No positional input is
replayed after switching, resize, cancellation or rejection. New tab sessions
receive fresh identities; no hidden or stale frame becomes the selected
surface. For this first preview, busy wheel/clicks are dropped, and a tab
reload only starts when that tab is idle; the original single-view mode
retains its richer interleaved load/input behavior. This is not yet persistent
public-web tabs, arbitrary document navigation, CEF ABI or Windows GUI.
The native integration checks actual fixture pixels and independent scroll,
plus gated renderer input proving peer progress, scoped hidden completion,
selective process reaping and reopening a fresh worker.


## Bloodium text transformation and explicit view suspension pin

The host pins exact standalone Bloodium main
`0842c6a16d124f07bde05538e635febafba570e5` including PRs #14 and #15.
The renderer supports inherited display-only simple Latin-1 case pairs
for `text-transform: uppercase | lowercase | none`. Transformed strings
drive intrinsic widths, line layout and raster text consistently while
the original DOM remains unchanged. Locale-specific casing, full
Unicode expansions, capitalize and general CSS Text remain pending.

The additive [BEF suspension API](https://github.com/melkyfb/Bloodium/blob/0842c6a16d124f07bde05538e635febafba570e5/docs/BEF_SUSPEND.md)
explicitly parks a validated view, reaps all its workers and retains only
identity, token/generation and validated viewport/scroll metadata. Resume
requires the host to supply the trusted HTML again and publishes only a
completely restored correlated frame of a new generation. Idle suspended
views retain their fleet slot without a renderer; failed/cancelled
restoration preserves the snapshot. The Linux release gate runs the
upstream native suspend/resume regression in addition to the fleet,
input and interleaving suites.

The current two-tab X11 trusted-local host continues to poll its opened
views cooperatively and does not automatically call suspend/resume.
There is no DOM/session serialization, history or credentials
restoration, automatic tab eviction, additional network capability,
remote browsing/JavaScript support, or Windows renderer containment.
The original single-view preview, authenticated portable updater and
documented native fleet screenshot are unchanged by this pin.


## Native explicit background view suspension

The two-tab trusted-local X11 host adopts the pinned BEF suspend/resume API.
The `Sleep other` button and Ctrl+Shift+S select only the background tab
when it owns an idle, validated surface and token. Busy, inactive-but-loading,
lost, vacant and already suspended tabs are ineligible. No automatic eviction
or cancellation is added. The host checks the returned snapshot against the
view identity, exact accepted token, viewport and scroll before retaining it.
The retired renderer token is removed from dispatch; the previous pixmap is
retained only for display and never accepts input while suspended or restoring.

Selecting the sleeping header, or Ctrl+R on that selected sleeping view,
starts cooperative resume with the exact original trusted stdin HTML.
The preserved identity and strictly newer generation, saved viewport and
clamped scroll are checked before a final frame is adopted. Hidden completion
updates only its own pixmap. A changed window can then request ordinary
validated resize; no intermediate restoration frame or replayed input is
published. Escape cancels only the selected restoration and leaves its
snapshot available; failed restoration also retains the prior inert pixels.
Closing the selected or whole window consumes the view including any pending
restore worker. If closing the selected slot reveals a sleeping peer, the
peer is explicitly selected and restoration starts. The single-view preview,
public HTTPS, authenticated updater and Windows preview are unchanged.

The real X11 fixture verifies process retirement, scroll recovery, fresh
input and keyboard sleep. Named gated workers verify busy-view refusal,
peer progress during restore, no intermediate frame/input, cancellation,
malformed restore, retry and scoped completion; the upstream engine tests
continue covering saved viewport restoration, clamping and cleanup.
This is a bounded trusted-local preview, not automatic tab discarding or
persistent session/credential restoration.

## Engine pin: combined decorations and view metadata inventory

The product gitlink points to Bloodium
`5168dd061cec20bb50c5c9f9b304abe700d54bbd` including engine PRs #16 and #17.
Combined `text-decoration-line` keywords render underline, overline and
line-through together. Shorthand, longhand, variables and cascade resets
have scoped native coverage; propagation remains simplified, with no
claim of continuous whitespace decoration, skip-ink, or custom metrics.

The [BEF metadata inventory API](https://github.com/melkyfb/Bloodium/blob/5168dd061cec20bb50c5c9f9b304abe700d54bbd/docs/BEF_VIEW_SNAPSHOT.md)
copies bounded scalar observations of view identities, current/historical
frame tokens and geometry, operation stages, worker ownership and input
readiness without polling or exposing pixels, native handles or credentials.
Snapshots are not a liveness guarantee or session persistence. The Linux
release harness runs the native snapshot regression. The host continues
to use explicit background sleep and selection-driven restoration as
documented above; no automatic suspension or snapshot API adoption is
introduced by this pin. The screenshot, authenticated updater, Windows
preview and existing trusted-local restrictions remain unchanged.


## Native four-slot fleet navigation

The trusted-local X11 fleet preview now permits four allocated views, starting
with the original two. Ctrl+T and the + button open the first vacant slot;
clicking a visible empty header opens that exact slot. Ctrl+Tab and reverse
cycle skip vacancies, Ctrl+1–4 select existing numbered views, Ctrl+W closes
the selected view, and each header x closes its own occupied slot. Closing
a selected view chooses the next occupied slot (wrapping) and restores it if
asleep; closing an inactive one does not disturb the selected view. The
highest occupied slot determines the shown header span (minimum two);
extra headers compact when the window narrows, with keyboard controls
independent of clipping.

Each occupied slot retains independent ViewIdentity, token, surface, scroll,
restore metadata and pending state; closed slots are cleared and a reopened
slot receives a fresh engine identity. Render results route solely by
returned identity, with hidden and stale transport completion never allowed
to replace selected pixels. The visible sleep control now names the next
occupied inactive slot; Ctrl+Shift+S performs the same operation, refusing
busy or ineligible targets without silently sleeping another view. Sleeping
views still count against the four-slot capacity and selecting them resumes
the exact original snapshot. No automatic eviction or global process/memory
limit is claimed beyond this bounded Fleet ownership.

Actual X11 integration opens three and four real workers, refuses capacity
overflow, exercises keyboard and mouse selection, fresh identity on reuse,
independent scroll, next-target sleep/resume, narrow-window reflow and full
cleanup. Named gated workers show the fourth peer remains responsive while
the third is stalled; closing/reopening the third reaps its old worker and
cannot expose old red pixels or misroute fresh input. The original single-view
preview, public HTTPS, authenticated updater and Windows modes are unchanged.


## Bloodium object geometry and explicit worker-budget pin

The prior engine integration pinned standalone Bloodium main
`1704c62ec0435d7f606c57d6c24b953a4946fa96`, containing PRs #18 and #19.
For explicitly sized decoded image objects, the renderer implements the five
basic object-fit modes and bounded one/two-axis keyword, length and percentage
object-position. Paint applies concrete object dimensions relative to the
content box without changing surrounding layout, and clips to the box
including the existing uniform radius. The native BLS2 PNG fixture verifies
21 color/geometry samples; an optional Firefox reference exercises the same
samples. Responsive source selection, complex positioning, full intrinsic
sizing and improved resampling remain pending. No extra network/resource
authority is granted by this paint feature.

The [BEF worker-budget API](https://github.com/melkyfb/Bloodium/blob/1704c62ec0435d7f606c57d6c24b953a4946fa96/docs/BEF_WORKER_BUDGET.md)
adds explicit per-call load/resume admission against current fleet-owned
worker handles (0 through twice logical capacity), with typed InvalidBudget,
BudgetFull and existing BeginLoad outcomes. A denial consumes no generation,
retains verified frames and suspended snapshots, and never evicts another
view automatically. It is not a global process or memory ceiling.
The Linux release harness now gates both upstream native object-fit/reference
geometry and worker-budget fixtures alongside existing fleet, snapshot,
suspend, input and interleaving tests.

The native four-slot trusted-local host still uses the ordinary cooperative
load/resume APIs and logical view limit; configurable worker-budget admission
requires host policy and UI denial handling and is not adopted in this pin.
The actual four-tab screenshot, public static HTTPS restrictions,
authenticated updater and Windows preview remain unchanged.


## Bloodium concrete grid geometry and guarded document lifecycle pin

The previous host integration pinned Bloodium main `be727e315b33d91e7c9aed71ab052a4bf1c53d27`, incorporating PRs #20 and #21. Bounded fixed and percentage columns compose with auto and fractional tracks; horizontal percentage gaps resolve against the full grid content width. Explicit geometry overflow is preserved without negative fractional allocation. The native grid fixture verifies 31 color samples, with an optional test-only Firefox reference. Complex intrinsic sizing, named areas, complex minmax and cyclic vertical percentage-gap behavior are not claimed.

The optional BEF guarded replacement/resume APIs require an exact current or parked token and reject stale/cross-view or incompatible lifecycle requests before allocating an attempted generation or spawning a worker. Native guarded integration covers denial, peer continuity, cancellation and reaping. Both upstream fixtures are mandatory Linux release gates. Existing browser host mode, ordinary cooperative load/resume, four logical slots, menu/About and updater policy are unchanged; the host does not yet consume the guarded starts. No expanded network, remote code or credential authority.


## Named Grid areas and observation-guarded disposal pin

The previous host integration pinned standalone Bloodium main `10031819b1ba19de82fd34fad261fa4bea80a81e`, incorporating PRs #22 and #23. Rectangular quoted grid templates and single-name grid-area support reserved sparse positions, overlapping explicit items, empty cells and multi-row spans within the engine's 8x8 template, eight names and 24-byte name bounds. The native fixture checks 22 exact pixel samples; isolated Firefox comparison is optional and not a product dependency. Named lines, numeric area shorthand, mixed numeric overrides, full intrinsic sizing and definite row tracks remain pending.

Optional metadata-guarded suspend/close refuses incompatible, changed, cross-view and busy observations before mutating, polling or retiring any worker. Successful disposal retires only the named view; the guarded close also supports quiescent parked, lost and never-loaded views. Equality compares observable metadata, not process liveness or authentication. The native disposal and named-area suites are mandatory Linux release gates. The existing host does not adopt the optional guarded disposal API; tab capacity, browser and updater policies remain unchanged by this engine pin.


## Native host worker budget and guarded lifecycle

The trusted-local Linux X11 four-slot fleet applies the pinned BEF admission
ceiling on every renderer-starting call (default four; optional explicit
1–8), so a replacement may require a spare worker beyond its current
renderer. Distinct logical tabs and pending/current/parked worker ownership
are represented separately. Admission denial preserves accepted pixels and
input readiness and never queues, evicts or retries a peer. A parked or
never-loaded denial remains unavailable until another explicit request. The
window presents actual owned-worker count, typed admission notices and
manual sleep/close/retry guidance. Guarded reload/resume uses the exact
committed/historical frame token; guarded explicit suspension and quiescent
close compare the scoped metadata observation. Explicit busy close retains
its existing user-directed cancellation behavior; final shutdown consumes all
workers. Native fixture tests cover the default 4-worker reload refusal,
2-worker initial/restore refusal, no-eviction PID continuity, pixels,
manual retry and selective reaping. This is not a global resource/memory
limit, automatic tab sleeping, public HTTPS integration or Windows fleet UI.


## Typed local navigation notices and trusted DOM event phases pin

The previous host integration pinned standalone Bloodium main `0fff503d3e62d0789acefac19a4f328ef4a7d3ff`, incorporating PRs #24 and #25. Optional BEF typed navigation notices provide Home, Demo or Blocked for one exact, quiescent committed frame; peek is read-only, take consumes once, and stale, busy, parked or cross-view requests fail closed. No arbitrary URL is returned, no destination is automatically executed and the existing host does not yet consume the notice. Native notice regressions cover peer isolation, stale tokens, blocked destinations, lifecycle and reaping.

In the explicitly trusted local script laboratory, document/element click dispatch supports capture/target/bubble, once/passive, capture-keyed identity/removal, propagation stops, stable snapshots and immutable original ancestor paths, with registration/dispatch/nesting/path and script-budget caps. Native persistent click fixtures and the optional isolated Firefox reference compare three paint states. The Linux release gate runs both new upstream suites. The four-slot host continues using default-four optional 1–8 worker-handle admission and scoped lifecycle guards; public HTTPS remains static with remote JavaScript disabled. This is not general DOM, ECMAScript or public-web compatibility.


## Trusted static bundles and initial DOM readiness pin

The previous host integration pinned standalone Bloodium main `3c0d5a432593153f33274feede29347eb2e0946a`, incorporating PRs #26 and #27. Optional BEF LocalBundle accepts bounded in-memory HTML, CSS, supported images and fonts with canonical relative literal resource keys. Cooperative bundle load/resume and fleet worker admission validate envelopes before spawn; malformed bundles consume no attempted generation. No path resolution, filesystem or network acquisition, remote href or JavaScript authority is added. The resource-bearing local mode remains static, and the existing host still uses its plain trusted HTML APIs. Native bundle fixtures cover CSS/PNG geometry, resize, scroll, parked restoration, peer continuity, malformed envelopes and reaping.

Trusted-local classic scripts now observe loading before the list completes, interactive through readystatechange/DOMContentLoaded, and complete through readystatechange, Window load and initial non-restored pageshow, with bounded stable Window listener registration/dispatch and no late replay. Injected content realms start complete without fabricated load. Native headless and persistent input plus optional isolated Firefox reference match six interior paint samples; the script-disabled path remains static. These two upstream fixtures are mandatory Linux release gates. Streaming, asynchronous/deferred resource loading, full event loop, unload and BFCache are not implemented; public HTTPS remains static. The native DEB readiness/authorization flow and guarded worker UI are unchanged by this pin.


## Typed local host navigation

The native single trusted-local view displays Home/Demo/Blocked without
following. The four-slot trusted-local fleet peeks the exact current
quiescent frame notice through BEF and shows a typed header/title. Ctrl+Enter
is the only explicit host follow gesture, after the frame input fence; it
can replace only the selected view using caller-supplied Home HTML or the
fixed static host Demo document through guarded replacement and worker
budget admission. Blocked/foreign/stale/busy/parked notices cannot become
commands. The committed source is per-tab and changes only after accepted
replacement pixels; reload and explicit suspension/restore use that source.
Denied budget keeps the exact notice available for explicit retry; cancellation
and failed replacement retain the prior source. Native X11 tests use actual
renderers, header/title intents, selected peer switches, pixel and PID checks,
local navigation, budget, cancellation/failure and scroll/park/restore. No
URL resolution, arbitrary path, resource acquisition, remote script or
public-web behavior is enabled. The trusted resource-bundle API remains an
independent host integration opportunity.


## Transactional target viewport and virtual page task scheduler pin

The previous host integration pinned standalone Bloodium main `9db142bd664e35cf56f5c731ecfba343362c7c96`, incorporating PRs #28 and #29. Optional ViewportTarget and begin-load-at-viewport APIs validate dimensions/scroll before spawning, privately resize then clamp scroll, and publish only the final validated candidate frame. Cancelling or malformed preconfiguration retires only the candidate. Existing resume reuses this mechanism. The following native fleet adoption uses fresh/replacement targeted loads; the single-view interleaved path retains its separate behavior. Native regression covers a 320x240 bundle, no intermediate legacy frame, clamped replacement, old input interleaving, cancellation, malformed replies, peer progress and reaping.

The separate trusted-local page VM uses bounded FIFO microtask checkpoints and cancellable one-shot timers with unique IDs/arguments and deadline/registration order on explicit virtual time. Native headless/session pump only already-due work after initial lifecycle or native clicks without accepted navigation; the default link decision precedes timers. Six fixture pixel samples match optional isolated Firefox. No wall-clock timer delivery, intervals, Promise reactions, animation frames, IPC ticks or full page event loop; worker/extension realms do not acquire page scheduling. The existing host typed local follow, worker budget, DEB readiness and public static HTTPS remain unchanged. Both new upstream suites are mandatory Linux release gates.


## Native fleet transactional viewport

New fleet tabs, idle reload, and explicitly registered Home/Demo replacement
admit a bounded target matching the latest observed native content geometry.
The host checks its exact token and quiescent current frame synchronously before
budgeted target admission; the fleet is exclusively owned by the event loop.
A geometry change while the candidate is pending causes cancellation and
readmission of the same explicit source after queued configure events drain.
Old pixels remain visible until the final validated width, height, and clamped
scroll are accepted. Escape cancels only that attempt; parked restore still
uses exact saved viewport and scroll. Actual X11 regression gates a candidate
resize reply, verifies old pixel colors and child PIDs, retargets to newer
geometry, cancels, then retries and accepts final pixels. A separate real
renderer fixture verifies narrow new-tab, registered local follow, and reload.
No claim of hard real-time window response or arbitrary web capability.


## Committed-frame region capture and trusted checkable controls pin

The current host pins standalone Bloodium main `b929fbdc510ba2f394ab013efadf28017995fdb6`, incorporating PRs #30 and #31. Optional BEF capture accepts a host-owned committed Frame and a top-left viewport-relative rectangle no larger than 512x512; exact quiescent token, dimensions, scroll and source byte length are checked before copying owned compact RGBA8. Stale, cross-view, pending, parked/lost and malformed or out-of-bounds requests fail closed. Pixels are supplied by the host and not authenticated; no OS capture, worker IPC, encoding, persistence or new capture authority. The existing host does not consume this API.

Trusted-local checkbox and radio inputs distinguish live checkedness from content/defaultChecked, preserve dirty/indeterminate and clone state, and support checked/disabled selectors. Cancelled click pre-activation restores state; connected changes emit bubbling input/change, and disabled controls suppress activation. The bounded radio subset groups same-root named inputs by nearest ancestor form and refuses ambiguous explicit-form/oversized groups. Native persistent coordinate samples match optional isolated Firefox across 18 interior pixels; script-disabled trusted-local input toggles pure state. Public remote activation/JS are disabled; keyboard/text input, label forwarding, full form submission and credential/network authority not supplied. Both fixtures are mandatory Linux release gates. The four-slot host transactional viewport, local typed follow and DEB readiness remain unchanged.

## Native persistent Favorites profile

The packaged Linux launcher defaults to explicit-save local favorites, while
direct HTTPS labs opt in explicitly. A verified legacy managed BIN launch
with the actual stamped active executable and private root/current slot may
also use persistence; an environment value alone cannot enable it. The
versioned private HOME profile uses anchored no-follow directory walking,
statx owner/mode/link/size/inode checks, nonblocking cooperating-instance
lock, bounded canonical URL-only records, and an exclusive temporary file
with file sync, atomic rename and directory sync. Userinfo, query-bearing
URLs, noncanonical and malformed records are refused. Existing invalid state
is never truncated. Explicit Save is the only write trigger; no history,
secret storage, sync, or remote behavior is added. Direct/packaged
session-only mode remains available. Real X11 restarts, current/legacy
launcher and hostile filesystem regressions are mandatory Linux gates.
See [BOOKMARKS_PROFILE.md](BOOKMARKS_PROFILE.md) for trust boundaries.
