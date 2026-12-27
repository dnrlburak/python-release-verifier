"""Static import-boundary and execution-sink checks for production modules."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ALLOWED_IMPORTS = {
    "app.py": {"__future__", "argparse", "dataclasses", "http", "json", "pathlib", "verifier"},
    "verifier.py": {"argparse", "collections", "csv", "dataclasses", "difflib", "json", "math", "pathlib", "re"},
    "api.py": {"os", "dataclasses", "pathlib", "httpx", "fastapi", "pydantic", "contracts",
               "controls", "judge", "policy_gate", "verifier"},
    "contracts.py": {"typing", "pydantic"},
    "controls.py": {"collections", "contracts", "verifier"},
    "judge.py": {"httpx", "json", "pathlib", "string", "contracts", "controls"},
    "policy_gate.py": {"asyncio", "contextlib", "json", "pathlib"},
}
EXECUTION_SINKS = {"eval", "exec", "compile", "__import__", "system", "popen", "create_subprocess_shell"}


def audit_source(source, *, filename):
    issues = []
    for node in ast.walk(ast.parse(source, filename=filename)):
        if isinstance(node, ast.Import):
            imports = [item.name for item in node.names]
        elif isinstance(node, ast.ImportFrom):
            imports = [node.module or ""]
        else:
            imports = []
        for module in imports:
            if module.split(".")[0] not in ALLOWED_IMPORTS[filename]:
                issues.append(f"{filename}:{node.lineno}: import outside allowlist: {module}")
        if isinstance(node, ast.Call):
            target = node.func
            name = target.id if isinstance(target, ast.Name) else getattr(target, "attr", "")
            if name in EXECUTION_SINKS:
                issues.append(f"{filename}:{node.lineno}: execution sink: {name}")
    return issues


def main():
    issues = [issue for filename in ALLOWED_IMPORTS
              for issue in audit_source((ROOT / filename).read_text(encoding="utf-8"), filename=filename)]
    if issues:
        raise SystemExit("\n".join(issues))
    print(f"AST checks passed for {len(ALLOWED_IMPORTS)} production modules.")


if __name__ == "__main__":
    main()
