# Native Windows trusted preview

This is an opt-in developer demonstration, not an unsandboxed public browser.
A Blood executable renders a built-in static HTML/CSS fixture with the pinned
Bloodium engine (scripts disabled), validates its fixed 800×600 RGBA surface,
converts the pixels to top-down BGRX, and paints the actual native Win32
client area using a 32-bit BI_RGB DIB and StretchDIBits. The Win32 message
pump handles repaint, resize and close; resizing scales the existing fixture
rather than reflowing the document. No GTK, Chromium, or native product shim
is introduced.

After the Windows CI job builds and verifies the native program, extract the
separate preview archive and run from PowerShell:

```powershell
.\hemato-windows-preview.exe --trusted-demo
```

No document path, URL, or additional argument is accepted. The existing
headless ZIP/MSI/EXE remain unchanged. Do not enter personal data, browse
untrusted content, or treat this as a security boundary. Real navigation,
browser chrome, tabs, scrolling, responsive reflow, accessibility,
keyboard interactions and Windows renderer sandboxing are future gates.
The Windows workflow tests actual HWND client pixels before/after resize,
rejects unsupported arguments and checks clean close; Linux unit tests
check the fixture and DIB pixel conversion but cannot validate Windows UI.
