# Sets up the project environment in one go:
#   1. creates .venv if it is missing
#   2. installs dev requirements
#   3. installs this project in editable mode, so imports always resolve
#
# Usage (from the project folder):  .\setup_env.ps1
# Run it again any time requirements change. It is safe to re-run.

$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

$python = ".\.venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    Write-Host "Creating .venv ..." -ForegroundColor Cyan
    py -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "py -m venv .venv failed with exit code $LASTEXITCODE." }
}

Write-Host "Upgrading pip ..." -ForegroundColor Cyan
& $python -m pip install --upgrade pip --quiet
if ($LASTEXITCODE -ne 0) { throw "python -m pip install --upgrade pip failed with exit code $LASTEXITCODE." }

if (Test-Path "requirements-dev.txt") {
    Write-Host "Installing requirements-dev.txt ..." -ForegroundColor Cyan
    & $python -m pip install -r requirements-dev.txt --quiet
    if ($LASTEXITCODE -ne 0) { throw "python -m pip install -r requirements-dev.txt failed with exit code $LASTEXITCODE." }
} elseif (Test-Path "requirements.txt") {
    Write-Host "Installing requirements.txt ..." -ForegroundColor Cyan
    & $python -m pip install -r requirements.txt --quiet
    if ($LASTEXITCODE -ne 0) { throw "python -m pip install -r requirements.txt failed with exit code $LASTEXITCODE." }
}

if (Select-String -Path "pyproject.toml" -Pattern "^\[build-system\]" -Quiet) {
    Write-Host "Installing project in editable mode ..." -ForegroundColor Cyan
    & $python -m pip install -e . --quiet
    if ($LASTEXITCODE -ne 0) { throw "python -m pip install -e . failed with exit code $LASTEXITCODE." }
}

Write-Host ""
Write-Host "Done. Interpreter: $((Resolve-Path $python).Path)" -ForegroundColor Green
Write-Host "In VS Code: Ctrl+Shift+P > Python: Select Interpreter > .venv (if not picked already)"
