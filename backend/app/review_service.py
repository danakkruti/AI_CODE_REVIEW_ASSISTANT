from .ai_review import AIReviewError, review_with_ai
from .reviewer import finding_dict, review_code, summarize_findings


def create_review(
    code: str,
    filename: str | None = None,
    use_ai: bool = False,
) -> dict[str, object]:
    findings = review_code(code)
    reviewer = "local-rules"
    note = "Local heuristic checks only; these may miss issues or produce false positives."
    if use_ai:
        findings.extend(review_with_ai(code, filename))
        reviewer = "ai-and-local-rules"
        note = (
            "AI-generated findings are not guaranteed to be correct. "
            "Verify suggestions before applying them."
        )
    return {
        "filename": filename,
        "reviewer": reviewer,
        "note": note,
        "summary": summarize_findings(findings),
        "findings": [finding_dict(finding) for finding in findings],
    }


__all__ = ["AIReviewError", "create_review"]
