import ast
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field, field_validator

from .ai_review import AIReviewError, ai_is_configured
from .constants import MAX_REVIEW_SOURCE_LENGTH, SOURCE_LANGUAGE_NAMES
from .review_service import create_review as review_source
from .reviewer import RulesConfigurationError

MAX_UPLOAD_BYTES = MAX_REVIEW_SOURCE_LENGTH * 4
SUPPORTED_SOURCE_EXTENSIONS = frozenset(SOURCE_LANGUAGE_NAMES)


class ReviewRequest(BaseModel):
    code: str = Field(min_length=1, max_length=MAX_REVIEW_SOURCE_LENGTH)
    filename: str | None = Field(default=None, max_length=255)
    use_ai: bool = False

    @field_validator("code")
    @classmethod
    def reject_blank_code(cls, code: str) -> str:
        if not code.strip():
            raise ValueError("Code must not be blank.")
        return code


def _create_review(code: str, filename: str | None, use_ai: bool) -> dict[str, object]:
    if filename is not None and Path(filename).suffix.lower() not in SUPPORTED_SOURCE_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail="Unsupported file type. Submit a .py, .js, or .java source file.",
        )
    extension = Path(filename).suffix.lower() if filename else ".py"
    if extension == ".py":
        try:
            ast.parse(code, filename=filename or "<submitted>")
        except SyntaxError as error:
            line = f" on line {error.lineno}" if error.lineno else ""
            raise HTTPException(
                status_code=422,
                detail=f"The submitted code has invalid Python syntax{line}.",
            ) from error

    if use_ai and not ai_is_configured():
        raise HTTPException(
            status_code=503,
            detail=(
                "AI provider settings are incomplete. Check your .env "
                "configuration."
            ),
        )
    try:
        return review_source(code, filename, use_ai)
    except AIReviewError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    except RulesConfigurationError as error:
        raise HTTPException(status_code=500, detail=str(error)) from error


def create_app() -> FastAPI:
    app = FastAPI(
        title="GEN AI Code Review Assistant",
        description=(
            "Review Python source code for quality, security, performance, and "
            "maintainability issues. AI reviews are opt-in per request."
        ),
        version="0.1.0",
    )

    @app.post("/api/reviews")
    def create_review(request: ReviewRequest) -> dict[str, object]:
        return _create_review(request.code, request.filename, request.use_ai)

    @app.post("/api/reviews/upload")
    async def create_review_from_upload(
        file: UploadFile = File(...),
        use_ai: bool = Form(default=False),
    ) -> dict[str, object]:
        filename = file.filename
        if not filename or len(filename) > 255:
            raise HTTPException(
                status_code=400,
                detail="A valid source filename is required.",
            )
        if Path(filename).suffix.lower() not in SUPPORTED_SOURCE_EXTENSIONS:
            raise HTTPException(
                status_code=415,
                detail="Unsupported file type. Upload a .py, .js, or .java file.",
            )

        content = await file.read(MAX_UPLOAD_BYTES + 1)
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"Uploaded files must not exceed {MAX_REVIEW_SOURCE_LENGTH} characters.",
            )
        if not content.strip():
            raise HTTPException(
                status_code=422,
                detail="The uploaded file contains no code for analysis.",
            )
        try:
            code = content.decode("utf-8-sig")
        except UnicodeDecodeError as error:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is unreadable; expected UTF-8 source text.",
            ) from error
        if not code.strip():
            raise HTTPException(
                status_code=422,
                detail="The uploaded file contains no code for analysis.",
            )
        if len(code) > MAX_REVIEW_SOURCE_LENGTH:
            raise HTTPException(
                status_code=413,
                detail=f"Uploaded files must not exceed {MAX_REVIEW_SOURCE_LENGTH} characters.",
            )

        return _create_review(code, filename, use_ai)

    return app


app = create_app()
