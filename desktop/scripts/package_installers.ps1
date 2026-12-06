param(
    [switch]$SkipOfflineBundle
)

$ErrorActionPreference = 'Stop'
$desktopRoot = Split-Path $PSScriptRoot -Parent
$buildDir = Join-Path $desktopRoot 'build'
$payloadDir = Join-Path $buildDir 'payload'
$pyRuntime = Join-Path $payloadDir 'python'
$releaseDir = Join-Path $buildDir 'release'

New-Item -ItemType Directory -Force $buildDir, $payloadDir, $pyRuntime, $releaseDir | Out-Null

# 1. Compile C# Launcher & SetupWizard
$csc = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if (-not (Test-Path $csc)) { throw "csc.exe not found at $csc" }

Write-Host "Compiling LiveScreenTranslator.exe..."
& $csc /nologo /target:winexe /platform:x64 /optimize+ `
    "/out:$buildDir\LiveScreenTranslator.exe" `
    "/win32icon:$desktopRoot\assets\icon.ico" `
    "/win32manifest:$desktopRoot\installer\app.manifest" `
    /reference:System.Drawing.dll /reference:System.Windows.Forms.dll `
    "$desktopRoot\launcher\LiveScreenTranslator.cs"
if ($LASTEXITCODE -ne 0) { throw "Launcher build failed" }

Write-Host "Compiling SetupWizard.exe..."
& $csc /nologo /target:winexe /platform:x64 /optimize+ `
    "/out:$buildDir\SetupWizard.exe" `
    "/win32icon:$desktopRoot\assets\icon.ico" `
    "/win32manifest:$desktopRoot\installer\app.manifest" `
    "/resource:$desktopRoot\assets\icon.ico,icon.ico" `
    "/resource:$desktopRoot\assets\icon.png,icon.png" `
    "/resource:$desktopRoot\assets\guide.gif,guide.gif" `
    /reference:System.Drawing.dll /reference:System.Windows.Forms.dll `
    /reference:System.IO.Compression.dll /reference:System.IO.Compression.FileSystem.dll `
    /reference:Microsoft.CSharp.dll `
    "$desktopRoot\installer\SetupWizard.cs"
if ($LASTEXITCODE -ne 0) { throw "SetupWizard build failed" }

# 2. Download & configure Python 3.11.9 embeddable runtime
$pyZip = Join-Path $buildDir 'python-3.11.9-embed-amd64.zip'
if (-not (Test-Path $pyZip)) {
    Write-Host "Downloading Python 3.11.9 embeddable..."
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip' -OutFile $pyZip -UseBasicParsing
}

if (Test-Path $pyRuntime) { Remove-Item $pyRuntime -Recurse -Force }
New-Item -ItemType Directory -Force $pyRuntime | Out-Null
Expand-Archive -Path $pyZip -DestinationPath $pyRuntime -Force
Set-Content -Encoding ascii (Join-Path $pyRuntime 'python311._pth') "python311.zip`n.`n..`nLib/site-packages`nimport site`n"

# 3. Install dependencies into isolated site-packages
$sitePkgs = Join-Path $pyRuntime 'Lib\site-packages'
New-Item -ItemType Directory -Force $sitePkgs | Out-Null
Write-Host "Installing Python dependencies into embedded runtime..."
python -m pip install --disable-pip-version-check --only-binary=:all: --python-version 3.11 --platform win_amd64 --target $sitePkgs -r "$desktopRoot\app\requirements.txt"
if ($LASTEXITCODE -ne 0) { throw "pip install failed" }

# 4. Trim unused PyQt6 modules (keep only QtCore, QtGui, QtWidgets) to keep installer fast & compact
$qt6Dir = Join-Path $sitePkgs 'PyQt6\Qt6'
if (Test-Path $qt6Dir) {
    $keepBins = @(
        'Qt6Core.dll', 'Qt6Gui.dll', 'Qt6Widgets.dll', 'Qt6Svg.dll',
        'MSVCP140.dll', 'MSVCP140_1.dll', 'MSVCP140_2.dll', 'VCRUNTIME140.dll', 'VCRUNTIME140_1.dll'
    )
    Get-ChildItem "$qt6Dir\bin" -File -ErrorAction SilentlyContinue | Where-Object { $keepBins -notcontains $_.Name } | Remove-Item -Force
    Get-ChildItem "$qt6Dir\qml" -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force
    Get-ChildItem "$qt6Dir\translations" -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force
    $keepPlugins = @('platforms', 'styles', 'imageformats', 'iconengines')
    Get-ChildItem "$qt6Dir\plugins" -Directory -ErrorAction SilentlyContinue | Where-Object { $keepPlugins -notcontains $_.Name } | Remove-Item -Recurse -Force
    Get-ChildItem "$qt6Dir\plugins\platforms" -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -ne 'qwindows.dll' } | Remove-Item -Force
}
$keepPyd = @('QtCore.pyd', 'QtGui.pyd', 'QtWidgets.pyd', 'sip.cp311-win_amd64.pyd', '__init__.py', 'sip.pyi')
Get-ChildItem "$sitePkgs\PyQt6" -File -ErrorAction SilentlyContinue | Where-Object {
    ($_.Extension -eq '.pyd' -or $_.Extension -eq '.pyi') -and ($keepPyd -notcontains $_.Name)
} | Remove-Item -Force
Get-ChildItem $sitePkgs -Recurse -Directory -Filter '__pycache__' -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force

# 5. Stage app + assets + launcher into payloadDir
$appStage = Join-Path $payloadDir 'app'
$assetsStage = Join-Path $payloadDir 'assets'
if (Test-Path $appStage) { Remove-Item $appStage -Recurse -Force }
if (Test-Path $assetsStage) { Remove-Item $assetsStage -Recurse -Force }
New-Item -ItemType Directory -Force $appStage, $assetsStage | Out-Null

Copy-Item "$desktopRoot\app\*.py" $appStage -Force
Copy-Item "$desktopRoot\app\requirements.txt" $appStage -Force
Copy-Item "$desktopRoot\assets\icon.ico" $assetsStage -Force
Copy-Item "$desktopRoot\assets\icon.png" $assetsStage -Force
Copy-Item "$desktopRoot\assets\guide.gif" $assetsStage -Force
Copy-Item "$buildDir\LiveScreenTranslator.exe" $payloadDir -Force

# 6. Verify isolated embedded Python imports before packaging
$env:LST_APP_DIR = $appStage
& "$pyRuntime\python.exe" "$PSScriptRoot\runtime_self_test.py"
if ($LASTEXITCODE -ne 0) { throw "Embedded Python self-test failed" }
Remove-Item Env:LST_APP_DIR

function New-SelfExtractingSetup {
    param([string]$SourceDir, [string]$OutExe, [int]$CompressionLevel = 1)
    $zipPath = "$OutExe.tmp.zip"
    if (Test-Path $zipPath) { Remove-Item $zipPath -Force }
    if (Test-Path $OutExe) { Remove-Item $OutExe -Force }

    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $level = if ($CompressionLevel -eq 0) { [System.IO.Compression.CompressionLevel]::Fastest } else { [System.IO.Compression.CompressionLevel]::Optimal }
    [System.IO.Compression.ZipFile]::CreateFromDirectory($SourceDir, $zipPath, $level, $false)

    $stubBytes = [System.IO.File]::ReadAllBytes("$buildDir\SetupWizard.exe")
    $zipLen = (Get-Item $zipPath).Length
    $magic = [System.Text.Encoding]::ASCII.GetBytes("LSTPKG01")
    $lenBytes = [System.BitConverter]::GetBytes([int64]$zipLen)

    $outStream = [System.IO.File]::Create($OutExe)
    try {
        $outStream.Write($stubBytes, 0, $stubBytes.Length)
        $zipStream = [System.IO.File]::OpenRead($zipPath)
        try { $zipStream.CopyTo($outStream) } finally { $zipStream.Dispose() }
        $outStream.Write($magic, 0, $magic.Length)
        $outStream.Write($lenBytes, 0, $lenBytes.Length)
    } finally {
        $outStream.Dispose()
    }
    Remove-Item $zipPath -Force
}

# 7. Build Online Setup EXE
$onlineExe = Join-Path $releaseDir 'LiveScreenTranslator-Setup.exe'
$modelsStage = Join-Path $payloadDir 'models'
if (Test-Path $modelsStage) { Remove-Item $modelsStage -Recurse -Force }
Write-Host "Packing LiveScreenTranslator-Setup.exe (Online installer)..."
New-SelfExtractingSetup -SourceDir $payloadDir -OutExe $onlineExe -CompressionLevel 1
Write-Host ("Built Online Setup: {0:N1} MB" -f ((Get-Item $onlineExe).Length / 1MB))

# 8. Build Full Offline Setup EXE (includes NLLB-200-600M int8 model)
$offlineExe = Join-Path $releaseDir 'LiveScreenTranslator-Offline-Setup.exe'
if (-not $SkipOfflineBundle) {
    $modelTarget = Join-Path $modelsStage 'nllb-200-600m-int8'
    New-Item -ItemType Directory -Force $modelTarget | Out-Null

    $localCached = Join-Path $env:LOCALAPPDATA 'LiveScreenTranslator\models\nllb-200-600m-int8'
    $modelFiles = @('config.json', 'shared_vocabulary.txt', 'sentencepiece.bpe.model', 'model.bin')
    $repoBase = 'https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8/resolve/main'

    foreach ($mf in $modelFiles) {
        $cachedFile = Join-Path $localCached $mf
        $dstFile = Join-Path $modelTarget $mf
        if ((Test-Path $cachedFile) -and (Get-Item $cachedFile).Length -gt 100) {
            Write-Host "Copying cached model file $mf..."
            Copy-Item $cachedFile $dstFile -Force
        } else {
            Write-Host "Downloading model file $mf from HuggingFace..."
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            Invoke-WebRequest -Uri "$repoBase/$mf" -OutFile $dstFile -UseBasicParsing
        }
    }

    Write-Host "Packing LiveScreenTranslator-Offline-Setup.exe (Full offline installer)..."
    New-SelfExtractingSetup -SourceDir $payloadDir -OutExe $offlineExe -CompressionLevel 0
    Write-Host ("Built Offline Setup: {0:N1} MB" -f ((Get-Item $offlineExe).Length / 1MB))
}

# 9. Generate release manifest
$manifest = @{
    version = "1.0.0"
    online = @{
        filename = "LiveScreenTranslator-Setup.exe"
        bytes = (Get-Item $onlineExe).Length
        sha256 = (Get-FileHash $onlineExe -Algorithm SHA256).Hash.ToLower()
    }
}
if (Test-Path $offlineExe) {
    $manifest.offline = @{
        filename = "LiveScreenTranslator-Offline-Setup.exe"
        bytes = (Get-Item $offlineExe).Length
        sha256 = (Get-FileHash $offlineExe -Algorithm SHA256).Hash.ToLower()
    }
}
$manifest | ConvertTo-Json -Depth 4 | Set-Content -Encoding utf8 (Join-Path $releaseDir 'manifest.json')
Write-Host "Packaging complete."
