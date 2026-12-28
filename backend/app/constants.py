from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
MAX_REVIEW_SOURCE_LENGTH = 100_000
DEFAULT_AZURE_OPENAI_API_VERSION = "2024-02-01"
DEFAULT_AZURE_OPENAI_CHAT_DEPLOYMENT = "gpt-4o"

REVIEW_CATEGORIES = ("quality", "security", "performance", "maintainability")
REVIEW_SEVERITIES = ("high", "medium", "low")
REVIEW_LANGUAGES = ("python", "javascript", "java")
SOURCE_LANGUAGE_NAMES = {
    ".java": "Java",
    ".js": "JavaScript",
    ".py": "Python",
}
