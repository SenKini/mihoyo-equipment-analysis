# 构建单文件 exe：前端 dist → PyInstaller onefile。
# 用法：powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build.ps1
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

if ($PSVersionTable.PSVersion.Major -le 5) {
  $env:PYTHONIOENCODING = "utf-8"
  try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }
}

if (Test-Path ".venv/Scripts/python.exe") { $py = ".\.venv\Scripts\python.exe" } else { $py = ".venv/bin/python" }

# esbuild 删不掉系统 TEMP 下的临时文件（Access is denied），把 TEMP 指到工作区内
$tmp = Join-Path (Get-Location) ".tmp"
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
$env:TEMP = $tmp
$env:TMP = $tmp

Write-Host "== 1/3 前端构建 ==" -ForegroundColor Cyan
Push-Location web
npm run build
$webExit = $LASTEXITCODE
Pop-Location
if ($webExit -ne 0) { exit $webExit }

Write-Host "== 2/3 清理旧产物 ==" -ForegroundColor Cyan
Remove-Item -Recurse -Force build, dist -ErrorAction SilentlyContinue

Write-Host "== 3/3 PyInstaller ==" -ForegroundColor Cyan
& $py -m PyInstaller --noconfirm --clean ledger.spec
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host ""
Write-Host ("done: " + (Join-Path (Get-Location) "dist")) -ForegroundColor Green
