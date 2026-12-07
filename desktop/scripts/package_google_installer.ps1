$ErrorActionPreference = 'Stop'
$desktopRoot = Split-Path $PSScriptRoot -Parent
$buildDir = Join-Path $desktopRoot 'build'
$payloadDir = Join-Path $buildDir 'payload_google'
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
& "C:\Users\yosi\AppData\Local\Programs\Python\Python311\python.exe" -m pip install --disable-pip-version-check --only-binary=:all: --python-version 3.11 --platform win_amd64 --target $sitePkgs -r "$desktopRoot\google_app\requirements.txt"
if ($LASTEXITCODE -ne 0) { throw "pip install failed" }

# 4. Trim unused PyQt6 modules (keep only QtCore, QtGui, QtWidgets)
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

# 5. Stage google_app + assets + launcher
$appStage = Join-Path $payloadDir 'app'
$assetsStage = Join-Path $payloadDir 'assets'
if (Test-Path $appStage) { Remove-Item $appStage -Recurse -Force }
if (Test-Path $assetsStage) { Remove-Item $assetsStage -Recurse -Force }
New-Item -ItemType Directory -Force $appStage, $assetsStage | Out-Null

Copy-Item "$desktopRoot\google_app\*.py" $appStage -Force
Copy-Item "$desktopRoot\google_app\requirements.txt" $appStage -Force
Copy-Item "$desktopRoot\assets\icon.ico" $assetsStage -Force
Copy-Item "$desktopRoot\assets\icon.png" $assetsStage -Force
Copy-Item "$desktopRoot\assets\guide.gif" $assetsStage -Force
Copy-Item "$buildDir\LiveScreenTranslator.exe" $payloadDir -Force

# 6. Verify isolated embedded Python imports & Google translator inside payload
$env:LST_APP_DIR = $appStage
& "$pyRuntime\python.exe" "$PSScriptRoot\runtime_self_test.py"
if ($LASTEXITCODE -ne 0) { throw "Embedded Python self-test failed" }
& "$pyRuntime\python.exe" -c "import os, sys; sys.path.insert(0, os.environ['LST_APP_DIR']); from translator_client import TranslatorClient; tc = TranslatorClient(); assert tc.get_cached('Settings') == 'הגדרות'; res = tc.translate_uncached(['Hello world']); print('Embedded Google test:', res); assert 'Hello world' in res"
if ($LASTEXITCODE -ne 0) { throw "Embedded Google runtime test failed" }
Remove-Item Env:LST_APP_DIR

# 7. Package YosTranslate-Google-Setup.exe
$googleExe = Join-Path $releaseDir 'YosTranslate-Google-Setup.exe'
$zipPath = "$googleExe.tmp.zip"
if (Test-Path $zipPath) { Remove-Item $zipPath -Force }
if (Test-Path $googleExe) { Remove-Item $googleExe -Force }

Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::CreateFromDirectory($payloadDir, $zipPath, [System.IO.Compression.CompressionLevel]::Optimal, $false)

$stubBytes = [System.IO.File]::ReadAllBytes("$buildDir\SetupWizard.exe")
$zipLen = (Get-Item $zipPath).Length
$magic = [System.Text.Encoding]::ASCII.GetBytes("LSTPKG01")
$lenBytes = [System.BitConverter]::GetBytes([int64]$zipLen)

$outStream = [System.IO.File]::Create($googleExe)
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

Write-Host ("Built YosTranslate-Google-Setup.exe: {0:N1} MB" -f ((Get-Item $googleExe).Length / 1MB))
Write-Host ("SHA256: " + (Get-FileHash $googleExe -Algorithm SHA256).Hash.ToLower())
