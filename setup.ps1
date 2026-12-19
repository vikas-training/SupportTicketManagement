$ErrorActionPreference = "Stop"

$projectRoot = $PSScriptRoot
$venvPath = Join-Path $projectRoot ".venv"
$venvPython = Join-Path $venvPath "Scripts\python.exe"

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw "Python was not found on PATH. Install Python 3 and reopen PowerShell."
}

if (-not (Test-Path $venvPython)) {
    Write-Host "Creating virtual environment at $venvPath..."
    python -m venv $venvPath
}

if (-not (Test-Path $venvPython)) {
    throw "Virtual environment creation failed."
}

Write-Host "Upgrading pip in the virtual environment..."
& $venvPython -m pip install --upgrade pip

$requirements = Join-Path $projectRoot "requirements.txt"
if (-not (Test-Path $requirements)) {
    throw "requirements.txt was not found in $projectRoot."
}

Write-Host "Installing dependencies into the virtual environment..."
& $venvPython -m pip install -r $requirements

Write-Host ""
Write-Host "Setup complete. Activate it with:"
Write-Host "  .\.venv\Scripts\Activate.ps1"
