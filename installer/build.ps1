$ErrorActionPreference = 'Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    $compiler = Join-Path $env:SystemRoot 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
    py -3 -m PyInstaller -y --distpath dist/release-app flint-proxy-manager.spec
    if ($LASTEXITCODE -ne 0) { throw 'Application build failed' }

    New-Item -ItemType Directory -Force -Path 'build/release-tools','dist/release' | Out-Null
    $source = (Resolve-Path installer/Setup.cs).Path
    $app = 'dist/release-app/flint-proxy-manager.exe'
    $uninstaller = 'build/release-tools/uninstall.exe'
    $version = '1.0.8'
    $setup = "dist/release/FlintProxyManager-Setup-$version-x64.exe"
    $standalone = "dist/release/FlintProxyManager-$version-x64.exe"
    & $compiler /nologo /target:winexe /platform:x64 /define:UNINSTALLER /r:System.Windows.Forms.dll "/out:$uninstaller" $source
    if ($LASTEXITCODE -ne 0) { throw 'Uninstaller build failed' }
    & $compiler /nologo /target:winexe /platform:x64 /r:System.Windows.Forms.dll "/resource:$app,flint-app" "/resource:$uninstaller,flint-uninstall" "/out:$setup" $source
    if ($LASTEXITCODE -ne 0) { throw 'Installer build failed' }
    Copy-Item -LiteralPath $app -Destination $standalone -Force
    foreach ($artifact in @($setup, $standalone)) {
        $hash = (Get-FileHash -LiteralPath $artifact -Algorithm SHA256).Hash.ToLowerInvariant()
        "$hash  $(Split-Path -Leaf $artifact)" | Set-Content -LiteralPath "$artifact.sha256" -Encoding ascii
    }
}
finally {
    Pop-Location
}
