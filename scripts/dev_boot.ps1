Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot | Resolve-Path | Select-Object -ExpandProperty Path
Set-Location $root

Write-Host "[dev] Checking for Python 3.11..." -ForegroundColor Cyan
$pyList = try { & py -0p } catch { '' }
if (-not ($pyList -match '3\.11')) {
  Write-Error "Python 3.11 not found by 'py -0p'. Please install Python 3.11 x64 and re-run."
  exit 1
}

if (-not (Test-Path .venv)) {
  Write-Host "[dev] Creating virtualenv (.venv) with Python 3.11" -ForegroundColor Cyan
  & py -3.11 -m venv .venv
}

Write-Host "[dev] Activating venv and installing dependencies" -ForegroundColor Cyan
. .\.venv\Scripts\Activate.ps1
python -m pip install -U pip wheel setuptools | Out-Host
pip install -r requirements.txt | Out-Host

Write-Host "[dev] Generating ephemeral Ed25519 keys" -ForegroundColor Cyan
$json = python -c "from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey; import base64, json; sk=Ed25519PrivateKey.generate(); pk=sk.public_key(); print(json.dumps({'priv': base64.b64encode(sk.private_bytes_raw()).decode(),'pub': base64.b64encode(pk.public_bytes_raw()).decode()}))"
$obj = $json | ConvertFrom-Json

New-Item -ItemType Directory -Force -Path .\data | Out-Null

$env:DATA_DIR = (Resolve-Path .\data).Path
$env:QR_BASE_URL = "http://127.0.0.1:8000/verify"
$env:ED25519_PRIVATE_KEY_B64 = $obj.priv
$env:REVIEWER_PUBKEY_B64 = $obj.pub
$env:ED25519_KEY_ID = "dev-001"

Write-Host "[dev] Launching backend server terminal" -ForegroundColor Cyan
Start-Process -FilePath "powershell.exe" -WorkingDirectory $root -ArgumentList @(
  '-NoExit',
  '-Command',
  ".\\.venv\\Scripts\\Activate.ps1; `n$env:DATA_DIR='$($env:DATA_DIR)'; `n$env:QR_BASE_URL='$($env:QR_BASE_URL)'; `n$env:ED25519_PRIVATE_KEY_B64='$($env:ED25519_PRIVATE_KEY_B64)'; `n$env:REVIEWER_PUBKEY_B64='$($env:REVIEWER_PUBKEY_B64)'; `n$env:ED25519_KEY_ID='$($env:ED25519_KEY_ID)'; `nuvicorn api.main:app --host 127.0.0.1 --port 8000 --reload"
)

Write-Host "[dev] Launching tools terminal (dummy pack + smoke ready)" -ForegroundColor Cyan
Start-Process -FilePath "powershell.exe" -WorkingDirectory $root -ArgumentList @(
  '-NoExit',
  '-Command',
  ".\\.venv\\Scripts\\Activate.ps1; `n$env:DATA_DIR='$($env:DATA_DIR)'; `n$env:QR_BASE_URL='$($env:QR_BASE_URL)'; `n$env:ED25519_PRIVATE_KEY_B64='$($env:ED25519_PRIVATE_KEY_B64)'; `n$env:REVIEWER_PUBKEY_B64='$($env:REVIEWER_PUBKEY_B64)'; `n$env:ED25519_KEY_ID='$($env:ED25519_KEY_ID)'; `npython scripts\\make_dummy_pack.py; `nWrite-Host 'Open http://127.0.0.1:8000 (UI) or /docs (Swagger)'; `nWrite-Host 'Run: python scripts\\smoke.py'"
)

Write-Host "[dev] Ready. Two terminals opened. If a window didn’t appear, check ExecutionPolicy or allow PowerShell scripts." -ForegroundColor Green


