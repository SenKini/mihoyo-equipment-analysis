# 一条命令跑完所有门禁：格式 → 类型 → 体量 → 测试 → 依赖方向 → 前端。
# 用法：powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check.ps1 [-Fast]
#       -Fast 只跑后端 lint + 测试（给 pre-commit 用）
param([switch]$Fast)

$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
# PS 5.1 默认按控制台代码页解码子进程输出，python / lint-imports 的 UTF-8 中文会乱码
if ($PSVersionTable.PSVersion.Major -le 5) {
  $env:PYTHONIOENCODING = "utf-8"
  try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }
}

# Windows 用 .venv/Scripts，CI（Linux）用 .venv/bin
if (Test-Path ".venv/Scripts/python.exe") {
  $py = ".\\.venv\\Scripts\\python.exe"
  $lintImports = ".\\.venv\\Scripts\\lint-imports.exe"
} else {
  $py = ".venv/bin/python"
  $lintImports = ".venv/bin/lint-imports"
}

function Step([string]$name) { Write-Host ""; Write-Host "== $name ==" -ForegroundColor Cyan }

Step "1/6 ruff check"
& $py -m ruff check app tests scripts
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Step "2/6 ruff format --check"
& $py -m ruff format --check app tests scripts
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

if (-not $Fast) {
  Step "3/6 mypy"
  & $py -m mypy
  if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

Step "4/6 体量（≤300 行/文件、≤50 行/函数、复杂度≤10 由 ruff C901 管）"
& $py scripts/check_limits.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Step "5/6 pytest"
& $py -m pytest
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Step "6/6 import-linter（依赖方向）"
& $lintImports
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

if (-not $Fast) {
  Step "web: vue-tsc + eslint + depcruise + prettier + vitest"
  Push-Location web
  npm run check
  $webExit = $LASTEXITCODE
  Pop-Location
  if ($webExit -ne 0) { exit $webExit }
}

Write-Host ""
Write-Host "check 全绿" -ForegroundColor Green