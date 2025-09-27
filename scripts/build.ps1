param(
	[switch]$Clean,
	[switch]$Console
)

$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectRoot = Split-Path -Parent $root
Set-Location $projectRoot

if ($Clean) {
	if (Test-Path dist) { Remove-Item -Recurse -Force dist }
	if (Test-Path build) { Remove-Item -Recurse -Force build }
}

# Ensure deps
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
	Write-Error "Python is required on the build machine. Install Python 3.10+ and retry."
}

python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# Ensure Playwright is installed in the build env (hook discovery)
python -m playwright install chromium

# Build with PyInstaller
$entry = "app/main.py"
$exeName = "TestScriptGenerator"

if (-not (Test-Path exports)) { New-Item -ItemType Directory -Path exports | Out-Null }

$windowMode = if ($Console) { "" } else { "--windowed" }

# Clean build dir to avoid stale analysis
if (Test-Path build) { Remove-Item -Recurse -Force build }
if (Test-Path dist) { Remove-Item -Recurse -Force dist }

pyinstaller --noconfirm `
	--clean `
	--onefile `
	--name $exeName `
	$windowMode `
	--add-data "exports;exports" `
	$entry

Write-Host "Build completed. EXE at dist/$exeName.exe"
