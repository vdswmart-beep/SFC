"""KISS checker: files <= 120 lines, functions <= 40 lines with a docstring and type hints,
lines <= 100 characters. Usage: python3 check_rules.py <project folder>"""
import ast
import sys
from pathlib import Path

root = Path(sys.argv[1])
bad = False
for path in sorted(root.rglob("*.py")):
    if any(part in {".venv", "__pycache__"} for part in path.parts):
        continue
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    problems = []
    if len(lines) > 120:
        problems.append(f"file has {len(lines)} lines")
    long_lines = [n for n, line in enumerate(lines, 1) if len(line) > 100]
    if long_lines:
        problems.append(f"lines > 100 chars: {long_lines}")
    funcs = []
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.FunctionDef):
            size = node.end_lineno - node.lineno + 1
            funcs.append((node.name, size))
            if size > 40:
                problems.append(f"{node.name}: {size} lines")
            if ast.get_docstring(node) is None:
                problems.append(f"{node.name}: no docstring")
            args = node.args.args + node.args.kwonlyargs
            if node.returns is None or any(a.annotation is None for a in args):
                problems.append(f"{node.name}: missing type hints")
    print(f"{path.relative_to(root)!s:28} {len(lines):4d} lines | {funcs}")
    for problem in problems:
        print(f"   !! {problem}")
    bad = bad or bool(problems)
print("RULES VIOLATED" if bad else "RULES OK")
