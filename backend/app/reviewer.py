import ast
from dataclasses import asdict, dataclass
from pathlib import Path
import re


@dataclass(frozen=True)
class Finding:
    category: str
    severity: str
    line: int
    message: str
    suggestion: str


def _duplicate_blocks(code: str) -> list[Finding]:
    lines = [
        (number, re.sub(r"\s+", " ", line.strip()))
        for number, line in enumerate(code.splitlines(), start=1)
        if line.strip()
    ]
    seen: dict[tuple[str, ...], int] = {}
    findings: list[Finding] = []
    for index in range(len(lines) - 2):
        block = tuple(text for _, text in lines[index:index + 3])
        first = seen.get(block)
        if first is not None and index - first >= 3:
            findings.append(
                Finding(
                    "maintainability",
                    "low",
                    lines[index][0],
                    f"Possible duplicate code block; similar code starts on line {lines[first][0]}.",
                    "Extract the repeated logic into a shared function or helper.",
                )
            )
            seen[block] = index
        elif first is None:
            seen[block] = index
    return findings


def _python_findings(code: str) -> list[Finding]:
    try:
        tree = ast.parse(code)
    except SyntaxError as error:
        line = error.lineno or 1
        column = f" (column {error.offset})" if error.offset else ""
        return [
            Finding(
                "quality",
                "high",
                line,
                f"Python syntax error: {error.msg}{column}.",
                "Check the indicated line and nearby code for missing punctuation, delimiters, or indentation.",
            )
        ]

    findings: list[Finding] = []
    snake_case = re.compile(r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)*$")
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if not node.name.startswith("__") and not snake_case.fullmatch(node.name):
                findings.append(
                    Finding("maintainability", "medium", node.lineno,
                            f"Function name '{node.name}' does not follow snake_case naming.",
                            "Rename the function using a clear, descriptive snake_case name.")
                )
            args = list(node.args.posonlyargs) + list(node.args.args) + list(node.args.kwonlyargs)
            if len(args) > 5:
                findings.append(
                    Finding("maintainability", "medium", node.lineno,
                            f"Function '{node.name}' has too many parameters ({len(args)}).",
                            "Group related values or use a data object.")
                )
            if node.end_lineno and node.end_lineno - node.lineno + 1 > 50:
                findings.append(
                    Finding("maintainability", "medium", node.lineno,
                            f"Function '{node.name}' is longer than 50 lines.",
                            "Split it into smaller, single-purpose functions.")
                )
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            if node.id.lower() in {"foo", "bar", "baz", "tmp", "temp", "var", "obj", "stuff"}:
                findings.append(
                    Finding("maintainability", "low", node.lineno,
                            f"Variable name '{node.id}' is unclear.",
                            "Rename the variable to describe its purpose.")
                )
    return findings


def review_code(code: str, filename: str | None = None) -> list[Finding]:
    findings = _duplicate_blocks(code)
    extension = Path(filename).suffix.lower() if filename else ""
    if extension in ("", ".py"):
        findings.extend(_python_findings(code))

    for number, line in enumerate(code.splitlines(), start=1):
        if re.search(r"\b(?:TODO|FIXME)\b", line, re.IGNORECASE):
            findings.append(
                Finding("maintainability", "low", number,
                        "A TODO or FIXME marker indicates unfinished work.",
                        "Resolve the marked work or track it in the issue tracker.")
            )
        if len(line.expandtabs(4)) > 120:
            findings.append(
                Finding("maintainability", "low", number,
                        "This line is longer than 120 characters.",
                        "Break the line into smaller statements.")
            )
    return findings


def summarize_findings(findings: list[Finding]) -> dict[str, object]:
    return {
        "high": sum(finding.severity == "high" for finding in findings),
        "medium": sum(finding.severity == "medium" for finding in findings),
        "low": sum(finding.severity == "low" for finding in findings),
        "total": len(findings),
    }


def finding_dict(finding: Finding) -> dict[str, object]:
    return asdict(finding)
