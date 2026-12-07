# Builds ../Buyer-Track-front and copies the result into ./static,
# so the FastAPI server serves the whole platform on one address.
$ErrorActionPreference = 'Stop'
$back = $PSScriptRoot
$front = Join-Path $back '..\Buyer-Track-front'
Push-Location $front
try {
  if (-not (Test-Path node_modules)) { npm install }
  npm run build
} finally { Pop-Location }
$static = Join-Path $back 'static'
if (Test-Path $static) { Remove-Item -Recurse -Force $static }
Copy-Item -Recurse (Join-Path $front 'dist') $static
Write-Host "Frontend copied to $static"
