# BLS1 / BLS2 / BLS3 persistent document session

## Scope and topology

A new `app.session_renderer` entrypoint is separate from the existing BLDM
one-shot renderer and CLI. The browser starts one dedicated child per document,
using the same seccomp filter before reading its first byte. Both sides are
written in Blood. The browser shell never receives DOM pointers, code,
credentials, file paths or network authority from the child.

```
Trusted chrome → private pipe → sandboxed document renderer
                Load HTML     → parse HTML, run scripts only if explicitly enabled
                Click (x,y)   → hit test represented boxes, dispatch click, re-layout, typed link intent
                Scroll (y)    → clamp document offset, repaint fixed viewport
                ← typed 800×600 RGBA frame
```

The registered local `about:demo` fixture is capped at 4,072 bytes, so its
legacy initial BLS1 frame fits the Linux 4,096-byte atomic pipe write. The
explicit public HTTPS laboratory supports static HTML up to 64 KiB via BLS2
with no remote scripting. Browser page-initiated networking and external
resource acquisition are not enabled. The browser allows one outstanding command; a successful
new navigation creates a new child and disposes of the old one. Failed
navigation keeps its previous frame/history. Failed event retains the last
frame, reaps the failed process and offers Reload to restore the renderer.
Closing the window aborts/reaps the child. State is intentionally reset on
reload, back/forward, or another navigation. The network acquisition is asynchronous; renderer operations remain
synchronous with a five-second write deadline and a separate five-second
response deadline, ten-minute child lifetime, and a
maximum of 256 requests per document (including Load). Reload to restore an
expired or exhausted session.

## Wire format

Little endian, exactly 24-byte header plus body. Magic BLS1, version 1,
reserved byte zero. Every request ID is nonzero and strictly increasing from 1,
bounded to 256. Epoch is nonzero and fixed for the document. Invalid fields,
out-of-order inputs, wrong epoch, partial frames or invalid UTF-8 fail closed.
The header is validated before any body allocation; only Load has a body.

| Offset | Size | Field |
| --- | --- | --- |
| 0 | 4 | BLS1 |
| 4 | 1 | Version 1 |
| 5 | 1 | Kind 1 Load, 2 Click, 3 Scroll, 4 Frame |
| 6 | 1 | Load flags: bit 0 = script opt-in; Frame: 0/1/2/3 typed link intent; commands zero |
| 7 | 1 | Reserved zero |
| 8 | 4 | Request ID, echoed in response |
| 12 | 4 | Document epoch, echoed in response |
| 16 | 2 | Click x 0..799; Frame actual scroll; zero otherwise |
| 18 | 2 | Click y 0..599; Scroll absolute desired y ≤16,384; Frame maximum scroll |
| 20 | 4 | Load UTF-8 byte length ≤65,536; commands zero; Frame exactly 1,920,000 |

Frame body is tightly packed RGBA bytes (800×600×4). Frame flag 0 means no navigation, 1 means about:home, 2 means about:demo, 3 means blocked destination; any other value is rejected. The broker accepts nonzero navigation flags only on a response to a user click, never Load or Scroll. Only the trusted chrome resolves the two typed destinations. All other schemes, arbitrary files, external addresses, downloads and new-window navigation are blocked. The renderer never sends an arbitrary URL to chrome. Actual scroll is never
greater than maximum. Both are validated; output length, type, request ID and
epoch must match. No pointer or executable command payload. EOF at a complete
boundary closes the session; partial or malformed input exits nonzero.

## BLS2 static load extension

The initial BLS2 message is only a 24-byte header, with magic BLS2 and version
2, kind 1, flags/reserved zero, ID 1, nonzero epoch, both coordinate fields
zero, and a total UTF-8 document byte length of 1..65,536. It is followed
by kind-5 chunk messages with the same ID and epoch, zero-based index in
the x field, zero y/flags/reserved, and exactly min(4,072, remaining) body
bytes. Every header is checked before reading the body. No JS flag is
accepted. The complete byte stream is decoded as UTF-8 only after all
chunks arrive, preserving split codepoints. Subsequent commands and frames use BLS1 (and BLS2 typed href responses)
unless a BLS3 resize is explicitly negotiated. A wrong epoch, missing/duplicate index, oversize or
truncated body fails closed, without rendering a partial document.

The broker writes the bounded wire message with nonblocking pipe writes and
a monotonic five-second deadline; a stalled input reader is aborted and
reaped. Render/response has its own five-second boundary. The renderer is
still synchronous from the GUI perspective, so network cancellation does
not imply cancellation of an in-progress render. No unbounded queue or
untrusted process handle transfer is introduced.

## Engine and bounds

The JS interpreter retains its global scope, listeners, DOM and originating
AST program IDs. Closures call the program that created them rather than
whatever script happens to be active; this also fixes cross-script function
calls in the one-shot path. The runtime has cumulative expression/statement
step and call depth limits plus 512 retained programs. This is not full
ECMAScript or an audited memory/CPU quota solution.

Pointer hit testing walks represented layout boxes in reverse paint order,
skips hidden/non-painted boxes and validates viewport coordinates; it does not
yet support inline fragment identities, full stacking contexts, transforms,
pointer-events, and most default actions. Represented anchor boxes support exact registered local links after click dispatch, honoring preventDefault and rejecting download/non-self target. Inline-only fragments still have no individual hit boxes. Scroll is clamped to document
height capped at 16,384px. Painting translates y coordinates into a fixed-size
raster and clips fill loops before conversion, preventing enormous off-screen
rectangles from driving huge paint loops. No full-document raster is allocated
for scrolling. Keyboard DOM events, input controls, text selection, focus,
full resize scheduling, native Wayland/Win32 and general network navigation remain pending. Both renderers lower RLIMIT_AS to at most 512 MiB, RLIMIT_CPU to 15 cumulative CPU seconds, and RLIMIT_CORE to zero before reading input, preserving stricter inherited values.

## Reproduction

```sh
blood build --offline --release app.session_renderer.main -o build/hemato-session-renderer
blood build --offline --release app.browser.main -o build/hemato-browser
build/hemato-browser --trusted-session-ui "$PWD/build/hemato-session-renderer" --script < examples/interactive.html
SESSION_RENDERER="$PWD/build/hemato-session-renderer" python3 tests/session_integration.py
BROWSER="$PWD/build/hemato-browser" SESSION_RENDERER="$PWD/build/hemato-session-renderer" python3 tests/session_gui_integration.py
SESSION_RENDERER="$PWD/build/hemato-session-renderer" python3 tests/link_integration.py
BROWSER="$PWD/build/hemato-browser" SESSION_RENDERER="$PWD/build/hemato-session-renderer" python3 tests/link_gui_integration.py
BROWSER="$PWD/build/hemato-browser" SESSION_RENDERER="$PWD/build/hemato-session-renderer" python3 tests/link_policy_integration.py
```

Tests verify persistent state on two actual clicks, clamped scroll and reverse
scroll, stale epoch, replay, malformed/truncated frames, no-script default,
kernel seccomp and inherited FD closure before input, actual X11 events,
child replacement on reload and reap on window close. BLS2 tests cover exactly 64 KiB, a split UTF-8 character, malformed sequence/epoch/length, truncation and a renderer that stops reading. Python is test
instrumentation only, not runtime. No general or production browsing/security claim. Existing release gates still require finer-grained resource quotas, authenticated
principal/channel policy, deeper sandbox review, TLS/PKI and web standards.

## Public link intent (BLS2)

Public static document loads opt in with begin flag 2; chunk flags and local
loads remain unchanged. Only a successful click on a rendered anchor emits
a BLS2 kind-4/flag-4 reply: standard 24-byte correlated header, fixed RGBA
raster followed by 1..2,048 UTF-8 href bytes. The broker validates size,
identity and epoch and denies href replies on load/scroll or local sessions.
Chrome independently resolves the href against the committed public HTTPS
URL; only bounded same-origin links are allowed and the network worker
refuses cross-origin redirects before transport. The broker independently
validates the returned final origin. Remote JS, download and new-window
actions remain disabled.


## BLS3 negotiated viewport

The opt-in Linux shell `--responsive-web-ui` begins with the unchanged
BLS1/BLS2 document load and 800×600 response. The trusted broker may then send
a BLS3 version-3 kind-6 resize command (24-byte header, zero flags, reserved
and body; width and height in x/y). Width 1..1920, height 1..1200; maxima
are independent and cap RGBA bytes at 9,216,000. The current document
epoch and next sequential ID are required. A successful resize recomputes
media queries, style, image/font metrics and layout, clamps scroll, and
repaints without replaying scripts or acquiring any network resource.

After negotiation all further resize, click and scroll requests are BLS3.
The renderer rejects BLS1 downgrades, BLS3 input before negotiation,
stale IDs/epochs, and click coordinates outside the negotiated viewport.
A response is BLS3 kind 4 with the usual flags and scroll coordinates,
a four-byte little-endian (width,height) prefix, exact tightly packed RGBA,
and an optional bounded href only for a click. The broker knows dimensions
before sending and rejects inconsistent declared body size before reading
the entire response; it checks the dimension prefix independently (including
swapped equal-area dimensions), flags, correlation, scroll and exact length.
A failed event aborts the child, preserving its last verified raster and
navigation state. Renderer limits and link authority remain unchanged.

The X11 shell coalesces pending configure events to the latest window size
before requesting resize. Inactive tabs keep a bounded snapshot tagged with
its dimensions and history; allocation must succeed before swapping tabs.
Each new document starts at legacy size then requests the active viewport.
Native pixel allocation and layout stay separate. Windows larger than caps
are clipped rather than allocating beyond policy; renderer operations are
still synchronous, and the cumulative request/lifetime limits still apply.
The original --experimental-web-ui mode remains fixed-size for compatibility.
Responsive mode does not imply complete CSS/JS, high-DPI or Web Platform
conformance. Tests: `viewport_integration.py` and
`viewport_gui_integration.py` (real X11 window with synthetic public content).

## BLS4 opt-in scroll damage reply

The trusted shell uses kind 7, an opt-in scroll command with the same
zero-body BLS1 or negotiated BLS3 request header, x=0 and y=absolute
scroll offset. Kind 3 is unchanged and always requests a full response.
The isolated renderer may return a full BLS1/BLS3 kind-4 reply when the
damage is not reusable or is not smaller than the full raster.

For an eligible kind-7 reply, the 24-byte header is `BLS4`, version 4,
kind 8, flags/reserved zero, next sequential request ID, matching epoch,
new clamped scroll in x, unchanged maximum scroll in y, and the exact
little-endian body length. The body is:

| Offset | Type | Meaning |
|---:|---|---|
| 0 | u16 | viewport width |
| 2 | u16 | viewport height |
| 4 | u32 | previous request ID (current ID minus 1) |
| 8 | u16 | previous committed scroll |
| 10 | u16 | band count (0..8) |
| 12 | band count × (u16 top, u16 rows) | ascending, non-overlapping complete row descriptors |
| 12 + 4 × band count | byte array | concatenated tightly packed RGBA rows in descriptor order |

There is no href or link intent. The body must be smaller than raw full
RGBA. New and previous dimensions, epoch, ID, offsets, scroll maximum
and requested clamped destination must agree with broker-owned state.
A nonzero delta must overlap the previous viewport; all newly exposed
rows must be covered by the sorted bands. Zero delta requires zero bands.
The broker rejects any unexpected patch kind, length, stale base,
overlap, gap in exposure, out-of-range band or non-scroll intent. It
validates every descriptor and total payload before shifting a copy of
the previous verified pixels or applying any bytes. Failed replies
cannot replace the committed page. Only one bounded full base is
retained per live renderer, in addition to existing browser snapshots.
No new request count, renderer authority, resource or sandbox limit.

The native X11 shell still receives a reconstructed full validated
frame from the broker; incremental XImage/pixmap upload is separate
future work. The protocol does not assert that remote-renderer content
is semantically trustworthy; it validates the memory and correlation
boundary.
