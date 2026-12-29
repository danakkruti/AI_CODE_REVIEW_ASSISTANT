# AI Code Review Assistant

A local-first FastAPI and React application for reviewing Python, JavaScript,
and Java source code. It combines deterministic local checks with optional
AI-powered findings from OpenAI, Azure OpenAI, or an OpenAI-compatible API.

## Features

- Paste source code or upload a `.py`, `.js`, or `.java` file.
- Run local review without provider credentials.
- Optionally combine local findings with AI-generated findings.
- Detect Python syntax errors.
- Detect duplicate code blocks.
- Detect poor Python function names and unclear variable names.
- Report excessive parameter counts and long Python functions.
- Detect TODO/FIXME markers and overlong lines.
- Return finding category, severity, line number, message, and suggestion.
- View summary counts for severity and category.

## Requirements

- Windows with PowerShell
- Python 3.11 or newer
- Optional AI provider API credentials

## Installation

From the project root:

```powershell
py -3.11 -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -e .
```

## Run the Application

Start the FastAPI server:

```powershell
python -m uvicorn backend.app.main:app --reload
```

Keep this terminal running.

- Browser interface: http://127.0.0.1:8000
- Swagger API documentation: http://127.0.0.1:8000/docs
- OpenAPI JSON: http://127.0.0.1:8000/openapi.json

The browser loads React 18 from jsDelivr, so an internet connection is needed
for React assets.

## Local Review

Local review requires no `.env` configuration. It is the default for API
requests and the browser interface.

Verify local review with PowerShell:

```powershell
$body = @{
  filename = "broken.py"
  code = "def broken(:"
  use_ai = $false
} | ConvertTo-Json

Invoke-RestMethod `
  -Uri "http://127.0.0.1:8000/api/reviews" `
  -Method Post `
  -ContentType "application/json" `
  -Body $body
```

## Optional AI Review

Copy [.env.example](./.env.example) to `.env` in the project root.

### OpenAI

```env
AI_PROVIDER=openai
AI_API_KEY=your-api-key
AI_MODEL=gpt-4o-mini
```

### OpenAI-compatible provider

```env
AI_PROVIDER=openai-compatible
AI_API_KEY=your-api-key
AI_BASE_URL=https://provider.example/v1
AI_MODEL=your-model
```

### Azure OpenAI

```env
AI_PROVIDER=azure
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_KEY=your-api-key
AZURE_OPENAI_DEPLOYMENT=gpt-4o
OPENAI_API_VERSION=2024-02-01
```

Enable AI review by setting `"use_ai": true` in a JSON request or selecting
**Include AI review** in the browser. AI review is not a fallback: if it is
enabled but provider settings are missing or the request fails, the API
returns an appropriate error.

Never commit `.env` or API credentials.

## API Usage

### Review pasted or submitted source

```http
POST /api/reviews
Content-Type: application/json
```

Example:

```json
{
  "filename": "broken.py",
  "code": "def broken(:",
  "use_ai": false
}
```

An example duplicate-code request is available in
[example_review_request.json](./example_review_request.json).

PowerShell:

```powershell
$body = Get-Content -Raw .\example_review_request.json

Invoke-RestMethod `
  -Uri "http://127.0.0.1:8000/api/reviews" `
  -Method Post `
  -ContentType "application/json" `
  -Body $body
```

In JSON, `\n` represents a newline inside the `code` string.

### Upload a source file

```powershell
curl.exe -X POST `
  -F "file=@example.py" `
  -F "use_ai=false" `
  http://127.0.0.1:8000/api/reviews/upload
```

Supported extensions:

- `.py`
- `.js`
- `.java`

## Review Response

The response contains:

- `filename`
- `reviewer`
- `note`
- `summary`
- `findings`

Each finding contains:

- `category`: `quality`, `security`, `performance`, or `maintainability`
- `severity`: `high`, `medium`, or `low`
- `line`: 1-based source line
- `message`
- `suggestion`

## Validation and Limits

- Code must not be blank.
- Maximum source size is 100,000 characters.
- Uploaded files must be UTF-8 text.
- Unsupported file extensions return HTTP 415.
- Oversized content returns HTTP 413.
- Missing AI configuration for an AI request returns HTTP 503.
- AI-provider request failures return HTTP 502.

## Run Tests

```powershell
python -m unittest discover -s tests
```

The automated suite covers local review, Python syntax findings, API validation,
file uploads, AI provider configuration, AI response parsing, and browser assets.

## Project Layout

```text
backend/
  app/
    ai_review.py       # Optional AI provider integration
    constants.py       # Limits and supported values
    main.py            # FastAPI routes and validation
    review_service.py  # Combines local and optional AI findings
    reviewer.py        # Local syntax and quality checks
frontend/
  app.js               # Browser interface
  index.html           # React entry page
  styles.css           # Interface styling
tests/                 # Unit and API tests
.env.example           # Provider configuration template
example_review_request.json
PROJECT_EVALUATION_DOCUMENTATION.md
pyproject.toml
```
