import ast
import re
import subprocess
import sys
from pathlib import Path

BANNED_DAY_PATTERN = re.compile(
    r"\bday\s*[-_]\s*(?:\d+|\.{2,}|x)\b|\bday\s+\d+\b|\b365[\s_-]*days?\b",
    re.IGNORECASE,
)
BANNED_TEXT_PATTERN = re.compile(r"\b(?:TODO|FIXME)\b|NotImplementedError")
ALLOWED_MODULES = set(sys.stdlib_module_names) | {"__future__"}


def validate_code(code: str) -> list[str]:
    errors: list[str] = []

    if re.search(r"[^\x00-\x7F]", code):
        errors.append("Found non-ASCII character (emoji, smart quote, or symbol).")

    if BANNED_DAY_PATTERN.search(code):
        errors.append("Found forbidden label like 'DAY-037', 'DAY-...', or '365-day' in code.")

    if BANNED_TEXT_PATTERN.search(code):
        errors.append("Found placeholder marker (TODO/FIXME/NotImplementedError).")

    line_count = len(code.splitlines())
    if line_count < 40 or line_count > 220:
        errors.append(f"Line count {line_count} outside clean utility range (40-220).")

    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return errors + [f"SyntaxError at line {exc.lineno}: {exc.msg}"]

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root not in ALLOWED_MODULES:
                    errors.append(f"Non-stdlib import rejected: {root}")
        elif isinstance(node, ast.ImportFrom) and node.module:
            root = node.module.split(".")[0]
            if root not in ALLOWED_MODULES:
                errors.append(f"Non-stdlib import rejected: {root}")
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            body = node.body
            if len(body) == 1 and isinstance(body[0], ast.Pass):
                errors.append(f"Empty stub function: {node.name}")

    has_main_guard = any(
        isinstance(node, ast.If)
        and isinstance(node.test, ast.Compare)
        and isinstance(node.test.left, ast.Name)
        and node.test.left.id == "__name__"
        for node in tree.body
    )
    if not has_main_guard:
        errors.append("Missing if __name__ == '__main__': guard.")

    return errors


def smoke_test_cli(script_path: Path) -> str | None:
    try:
        result = subprocess.run(
            [sys.executable, str(script_path), "--help"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except subprocess.TimeoutExpired:
        return "CLI timed out on --help (likely waiting for interactive input())."

    if result.returncode != 0:
        return f"--help failed (code {result.returncode}): {result.stderr.strip()}"
    return None