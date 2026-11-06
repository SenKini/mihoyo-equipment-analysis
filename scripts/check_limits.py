"""体量门禁：单文件 ≤300 行、单函数/方法 ≤50 行。

ruff 的 C901 管圈复杂度，行数上限 ruff 没有，只能自己数。
默认只扫 app/、tests/ 与根目录 main.py（产品代码）；scripts/ 是本地工具，含 vendored 的
degradation_report.py，不计入产品体量，需要时显式传路径。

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


def function_span(node: ast.AST) -> int:
    end = getattr(node, "end_lineno", None) or getattr(node, "lineno", 0)
    return end - getattr(node, "lineno", 0) + 1


def check(path: Path, max_file: int, max_func: int) -> list[str]:
    problems: list[str] = []
    text = path.read_text(encoding="utf-8-sig")  # 容忍带 BOM 的脚本/文件
    lines = text.count("\n") + (0 if text.endswith("\n") or not text else 1)
    if lines > max_file:
        problems.append(f"{path}: 文件 {lines} 行 > {max_file}")

    tree = ast.parse(text)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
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
