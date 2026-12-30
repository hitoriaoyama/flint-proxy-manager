$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$tools=Join-Path $root 'build\android-tools'
$sdk=$env:ANDROID_HOME
if (!$sdk) { $sdk=Join-Path $tools 'sdk' }
$bt=Join-Path $sdk 'build-tools\35.0.0'
$android=Join-Path $sdk 'platforms\android-35\android.jar'
$out=Join-Path $root ('build\apk-'+[guid]::NewGuid().ToString('N'))
$release=Join-Path $root 'dist\android'
$jar=Join-Path $tools 'jsch-2.28.10.jar'
$apk=Join-Path $release 'FlintProxyManager-0.1.0.apk'
New-Item -ItemType Directory -Force -Path $tools,$release,"$out\classes","$out\generated","$out\dex" | Out-Null
if (!(Test-Path $jar)) {
    Invoke-WebRequest 'https://repo.maven.apache.org/maven2/com/github/mwiede/jsch/2.28.10/jsch-2.28.10.jar' -UseBasicParsing -OutFile $jar
}
if ((Get-FileHash $jar).Hash -ne 'DF69BF8C042E9335FDD11542EAB6F27413105F4B9789C56F0FFAF5C72A2ABC38') {throw 'JSch checksum'}
function Invoke-BuildTool($tool) {
    & $tool @args
    if ($LASTEXITCODE) {throw "$tool failed"}
}
Push-Location $PSScriptRoot
try {
    Invoke-BuildTool py -3 assets.py "$out\assets" $jar
    Invoke-BuildTool "$bt\aapt2.exe" compile --dir res -o "$out\res.zip"
    Invoke-BuildTool "$bt\aapt2.exe" link -I $android -o "$out\base.apk" --manifest AndroidManifest.xml --java "$out\generated" -A "$out\assets" "$out\res.zip"
    $files=(Get-ChildItem src,"$out\generated" -Recurse -Filter *.java).FullName
    Invoke-BuildTool javac -encoding UTF-8 -source 8 -target 8 -bootclasspath "$bt\core-lambda-stubs.jar;$android" -cp $jar -d "$out\classes" @files
    Invoke-BuildTool jar cf "$out\app.jar" -C "$out\classes" .
    Invoke-BuildTool "$bt\d8.bat" --min-api 26 --release --lib $android --output "$out\dex" "$out\app.jar" $jar
    Invoke-BuildTool jar uf "$out\base.apk" -C "$out\dex" classes.dex
    Invoke-BuildTool "$bt\zipalign.exe" -f 4 "$out\base.apk" "$out\aligned.apk"
    $privateDir=Join-Path $env:LOCALAPPDATA 'FlintProxyManager\android-signing'
    New-Item -ItemType Directory -Force -Path $privateDir | Out-Null
    $store=Join-Path $privateDir 'local.p12'
    $secret=Join-Path $privateDir 'key.dpapi'
    if (!(Test-Path $store)) {
        $env:FLINT_LOCAL_KEY=[guid]::NewGuid().ToString('N')
        $env:FLINT_LOCAL_KEY | ConvertTo-SecureString -AsPlainText -Force | ConvertFrom-SecureString | Set-Content $secret
        Invoke-BuildTool keytool -genkeypair -storetype PKCS12 -keystore $store '-storepass:env' FLINT_LOCAL_KEY -alias flint -keyalg RSA -keysize 3072 -validity 10000 -dname 'CN=Flint Proxy Manager Local'
    } else {
        $env:FLINT_LOCAL_KEY=[Net.NetworkCredential]::new('',(Get-Content $secret | ConvertTo-SecureString)).Password
    }
    Invoke-BuildTool "$bt\apksigner.bat" sign --ks $store --ks-pass env:FLINT_LOCAL_KEY --out $apk "$out\aligned.apk"
    Invoke-BuildTool "$bt\apksigner.bat" verify --verbose $apk
    "$((Get-FileHash $apk).Hash.ToLowerInvariant())  $(Split-Path $apk -Leaf)" | Set-Content "$apk.sha256" -Encoding ascii
    Write-Output $apk
} finally {
    $env:FLINT_LOCAL_KEY=$null
    Pop-Location
}
