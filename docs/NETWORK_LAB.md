# Bloodium strict HTTP and loopback acquisition laboratory

## Purpose and boundary

Prepare a separate network service without enabling arbitrary Internet browsing.
All product source is Blood. The current GUI is unchanged. The operator supplies
an absolute trusted network executable path and a canonical literal URL
`http://127.0.0.1:<explicit canonical port>/<path>`. No third-party host is
requested by this feature. The worker strictly validates this URL before
connecting; the broker checks it independently before spawning. Host aliases,
credentials, port zero, noncanonical ports, control characters, spaces,
backslashes, alternate IP spellings and other schemes are rejected. The
operator must authorize the actual local server: being on loopback is not
itself an authorization to access arbitrary services.

```
operator URL → broker ── bounded subprocess ── network worker
                         empty environment     literal 127.0.0.1 (no DNS)
                         five-second deadline  HTTP/1.1 strict parser
                         capped stdout         same-origin redirect checks
                         ← UTF-8 HTML ≤4,072 bytes
                         optional separate renderer → seccomp, scripts opt-in
```

Every redirect is checked before opening the next socket against the registered
scheme/host/port. Cross-port, external, file and other scheme redirects fail;
at most five redirects. Only HTTP 200 with explicit `text/html` (optional
`charset=utf-8`) and valid UTF-8 is handed onward. No sniffing, cookies,
credentials, proxies, or external resource loading. The network worker shares
per-process CPU (15 seconds), address space (512 MiB), disabled core dumps,
inherited FD closure and no-new-privileges limits. Unlike renderer processes,
it is **not kernel network-sandboxed**: code policy restricts the destination,
not Landlock/network namespaces. The renderer retains its closed syscall
allowlist with no network capability. The broker launches directly, not via a
shell; output is bounded to the interactive fixture budget and partial
responses discarded when the worker fails or stalls.

## HTTP framing and content hardening

The HTTP/1.1 parser now uses a bounded 32 KiB header scan, 8 KiB per line,
128 fields, and at most 16 MiB decoded entity body. Accepts exact HTTP/1.0
or HTTP/1.1 final status 200–599; interim responses are not implemented.
Header names must be HTTP tokens with no whitespace before the colon;
control bytes and obsolete folded lines are rejected. Reject duplicate critical
headers (including Content-Length, Transfer-Encoding, Content-Encoding,
Location, Content-Type), conflicting CL/TE, nonnumeric lengths, short or extra
body bytes, unsupported transfer codings, unknown content encodings, malformed
or truncated chunks, incomplete final chunk and disallowed framing trailers.
A complete chunk sequence requires CRLF after every chunk and a bounded trailer
section ending exactly at message end; bounded non-framing trailers are ignored.
For this strict one-response, connection-close laboratory subset, no pipelining
or extra bytes after completion are allowed. Content-Length can be descriptive
for 304 but no body, and 204 must have no body or Content-Length. Gzip and
deflate use Blood's bounded output APIs at decode time; decompression above
16 MiB is rejected. Invalid UTF-8 scalar sequences in legacy text decoding fall
back safely byte by byte, without creating surrogate code points. Worker HTML
requires valid UTF-8.

The origin equality helper refuses comparing serialized opaque "null" origins:
two opaque documents are not granted same-origin access merely because
serialization is equal. URL helper searches and normalization preserve UTF-8 scalar boundaries; percent encoding uses raw bytes without slicing inside a multibyte scalar. Non-ASCII hosts remain rejected pending IDNA. No full WHATWG URL compatibility is claimed.

## Verification

```sh
blood build --offline --release app.network.main -o build/hemato-network
blood build --offline --release app.broker.main -o build/hemato-broker
blood build --offline --release app.renderer.main -o build/hemato-renderer
NETWORK="$PWD/build/hemato-network" BROKER="$PWD/build/hemato-broker" RENDERER="$PWD/build/hemato-renderer" python3 tests/network_integration.py
```

Synthetic loopback HTTP and trap servers verify normal HTML, gzip/deflate,
same-origin redirect, cross-origin refusal with no trap request, external/file
refusals, MIME/UTF-8 filtering, HTML size bounds, decompression bombs,
truncated/ambiguous framing, non-200 response, malformed URLs, network worker
limits and actual stalled-server termination/reaping at five seconds.
A fetched fixture is passed to the isolated renderer with scripts disabled.
No live Internet endpoint is used.

## Remaining gates

The legacy direct headless cleartext transport is now restricted to explicit
same-origin loopback fixtures; its read deadline is not the broker-enforced
network worker deadline. No arbitrary GUI URL
navigation or remote page scripts. Next: incremental bounded socket framing,
cancellable transport, kernel connection confinement, authenticated origin
and response context, audited TLS/PKI with certificate/hostname validation,
cookies and Fetch/origin/CSP controls; then controlled real website testing.


## Public HTTPS CLI experiment

`hemato-headless --dump-text https://example.com/` now loads static HTML
through Blood's first-party `http.ClientFetch` and explicitly selected
`tls.Unaudited` provider. The dependency lock pins the compiler release
source, not a floating branch. The provider validates system trust anchors,
certificate time, hostname/SAN and TLS 1.3 handshake proofs; private addresses
and cleartext are denied by default. The browser wrapper rejects URL
credentials, control characters, non-default TLS ports, ambiguous MIME and
redirects, limits responses to 2 MiB and up to five HTTPS-only redirects,
requests identity encoding and accepts only valid UTF-8 HTML. It disables
all page scripts for HTTPS. Per-hop transport timeouts: 5 s connect/header/
idle and 8 s total; at most six hops. The upstream TLS library explicitly
warns it is unaudited; do not enter credentials, use personal data or treat
this as production-quality security. The CLI currently runs in the operator
process, not the separate browser renderer. Next: broker-owned asynchronous
fetch, strict network confinement, origin-aware renderer transport, and
larger streaming documents before enabling any remote scripts.

Offline tests use the deterministic HTTP client stub and actual CLI denial
of private IP and cleartext. Tests do not require a public service. A manual
public smoke test is documented separately.

Manual verification on Pop!_OS (Intel Core Ultra, Blood 0.0.28, 2027-01-01):

```sh
blood pkg fetch # first checkout: retrieve dependencies already fixed in package.lock
blood pkg fetch --frozen # verify existing cache and provenance
blood build --offline --release app.headless.main -o build/hemato-headless
build/hemato-headless --dump-text https://example.com/
build/hemato-headless --dump-text https://www.iana.org/domains/reserved
```

Both public HTTPS requests returned rendered text. The IANA page initially
exposed an HTML tokenizer UTF-8 boundary trap; ASCII delimiter comparisons
now scan bytes without slicing Unicode scalars, including raw text and
comments. The regression covers emoji, accents and non-Latin characters.
Real pages still lack external resources, complete CSS and full JS. The
manual checks are not a TLS audit or a benchmark.


## Graphical HTTPS laboratory (explicit opt-in)

```sh
build/hemato-browser --experimental-web-ui "$PWD/build/hemato-session-renderer" "$PWD/build/hemato-network"
```

Type `https://example.com/` in the address field and press Enter. The browser
starts a dedicated network worker with an empty environment and a 12-second
broker deadline. Its response is canonical JSON with final URL, HTML, status
and redirect count; the broker independently rejects malformed/noncanonical
metadata, oversize, insecure final address and a changed address without a
redirect. The existing sandboxed renderer receives only HTML up to 65,536 bytes
via bounded BLS2 chunks (legacy BLS1 for small pages), with scripts disabled. The GUI replaces the previous
frame/history only on success, reloads the final URL and blocks remote link
intents pending full navigation policy. There is no login or credential entry.
Acquisition is nonblocking from the GUI's perspective: a single exclusive
worker handle is polled in bounded 10 ms slices with fair X11 event processing.
Escape, a new address/navigation, timeout, or window close cancels and reaps
the owned worker. The previous address and frame remain until validated EOF,
successful worker exit and a valid renderer frame. Renderer operations
themselves can still block for up to five seconds of input writing plus five
seconds of response wait. Pages over 64 KiB are rejected, not truncated. The worker now passes that
cap to the HTTP client's response budget before the transport starts, rather
than downloading up to 2 MiB and rejecting afterward.
The legacy explicit loopback worker stays capped at 4,072 bytes.

The network process has CPU/address-space/core limits and inherited-FD closure,
but not yet a network syscall/namespace policy. Native offline tests use an
authorized synthetic worker, and the public smoke uses the genuine network
process with system roots. A valid certificate is not proof the unaudited TLS
implementation is secure. Do not use for private browsing or accounts.

```sh
BROKER="$PWD/build/hemato-broker" NETWORK="$PWD/build/hemato-network" python3 tests/public_web_integration.py
BROWSER="$PWD/build/hemato-browser" SESSION_RENDERER="$PWD/build/hemato-session-renderer" NETWORK="$PWD/build/hemato-network" python3 tests/web_gui_integration.py
# Optional manual public smoke on an active supported X11/XWayland display:
REAL_WEB_SMOKE=1 BROWSER="$PWD/build/hemato-browser" SESSION_RENDERER="$PWD/build/hemato-session-renderer" NETWORK="$PWD/build/hemato-network" python3 tests/web_gui_integration.py
```

## Deterministic TLS and PKI verification

The exact pinned Blood TLS provider used by the public HTTP client is now
exercised in an offline TLS 1.3 client/server exchange through
`tls.Tls` with a private, deterministic test PKI and a fixed clock. A trusted
matching certificate negotiates HTTP/1.1 ALPN and decrypts an authenticated
HTTP response. The same service rejects a wrong SAN hostname, a missing
issuer, an explicitly distrusted leaf, an expired leaf, and a not-yet-valid
leaf. Rejection must leave the connection not alive and emit a fatal alert.
No fixture is imported into the OS trust store, no fixture key is used by
the production path, and no hostname/DNS setting is changed.

A separate test exercises the actual default HTTP transport with a test
resolver returning only loopback addresses and an empty trust source; it
requires a typed private-address refusal. Production still uses system roots,
real DNS and the same pinned fail-closed configuration. Existing downgrade,
credential, redirect and worker process tests remain.

Sources: `net/web/tls_tests.blood` and deterministic certificate generator
`tests/fixtures/generate_tls_fixtures.py`. The generator is optional test
maintenance tooling; no Python or third-party cryptography is required in
the browser runtime or in CI to run the committed fixture.

This tests identity and certificate verification behavior, not a cryptographic
audit, external CA coverage, revocation/OCSP, Certificate Transparency
policy, or renderer/network sandbox assurance. TLS remains unaudited and
logins and sensitive browsing remain prohibited.

## Static stylesheet bundles

The explicit public worker discovers supported `link rel=stylesheet` in the
parsed document and only requests same-origin HTTPS stylesheets. Links with
unsupported media, disabled/alternate/SRI, credentials, invalid URLs, or
foreign origins are not used. Four attempts, 128 KiB per sheet, 256 KiB
aggregate and 2.5 seconds total; at most one same-origin redirect per sheet.
Only HTTP 200 explicit text/css/UTF-8, with identity content encoding.
Unsuccessful resources are skipped; total worker deadline is unchanged.
No CSS @import. Direct TrueType font support is described below.

The broker validates canonical resource metadata and origin; BLS2 begin flag
3 transports a bounded canonical JSON document with separate HTML and CSS
data. The renderer validates before decoding and computes cascade in document
order; no concatenation of external CSS into HTML, no renderer networking.
Tested against actual IANA and melky.tech public static pages, and synthetic
pixel/cascade/negative fixtures. Partial CSS standard support remains.


## Static raster images

The worker discovers explicit img src references and fetches only same-origin
HTTPS PNG/JPEG/WebP with exact MIME, HTTP 200, identity encoding, and one
same-origin redirect at most. Four attempts, 128 KiB per image, 256 KiB raw
total and shared 2.5-second stylesheet/image resource deadline. Base64 is
canonical and the broker independently checks source/target origin and
decoded byte budgets.

The pinned first-party pure Blood image package decodes inside the existing
isolated renderer, never in the broker or network worker: maximum 2,097,152
pixels per file, 2,048 per axis, 4,096 chunks, expected format matched to MIME.
Basic intrinsic/HTML/CSS pixel dimensions and clipped nearest-neighbor
compositing are supported. Explicitly sized decoded image objects now support bounded
object-fit and object-position geometry in paint, without additional resource
acquisition. Responsive srcset, data URI and animated formats remain outside
this image milestone; see the current restricted inert SVG path separately. A mismatched or malformed image is skipped. No decoder
security audit is claimed. Tests verify actual red PNG pixels, MIME mismatch,
valid and blocked fetches, and a native GUI image. The public melky.tech
fixture returned two real same-origin WebP files and a full renderer frame.

## Static TrueType fonts

Supported @font-face rules in inline or acquired external CSS declare an
explicit TrueType URL. Resolve it against the source CSS URL, require the
same HTTPS origin and strict font MIME, HTTP 200, identity encoding; at most
one same-origin redirect. Two attempts, 512 KiB raw total, shared 2.5-second
resource budget. WOFF/WOFF2, local(), CFF/OTF outlines, CSS font imports,
variation axes and font-display behavior are not implemented. An
unsupported or unavailable font falls back to the embedded font.
The broker independently verifies the stylesheet source and same-origin
target and serialized body bounds. No system font access from renderer.

The pinned pure Blood text.font package parses bounded TrueType contours;
a small, capped 2×2 supersampled glyph atlas covers Latin-1, retaining
the layout engine's fixed 8×16 cell advance. This is not accurate text
shaping/kerning, font hinting, bidi, or complete Unicode support. An original
minimal fixture verifies pixel differences, and a disposable local real
TrueType file changes painted pixels versus fallback. No font bytes or keys
from the local font installation are included in the repository.

Post-alpha.6 resource-budget revision: direct single-face TrueType may
use up to 2 MiB per resource and the two-font aggregate is capped at
2.5 MiB. WOFF/WOFF2 remain 512 KiB per input/reconstruction; bytes above
that threshold require a matching raw TrueType MIME and SFNT signature.
BLS2, worker and broker use the same bounded bundle policy. Resource
deadlines, CPU/address-space caps and same-origin redirect rules remain
unchanged.

Initial SVG image envelope: same-origin `image/svg+xml` is limited to
64 KiB within previous image quotas. XML declarations/DTD/PI envelopes
are denied; the isolated renderer validates the complete allowlisted
static document and rasterizes it without further network or file access.
