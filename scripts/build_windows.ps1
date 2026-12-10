#Requires -Version 7.2

[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [string]$Python,

    [Parameter(Mandatory)]
    [string]$OutputDir,

    [Parameter(Mandatory)]
    [string]$LicenseDir
)

$ErrorActionPreference = 'Stop'
if (-not $IsWindows) {
    throw 'Use Windows x64 to build the Windows standalone package.'
}

$repo = Split-Path -Parent $PSScriptRoot
$package = Join-Path $repo 'src/password_studio'
$icon = Join-Path $package 'app_icon/B-keyhole-shield.ico'
$projectNotices = @('LICENSE', 'THIRD-PARTY-NOTICES.txt') | ForEach-Object {
    Get-Item -LiteralPath (Join-Path $repo $_)
}
$pythonPath = (Get-Item -LiteralPath $Python).FullName
$licensePath = (Get-Item -LiteralPath $LicenseDir).FullName
$requiredLicenses = @(
    'LGPL-3.0.txt', 'GPL-3.0.txt', 'Qt-third-party.txt', 'PySide6-shiboken6-notices.txt',
    'CPython.txt', 'CPython-incorporated-software.txt', 'zlib-ng.txt',
    'OpenSSL-LICENSE.txt', 'OpenSSL-NOTICE.txt',
    'Microsoft-VC-Redist.txt', 'Nuitka-LICENSE.txt', 'Nuitka-LICENSE-RUNTIME.txt'
)
foreach ($name in $requiredLicenses) {
    $file = Get-Item -LiteralPath (Join-Path $licensePath $name)
    if ($file.PSIsContainer -or $file.Length -eq 0) {
        throw "Expected a nonempty license text: $name"
    }
}
$licenseFiles = Get-ChildItem -LiteralPath $licensePath -File -Filter '*.txt'

$output = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDir)
if (Test-Path -LiteralPath $output) {
    throw "Pass a new output directory: $output"
}

$checkPython = @"
import platform
import sys
from importlib.metadata import version

import PySide6
import shiboken6
from PySide6.QtCore import qVersion

if (sys.platform != 'win32' or platform.machine().upper() != 'AMD64'
        or sys.maxsize <= 2**32 or platform.python_version() != '3.15.2'):
    sys.exit('Pass Windows x64 CPython 3.15.2.')
if version('Nuitka') != '4.4.2':
    sys.exit('Install Nuitka 4.4.2 in the selected environment.')
if (PySide6.__version__, shiboken6.__version__, qVersion()) != ('6.12.1',) * 3:
    sys.exit('Use matching PySide6, shiboken6 and Qt 6.12.1 builds.')
"@
& $pythonPath -I -B -c $checkPython
if ($LASTEXITCODE -ne 0) {
    throw 'The selected Python environment did not pass the build checks.'
}

$dist = Join-Path $output 'PasswordStudio.dist'
$report = Join-Path $output 'compilation-report.xml'
$zip = Join-Path $output 'PasswordStudio-windows-x64.zip'
$nuitkaArgs = @(
    '--mode=standalone'
    '--python-flag=-m'
    '--enable-plugin=pyside6'
    '--include-qt-plugins=sensible'
    '--noinclude-dlls=*qpdf.dll'
    '--noinclude-dlls=*Qt6Pdf*.dll'
    '--nofollow-import-to=PySide6.QtPdf'
    '--nofollow-import-to=PySide6.QtPdfWidgets'
    '--msvc=latest'
    '--include-windows-runtime-dlls=yes'
    '--windows-console-mode=disable'
    '--product-name=Password Studio'
    '--file-description=Password Studio'
    '--company-name=Mohamed Nabel'
    '--copyright=(c) 2026 Mohamed Nabel'
    '--product-version=1.0.0'
    '--file-version=1.0.0'
    "--windows-icon-from-ico=$icon"
    "--include-data-dir=$package/assets=password_studio/assets"
    "--include-data-dir=$package/app_icon=password_studio/app_icon"
    "--output-dir=$output"
    '--output-folder-name=PasswordStudio'
    '--output-filename=PasswordStudio.exe'
    "--report=$report"
    '--update-check=never'
    $package
)

New-Item -ItemType Directory -Path $output | Out-Null
Push-Location -LiteralPath $output
try {
    # Use the local toolchain and cache. Leave download prompts unanswered.
    '' | & $pythonPath -I -B -m nuitka @nuitkaArgs
    if ($LASTEXITCODE -ne 0) {
        throw "Nuitka failed with exit code $LASTEXITCODE."
    }
} finally {
    Pop-Location
}

if (-not (Test-Path -LiteralPath (Join-Path $dist 'PasswordStudio.exe') -PathType Leaf)) {
    throw 'Nuitka did not produce PasswordStudio.dist/PasswordStudio.exe.'
}
$files = Get-ChildItem -LiteralPath $dist -Recurse -File
$pdfFiles = $files | Where-Object {
    $_.Name -match '^(qpdfd?\.dll|qt6pdf.*\.(dll|pyd)|qtpdf.*\.(pyd|pyc?|dll)|libpdfium.*\.dll|pdfium.*\.dll)$'
}
if ($pdfFiles) {
    throw "Qt PDF files remain in the distribution: $($pdfFiles.FullName -join ', ')"
}
[xml]$compilation = Get-Content -LiteralPath $report -Raw
$pdfModules = $compilation.'nuitka-compilation-report'.module | Where-Object {
    $_.name -match '^PySide6\.QtPdf'
}
if ($pdfModules) {
    throw "Qt PDF modules remain in the compilation report: $($pdfModules.name -join ', ')"
}
$requiredDlls = @(
    'qt6core.dll', 'qt6gui.dll', 'qt6widgets.dll', 'qt6svg.dll', 'vcruntime140.dll',
    'PySide6/qt-plugins/platforms/qwindows.dll',
    'PySide6/qt-plugins/imageformats/qico.dll',
    'PySide6/qt-plugins/imageformats/qsvg.dll',
    'PySide6/qt-plugins/iconengines/qsvgicon.dll'
)
foreach ($dll in $requiredDlls) {
    if (-not (Test-Path -LiteralPath (Join-Path $dist $dll) -PathType Leaf)) {
        throw "Missing runtime file: $dll"
    }
}
foreach ($directory in 'assets', 'app_icon') {
    foreach ($file in Get-ChildItem -LiteralPath (Join-Path $package $directory) -Recurse -File) {
        $relative = [IO.Path]::GetRelativePath($package, $file.FullName)
        $bundled = Join-Path (Join-Path $dist 'password_studio') $relative
        if ((Get-FileHash -LiteralPath $file.FullName).Hash -ne (Get-FileHash -LiteralPath $bundled).Hash) {
            throw "Bundled resource differs from source: $relative"
        }
    }
}

$bundledLicenses = Join-Path $dist 'licenses'
New-Item -ItemType Directory -Path $bundledLicenses | Out-Null
Copy-Item -LiteralPath $projectNotices.FullName -Destination $dist
Copy-Item -LiteralPath $licenseFiles.FullName -Destination $bundledLicenses
[IO.Compression.ZipFile]::CreateFromDirectory($dist, $zip, 'Optimal', $true)
Write-Output $zip
