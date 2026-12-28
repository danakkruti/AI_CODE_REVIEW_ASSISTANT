"""Lightweight local checks used alongside the AI reviewer."""

from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re

from .constants import (
    PROJECT_ROOT,
    REVIEW_CATEGORIES,
    REVIEW_LANGUAGES,
    REVIEW_SEVERITIES,
)

CODING_STANDARDS_PATH = PROJECT_ROOT / "coding_standards.json"


@dataclass(frozen=True)
class Finding:
    category: str
    severity: str
    line: int
    message: str
    suggestion: str


@dataclass(frozen=True)
class CodingRule:
    id: str
    category: str
    severity: str
    pattern: re.Pattern[str]
    message: str
    suggestion: str
    ignore_pattern: re.Pattern[str] | None = None
    ignore_group: int | None = None


class RulesConfigurationError(Exception):
    """Raised when the coding standards file is missing or invalid."""


def load_coding_standards() -> tuple[CodingRule, ...]:
    try:
        with Path(CODING_STANDARDS_PATH).open(encoding="utf-8") as standards_file:
            standards = json.load(standards_file)
    except OSError as error:
        raise RulesConfigurationError(
            f"Unable to read coding standards file '{CODING_STANDARDS_PATH}'."
        ) from error
    except json.JSONDecodeError as error:
        raise RulesConfigurationError(
            f"Coding standards file '{CODING_STANDARDS_PATH}' is not valid JSON."
        ) from error

    if (
        not isinstance(standards, dict)
        or not isinstance(standards.get("languages"), list)
        or not standards["languages"]
        or any(language not in REVIEW_LANGUAGES for language in standards["languages"])
        or not isinstance(standards.get("rules"), list)
    ):
        raise RulesConfigurationError(
            "Coding standards must declare supported languages and contain a rules array."
        )

    rules: list[CodingRule] = []
    for index, item in enumerate(standards["rules"], start=1):
        if not isinstance(item, dict):
            raise RulesConfigurationError(f"Coding standard rule {index} is invalid.")

        rule_id = item.get("id")
        category = item.get("category")
        severity = item.get("severity")
        pattern = item.get("pattern")
        message = item.get("message")
        suggestion = item.get("suggestion")
        if (
            not isinstance(rule_id, str)
            or not rule_id.strip()
            or category not in REVIEW_CATEGORIES
            or severity not in REVIEW_SEVERITIES
            or not isinstance(pattern, str)
            or not isinstance(message, str)
            or not message.strip()
            or not isinstance(suggestion, str)
            or not suggestion.strip()
        ):
            raise RulesConfigurationError(
                f"Coding standard rule {index} has missing or invalid fields."
            )

        ignore_pattern = item.get("ignore_pattern")
        ignore_group = item.get("ignore_group")
        if (ignore_pattern is None) != (ignore_group is None):
            raise RulesConfigurationError(
                f"Coding standard rule '{rule_id}' must define both "
                "ignore_pattern and ignore_group."
            )
        if ignore_pattern is not None and (
            not isinstance(ignore_pattern, str)
            or isinstance(ignore_group, bool)
            or not isinstance(ignore_group, int)
        ):
            raise RulesConfigurationError(
                f"Coding standard rule '{rule_id}' has invalid ignore fields."
            )

        try:
            compiled_pattern = re.compile(pattern)
            compiled_ignore_pattern = (
                re.compile(ignore_pattern) if ignore_pattern is not None else None
            )
        except re.error as error:
            raise RulesConfigurationError(
                f"Coding standard rule '{rule_id}' contains an invalid regex."
            ) from error

        if ignore_group is not None and not 1 <= ignore_group <= compiled_pattern.groups:
            raise RulesConfigurationError(
                f"Coding standard rule '{rule_id}' has an invalid ignore_group."
            )
        rules.append(
            CodingRule(
                id=rule_id,
                category=category,
                severity=severity,
                pattern=compiled_pattern,
                message=message.strip(),
                suggestion=suggestion.strip(),
                ignore_pattern=compiled_ignore_pattern,
                ignore_group=ignore_group,
            )
        )

    return tuple(rules)


def review_code(code: str) -> list[Finding]:
    """Run lightweight checks locally; these are not a substitute for expert review."""
    findings: list[Finding] = []
    rules = load_coding_standards()

    for line_number, line in enumerate(code.splitlines(), start=1):
        stripped = line.lstrip()
        if stripped.startswith(("#", "//", "/*", "*")):
            continue

        for rule in rules:
            match = rule.pattern.search(line)
            if match is None:
                continue
            if (
                rule.ignore_pattern is not None
                and rule.ignore_group is not None
                and rule.ignore_pattern.search(match.group(rule.ignore_group))
            ):
                continue
            findings.append(
                Finding(
                    rule.category,
                    rule.severity,
                    line_number,
                    rule.message,
                    rule.suggestion,
                )
            )

    return findings


def summarize_findings(findings: list[Finding]) -> dict[str, object]:
    return {
        "high": sum(f.severity == "high" for f in findings),
        "medium": sum(f.severity == "medium" for f in findings),
        "low": sum(f.severity == "low" for f in findings),
        "total": len(findings),
        "by_category": {
            category: sum(f.category == category for f in findings)
            for category in REVIEW_CATEGORIES
        },
    }


def finding_dict(finding: Finding) -> dict[str, object]:
    return asdict(finding)
