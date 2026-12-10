"""体量门禁：单文件 ≤300 行、单函数 ≤50 行（只扫 Python）。

两条规则各归各的工具：
- Python 行数：ruff 没有行数规则，只能在这里数（函数跨度用 ast 精确取）；
- TS / Vue 行数与函数行数：eslint 的 `max-lines` / `max-lines-per-function` 管
  （web/eslint.config.js）。
同一件事不写两遍，谁的语言谁负责。

扫描产品代码：app/、tests/ 与根目录 main.py。scripts/ 是本地工具，不计入产品体量，
需要时显式传路径。

用法：python scripts/check_limits.py [--max-file 300] [--max-func 50] [paths...]
"""

from __future__ import annotations

import argparse
import ast
import sys
from pathlib import Path

SKIP_DIRS = {".venv", "node_modules", "dist", "build", "__pycache__", ".git"}


def iter_py_files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*.py") if not any(part in SKIP_DIRS for part in p.parts))


def count_lines(text: str) -> int:
    return text.count("\n") + (0 if text.endswith("\n") or not text else 1)


def function_span(node: ast.AST) -> int:
    end = getattr(node, "end_lineno", None) or getattr(node, "lineno", 0)
    return end - getattr(node, "lineno", 0) + 1


def check(path: Path, max_file: int, max_func: int) -> list[str]:
    text = path.read_text(encoding="utf-8-sig")  # 容忍带 BOM 的脚本/文件
    lines = count_lines(text)
    problems = [f"{path}: 文件 {lines} 行 > {max_file}"] if lines > max_file else []
    for node in ast.walk(ast.parse(text)):
        if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        span = function_span(node)
        if span > max_func:
            problems.append(f"{path}:{node.lineno} 函数 {node.name} {span} 行 > {max_func}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-file", type=int, default=300)
    parser.add_argument("--max-func", type=int, default=50)
    parser.add_argument("paths", nargs="*", default=["app", "tests", "main.py"])
    args = parser.parse_args()

    problems: list[str] = []
    scanned = 0
    for raw in args.paths:
        root = Path(raw)
        if not root.exists():
            continue
        files = [root] if root.is_file() else iter_py_files(root)
        for path in files:
            scanned += 1
            problems.extend(check(path, args.max_file, args.max_func))

    if problems:
        print(f"体量门禁未通过（扫描 {scanned} 个文件）：", file=sys.stderr)
        for p in problems:
            print("  - " + p, file=sys.stderr)
        return 1
    print(f"体量门禁通过（{scanned} 个文件，≤{args.max_file} 行/文件、≤{args.max_func} 行/函数）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
