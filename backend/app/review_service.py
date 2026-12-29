from dataclasses import asdict

from .ai_review import AIReviewError, Finding, review_with_ai
from .constants import REVIEW_CATEGORIES
from .reviewer import review_code


def create_review(
    code: str,
    filename: str | None = None,
    use_ai: bool = False,
) -> dict[str, object]:
    findings = review_code(code, filename)
    reviewer = "local-rules"
    note = (
        "Local heuristic checks only; these may miss issues or produce false positives."
    )
    if use_ai:
        findings.extend(review_with_ai(code, filename))
        reviewer = "ai-and-local-rules"
        note = (
            "Local and AI-generated findings are advisory. "
            "Verify suggestions before applying them."
        )
    return {
        "filename": filename,
        "reviewer": reviewer,
        "note": note,
        "summary": {
            "high": sum(finding.severity == "high" for finding in findings),
            "medium": sum(finding.severity == "medium" for finding in findings),
            "low": sum(finding.severity == "low" for finding in findings),
            "total": len(findings),
            "by_category": {
                category: sum(finding.category == category for finding in findings)
                for category in REVIEW_CATEGORIES
            },
        },
        "findings": [asdict(finding) for finding in findings],
    }


__all__ = ["AIReviewError", "create_review"]
