# 门禁入口：一条命令跑完全部可机检的规则。
# 每种语言的规则只在自己的工具里定义，这里只负责按顺序调用、遇错即停：
#   后端  ruff check / ruff format --check / mypy / 体量 / vulture / pytest / import-linter
#   前端  vue-tsc / eslint(含 max-lines) / depcruise / knip / prettier / vitest
#
# 用法：powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check.ps1 [-BackendOnly]
#       -BackendOnly 只后端（.githooks/pre-commit 用；不跳过任何后端步骤）
param([switch]$BackendOnly)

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
function Fail([int]$code) { if ($code -ne 0) { exit $code } }

Step "ruff check"
& $py -m ruff check app tests scripts
Fail $LASTEXITCODE

Step "ruff format --check"
& $py -m ruff format --check app tests scripts
Fail $LASTEXITCODE

Step "mypy"
& $py -m mypy
Fail $LASTEXITCODE

Step "体量（Python：≤300 行/文件、≤50 行/函数；TS/Vue 由 eslint 的 max-lines 管）"
& $py scripts/check_limits.py
Fail $LASTEXITCODE

Step "死代码（vulture，配置在 pyproject 的 [tool.vulture]）"
& $py -m vulture --config pyproject.toml
Fail $LASTEXITCODE

Step "pytest（含硬禁止的机检 tests/test_invariants.py）"
& $py -m pytest
Fail $LASTEXITCODE

Step "import-linter（依赖方向）"
& $lintImports
Fail $LASTEXITCODE

if (-not $BackendOnly) {
  Step "前端：vue-tsc + eslint + depcruise + knip + prettier + vitest"
  Push-Location web
  npm run check
  $webExit = $LASTEXITCODE
  Pop-Location
  Fail $webExit
}

Write-Host ""
Write-Host "check 全绿" -ForegroundColor Green
