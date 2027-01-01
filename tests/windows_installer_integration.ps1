param([Parameter(Mandatory=$true)][string]$OutDir)
# Windows hosted-CI only: actual install/CLI/uninstall for both entry points.
# Never run this test on a machine with an existing installation.
$ErrorActionPreference = 'Stop'
$out = (Resolve-Path $OutDir).Path
$prefix = 'hemato-browser-windows-x86_64-headless'
$install = Join-Path $env:ProgramFiles 'Bloodium Headless Laboratory'
if (Test-Path $install) { throw 'Existing installation; refusing destructive test' }
$work = Join-Path ([IO.Path]::GetTempPath()) ('bloodium-installer-test-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $work | Out-Null
function Run([string]$File, [string[]]$Arguments) {
    $p = Start-Process -FilePath $File -ArgumentList $Arguments -PassThru -Wait
    if ($p.ExitCode -ne 0) { throw "$File failed (exit $($p.ExitCode))" }
}
function Verify-Installation {
    $payload = Join-Path $work $prefix
    foreach ($relative in @('hemato-headless.exe', 'SOURCE_COMMIT', 'SOURCE_BLOODIUM_COMMIT', 'examples/hello.html', 'licenses/Liberation-OFL-1.1.txt')) {
        $expected = (Get-FileHash -Algorithm SHA256 (Join-Path $payload $relative)).Hash
        $actual = (Get-FileHash -Algorithm SHA256 (Join-Path $install $relative)).Hash
        if ($expected -ne $actual) { throw "Installed payload mismatch: $relative" }
    }
    if (Test-Path "$install/hemato-browser.exe") { throw 'Unexpected Windows GUI payload' }
    $dom = & "$install/hemato-headless.exe" --dump-dom "$install/examples/hello.html"
    if ($LASTEXITCODE -ne 0 -or -not $dom) { throw 'Installed CLI failed' }
    $png = Join-Path $work 'preview.png'
    & "$install/hemato-headless.exe" --no-js --screenshot $png "$install/examples/hello.html"
    if ($LASTEXITCODE -ne 0 -or (Get-Item $png).Length -le 8) { throw 'Installed CLI screenshot failed' }
}
try {
    Expand-Archive -Path (Join-Path $out "$prefix.zip") -DestinationPath $work
    $msi = Join-Path $out "$prefix.msi"
    $exe = Join-Path $out "$prefix.exe"
    $success = $false
    try {
        Run 'msiexec.exe' @('/i', ('"{0}"' -f $msi), '/qn', '/norestart')
        Verify-Installation
        $success = $true
    } finally {
        if ((Test-Path $install) -or $success) { Run 'msiexec.exe' @('/x', ('"{0}"' -f $msi), '/qn', '/norestart') }
    }
    if (Test-Path "$install/hemato-headless.exe") { throw 'MSI uninstall left executable' }
    try {
        Run $exe @('/install', '/quiet', '/norestart')
        Verify-Installation
    } finally {
        if (Test-Path "$install/hemato-headless.exe") { Run $exe @('/uninstall', '/quiet', '/norestart') }
    }
    if (Test-Path "$install/hemato-headless.exe") { throw 'EXE uninstall left executable' }
    foreach ($file in @($msi, $exe)) {
        $digest = (Get-FileHash $file -Algorithm SHA256).Hash.ToLowerInvariant()
        if ((Get-Content "$file.sha256" -Raw).Trim() -ne "$digest  $([IO.Path]::GetFileName($file))") { throw 'Installer checksum mismatch' }
    }
    Write-Output 'MSI and EXE actual installs, headless CLI screenshot and uninstalls passed'
} finally {
    Remove-Item $work -Recurse -Force -ErrorAction SilentlyContinue
}
