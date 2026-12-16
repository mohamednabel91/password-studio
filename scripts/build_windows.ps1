#Requires -Version 7.2

[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [string]$Python,

    [Parameter(Mandatory)]
    [string]$OutputDir,

    [Parameter(Mandatory)]
    [string]$LicenseDir,

    [string]$VcRedistDir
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
    'CPython-3.15.2-license-and-acknowledgements.txt', 'CPython-HACL.txt',
    'CPython-XZ-Utils.txt',
    'OpenSSL-LICENSE.txt', 'OpenSSL-NOTICE.txt',
    'Microsoft-VC-Redist.txt', 'Nuitka-LICENSE.txt', 'Nuitka-LICENSE-RUNTIME.txt',
    'Nuitka-NOTICE.txt', 'Nuitka-python_hacl.txt', 'Nuitka-zstd.txt'
)
foreach ($name in $requiredLicenses) {
    $path = Join-Path $licensePath $name
    if (-not (Test-Path -LiteralPath $path -PathType Leaf) -or (Get-Item -LiteralPath $path).Length -eq 0) {
        throw "Expected a nonempty license text: $name"
    }
}
$licenseFiles = Get-ChildItem -LiteralPath $licensePath -File -Filter '*.txt'

# Nuitka copies the VC++ runtimes from CPython and shiboken6. Replace every
# bundled copy with the unmodified Microsoft REDIST file so the package ships
# a single, redistributable source for all of them.
$vcRuntimeDlls = @(
    'msvcp140.dll', 'msvcp140_1.dll', 'msvcp140_2.dll', 'msvcp140_atomic_wait.dll',
    'msvcp140_codecvt_ids.dll', 'vcruntime140.dll', 'vcruntime140_1.dll',
    'vcruntime140_threads.dll', 'concrt140.dll', 'vccorlib140.dll'
)
$requiredVcRuntimeDlls = @(
    'msvcp140.dll', 'msvcp140_1.dll', 'msvcp140_2.dll', 'msvcp140_codecvt_ids.dll',
    'vcruntime140.dll', 'vcruntime140_1.dll'
)
$vcRedistFileVersion = '14.52.37029.0'
if (-not $VcRedistDir) {
    $vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio/Installer/vswhere.exe'
    if (-not (Test-Path -LiteralPath $vswhere -PathType Leaf)) {
        throw 'vswhere.exe was not found. Pass -VcRedistDir with the x64 Microsoft.VC145.CRT folder.'
    }
    $install = & $vswhere -latest -products * -property installationPath
    $install = ($install | Select-Object -First 1)
    if ($LASTEXITCODE -ne 0 -or -not $install) {
        throw 'No Visual Studio installation was found. Install the MSVC x64 toolset or pass -VcRedistDir.'
    }
    $VcRedistDir = Join-Path $install 'VC/Redist/MSVC/14.52.37025/x64/Microsoft.VC145.CRT'
}
if (-not (Test-Path -LiteralPath $VcRedistDir -PathType Container)) {
    throw "Microsoft Visual C++ REDIST folder was not found: $VcRedistDir"
}
$vcRedistPath = (Get-Item -LiteralPath $VcRedistDir).FullName
$vcRedistHashes = @{}
foreach ($name in $vcRuntimeDlls) {
    $source = Join-Path $vcRedistPath $name
    if (Test-Path -LiteralPath $source -PathType Leaf) {
        $fileVersion = "$((Get-Item -LiteralPath $source).VersionInfo.FileVersion)".Trim()
        if ($fileVersion -ne $vcRedistFileVersion) {
            throw "Microsoft Visual C++ REDIST file $name has file version '$fileVersion' instead of $vcRedistFileVersion."
        }
        $vcRedistHashes[$name] = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
    }
}
foreach ($name in $requiredVcRuntimeDlls) {
    if (-not $vcRedistHashes.ContainsKey($name)) {
        throw "Microsoft Visual C++ REDIST file is missing: $(Join-Path $vcRedistPath $name)"
    }
}

# Install the pinned build requirements with hashes enabled so a changed or
# substituted wheel or sdist fails the build instead of entering the EXE.
$buildRequirements = Join-Path $repo 'requirements-build.txt'
& $pythonPath -I -m pip install --require-hashes --no-input --disable-pip-version-check --requirement $buildRequirements
if ($LASTEXITCODE -ne 0) {
    throw 'Installing the pinned build requirements with --require-hashes failed.'
}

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
    # The app imports QtCore, QtGui and QtWidgets only. Drop the Qt network and
    # TLS stack, the OpenSSL libraries, the OpenSSL backed CPython extensions
    # and the remote debugging helper to keep the shipped surface minimal.
    '--nofollow-import-to=PySide6.QtNetwork'
    '--nofollow-import-to=ssl'
    '--nofollow-import-to=_ssl'
    '--nofollow-import-to=_hashlib'
    '--nofollow-import-to=_remote_debugging'
    '--noinclude-qt-plugins=tls'
    '--noinclude-dlls=*libssl-3.dll'
    '--noinclude-dlls=*libcrypto-3.dll'
    # Pin the installed MSVC toolset (Visual Studio 18 Community, MSVC 14.52
    # / toolset 14.5) so the build does not silently change with the machine.
    '--msvc=14.5'
    '--include-windows-runtime-dlls=yes'
    '--windows-console-mode=disable'
    '--product-name=Password Studio'
    '--file-description=Password Studio'
    '--company-name=Mohamed Nabel'
    '--copyright=(c) 2026 Mohamed Nabel'
    '--product-version=1.2.0'
    '--file-version=1.2.0'
    "--windows-icon-from-ico=$icon"
    # Also ships the passphrase word list in assets/wordlist.
    "--include-data-dir=$package/assets=password_studio/assets"
    "--include-data-dir=$package/app_icon=password_studio/app_icon"
    "--include-data-dir=$package/brand=password_studio/brand"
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
$excludedFileNames = @(
    'qt6network.dll', 'qtnetwork.pyd', 'libssl-3.dll', 'libcrypto-3.dll',
    'ssl.pyd', '_ssl.pyd', '_hashlib.pyd', '_remote_debugging.pyd'
)
$excludedFiles = $files | Where-Object {
    $excludedFileNames -contains $_.Name.ToLowerInvariant() -or
    $_.FullName -match '[\\/]qt-plugins[\\/]tls[\\/]'
}
if ($excludedFiles) {
    throw "Excluded network, TLS or OpenSSL files remain in the distribution: $($excludedFiles.FullName -join ', ')"
}
$excludedModules = $compilation.'nuitka-compilation-report'.module | Where-Object {
    $_.name -match '^(PySide6\.QtNetwork|ssl|_ssl|_hashlib|_remote_debugging)$'
}
if ($excludedModules) {
    throw "Excluded modules remain in the compilation report: $($excludedModules.name -join ', ')"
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
$bundledVcRuntimes = @(Get-ChildItem -LiteralPath $dist -Recurse -File | Where-Object {
    $vcRuntimeDlls -contains $_.Name.ToLowerInvariant()
})
if (-not $bundledVcRuntimes) {
    throw 'Nuitka bundled no Microsoft VC++ runtime DLLs to replace from REDIST.'
}
foreach ($file in $bundledVcRuntimes) {
    $name = $file.Name.ToLowerInvariant()
    if (-not $vcRedistHashes.ContainsKey($name)) {
        throw "Unexpected Microsoft VC++ runtime DLL in the distribution: $($file.FullName)"
    }
    Copy-Item -LiteralPath (Join-Path $vcRedistPath $name) -Destination $file.FullName -Force
}
foreach ($file in Get-ChildItem -LiteralPath $dist -Recurse -File | Where-Object {
    $vcRuntimeDlls -contains $_.Name.ToLowerInvariant()
}) {
    $name = $file.Name.ToLowerInvariant()
    $relative = [IO.Path]::GetRelativePath($dist, $file.FullName)
    if ($vcRedistHashes[$name] -ne (Get-FileHash -LiteralPath $file.FullName).Hash) {
        throw "Microsoft VC++ runtime DLL does not match REDIST: $relative"
    }
}
foreach ($directory in 'assets', 'app_icon', 'brand') {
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
foreach ($name in $requiredLicenses) {
    $bundled = Join-Path $bundledLicenses $name
    if (-not (Test-Path -LiteralPath $bundled -PathType Leaf)) {
        throw "Bundled license text is missing: licenses/$name"
    }
    if ((Get-Item -LiteralPath $bundled).Length -eq 0) {
        throw "Bundled license text is empty: licenses/$name"
    }
}
[IO.Compression.ZipFile]::CreateFromDirectory($dist, $zip, 'Optimal', $true)
Write-Output $zip
