param([string]$OutDir='dist')
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $root
$out = [IO.Path]::GetFullPath($OutDir)
New-Item -ItemType Directory -Force -Path $out | Out-Null
$work = Join-Path ([IO.Path]::GetTempPath()) ('bloodium-release-' + [guid]::NewGuid().ToString('N'))
$bundle = Join-Path $work 'hemato-browser-windows-x86_64-headless'
New-Item -ItemType Directory -Force -Path $bundle | Out-Null
if (-not $env:BLOOD_JOBS) { $env:BLOOD_JOBS='2' }
if (-not $env:BLOOD_DB) { $env:BLOOD_DB=Join-Path $work 'db' }
try {
    & python -B tests/submodule_layout_test.py
    if ($LASTEXITCODE -ne 0) { throw 'Bloodium submodule verification failed' }
    $version = & blood --version
    if ($LASTEXITCODE -ne 0 -or $version -notmatch 'blood 0\.0\.28 ') { throw "Unexpected Blood compiler: $version" }
    # Preserve the legacy headless package independently of the trusted Windows preview.
    $exe = Join-Path $bundle 'hemato-headless.exe'
    & blood build --offline --release app.headless.main -o $exe
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $exe)) { throw 'Native Windows build failed' }
    $env:BIN=$exe
    & python vendor/bloodium/tests/integration.py
    if ($LASTEXITCODE -ne 0) { throw 'Windows headless integration failed' }
    Copy-Item vendor/bloodium/examples (Join-Path $bundle 'examples') -Recurse
    Copy-Item docs/RELEASES.md (Join-Path $bundle 'RELEASES.md')
    Copy-Item vendor/bloodium/docs/licenses (Join-Path $bundle 'licenses') -Recurse
    $sha = & git rev-parse HEAD
    if ($LASTEXITCODE -ne 0) { throw 'Could not resolve source revision' }
    Set-Content -Path (Join-Path $bundle 'SOURCE_COMMIT') -Value $sha -Encoding ascii
    $engineSha = & git -C vendor/bloodium rev-parse HEAD
    if ($LASTEXITCODE -ne 0) { throw 'Could not resolve Bloodium revision' }
    $gitlink = (& git ls-tree HEAD vendor/bloodium) -split '\s+'
    if ($LASTEXITCODE -ne 0 -or $gitlink[2] -ne $engineSha) { throw 'Bloodium checkout does not match pinned commit' }
    Set-Content -Path (Join-Path $bundle 'SOURCE_BLOODIUM_COMMIT') -Value $engineSha -Encoding ascii
    $name='hemato-browser-windows-x86_64-headless.zip'
    $archive=Join-Path $out $name
    Compress-Archive -Path $bundle -DestinationPath $archive -Force
    $hash=(Get-FileHash -Algorithm SHA256 $archive).Hash.ToLowerInvariant()
    [IO.File]::WriteAllText("$archive.sha256", "$hash  $name`n", [Text.Encoding]::ASCII)
    $previewBundle = Join-Path $work 'hemato-browser-windows-x86_64-preview'
    New-Item -ItemType Directory -Force -Path $previewBundle | Out-Null
    $preview = Join-Path $previewBundle 'hemato-windows-preview.exe'
    & blood test --offline app.windows_browser
    if ($LASTEXITCODE -ne 0) { throw 'Windows preview unit regression failed' }
    & blood build --offline --release app.windows_browser.main -o $preview
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $preview)) { throw 'Native Windows preview build failed' }
    if ($env:GITHUB_REF_TYPE -eq 'tag') {
        & python scripts/installer-version.py $env:GITHUB_REF_NAME msi | Out-Null
        if ($LASTEXITCODE -ne 0) { throw 'Invalid release version' }
        Set-Content -Path (Join-Path $previewBundle 'INSTALLER_VERSION') -Value $env:GITHUB_REF_NAME -Encoding ascii
    }
    & python -B tests/windows_native_preview.py $preview
    if ($LASTEXITCODE -ne 0) { throw 'Native Windows HWND preview regression failed' }
    Copy-Item docs/WINDOWS_PREVIEW.md (Join-Path $previewBundle 'WINDOWS_PREVIEW.md')
    Copy-Item vendor/bloodium/docs/licenses (Join-Path $previewBundle 'licenses') -Recurse
    Set-Content -Path (Join-Path $previewBundle 'SOURCE_COMMIT') -Value $sha -Encoding ascii
    Set-Content -Path (Join-Path $previewBundle 'SOURCE_BLOODIUM_COMMIT') -Value $engineSha -Encoding ascii
    $previewName='hemato-browser-windows-x86_64-preview.zip'
    $previewArchive=Join-Path $out $previewName
    Compress-Archive -Path $previewBundle -DestinationPath $previewArchive -Force
    $previewHash=(Get-FileHash -Algorithm SHA256 $previewArchive).Hash.ToLowerInvariant()
    [IO.File]::WriteAllText("$previewArchive.sha256", "$previewHash  $previewName`n", [Text.Encoding]::ASCII)
} finally { Remove-Item $work -Recurse -Force -ErrorAction SilentlyContinue }
