# AI Code Review Assistant - Project Evaluation Documentation

## 1. Project Overview

The AI Code Review Assistant is a full-stack code-quality assessment system
built with FastAPI and React. It reviews Python, JavaScript, and Java source
code entered in a browser or submitted through an API.

The system provides:

- A local review engine for deterministic maintainability checks
- Optional OpenAI, Azure OpenAI, or OpenAI-compatible AI review
- Structured findings with category, severity, line number, message, and suggestion
- JSON API endpoints and a browser interface
- Source file upload support
- Input validation and provider configuration checks

Local review works without API credentials. AI review is optional and is used
in addition to local findings when enabled.

## 2. Objectives

The system is designed to identify:

- Code smells
- Duplicate or repeated logic
- Poor Python naming conventions
- Unclear variable names
- Excessively long functions and parameter lists
- TODO and FIXME markers
- Lines longer than 120 characters
- Python syntax errors
- AI-detected security, performance, and maintainability concerns

The application is intended as a review aid, not a replacement for human code
review or a complete static-analysis tool.

## 3. Scope

### Supported sources

- Pasted source code
- UTF-8 `.py` files
- UTF-8 `.js` files
- UTF-8 `.java` files
- JSON review requests
- Source file upload requests

### Supported review modes

| Mode | Configuration required | Behavior |
|---|---|---|
| Local only | None | Runs deterministic local checks |
| AI combined | AI provider credentials | Runs local checks, then combines them with provider findings |

The browser and API default to local review. AI review must be explicitly
enabled with `"use_ai": true`.

### Limitations

- JavaScript and Java syntax are not validated locally
- Local checks are heuristic and may produce false positives
- AI findings require a configured provider
- AI findings may be inaccurate and must be verified
- Source code is sent externally only when AI review is enabled
- Large AI responses and provider availability depend on the selected service

## 4. System Architecture

```mermaid
flowchart LR
    User[Developer] --> Browser[React Browser Interface]
    User --> APIClient[API or Upload Client]

    Browser -->|POST /api/reviews| API[FastAPI]
    APIClient -->|POST /api/reviews| API
    APIClient -->|POST /api/reviews/upload| API

    API --> Validation[Input and File Validation]
    Validation --> Local[Local Review Engine]
    Local --> Summary[Finding Summary]

    Validation -->|use_ai=true| AIConfig{AI Configured?}
    AIConfig -->|No| ConfigError[HTTP 503]
    AIConfig -->|Yes| Provider[OpenAI / Azure / Compatible API]
    Provider --> AIParser[Response Validation]
    AIParser --> Summary

    Summary --> Response[Structured JSON Response]
    Response --> Browser
```

### Architecture description

1. The React browser or API client submits source code.
2. FastAPI validates the code, filename, extension, size, and upload encoding.
3. The local engine parses Python code and checks maintainability patterns.
4. Optional AI review calls the configured provider.
5. AI findings are validated for category, severity, line number, message,
   and suggestion.
6. Local and AI findings are combined.
7. The service calculates summary counts and returns JSON.

## 5. Components

### React browser interface

The browser interface provides:

- Source code editor
- Python, JavaScript, and Java language selection
- File upload
- Upload/selected-language mismatch validation
- AI review toggle
- Severity summary
- Category summary
- Finding messages and suggestions
- Error and loading states

React 18 is loaded from a CDN. No Node.js build step is used.

### FastAPI application

The backend provides:

- `POST /api/reviews` for JSON requests
- `POST /api/reviews/upload` for multipart file uploads
- Static browser serving
- OpenAPI/Swagger documentation
- Pydantic request validation
- Provider configuration validation

### Local reviewer

The local reviewer uses Python's `ast` module and lightweight text checks.

It detects:

| Detection | Category | Severity |
|---|---|---|
| Python syntax error | quality | high |
| Poor Python function name | maintainability | medium |
| Unclear variable name | maintainability | low |
| More than five parameters | maintainability | medium |
| Function longer than 50 lines | maintainability | medium |
| Repeated three-line block | maintainability | low |
| TODO or FIXME marker | maintainability | low |
| Line longer than 120 characters | maintainability | low |

### AI reviewer

The AI reviewer supports:

- Azure OpenAI
- OpenAI
- OpenAI-compatible endpoints

The provider response must use structured JSON with:

```json
{
  "findings": [
    {
      "category": "maintainability",
      "severity": "medium",
      "line": 1,
      "message": "A clear issue description.",
      "suggestion": "A specific corrective action."
    }
  ]
}
```

Supported categories are `quality`, `security`, `performance`, and
`maintainability`. Supported severities are `high`, `medium`, and `low`.

## 6. Request and Response Workflow

```mermaid
sequenceDiagram
    actor Developer
    participant UI as React UI
    participant API as FastAPI
    participant Local as Local Reviewer
    participant AI as AI Provider

    Developer->>UI: Enter or upload code
    Developer->>UI: Select local or AI review
    UI->>API: POST source code
    API->>API: Validate extension, size, and content
    API->>Local: Run local checks
    Local-->>API: Local findings

    alt AI review enabled
        API->>AI: Send source and review instructions
        AI-->>API: Structured findings JSON
        API->>API: Validate categories, severity, and lines
        API->>API: Combine AI and local findings
    end

    API-->>UI: Summary and findings
    UI-->>Developer: Display results
```

## 7. API Specification

### Review JSON source

```http
POST /api/reviews
Content-Type: application/json
```

Example request:

```json
{
  "filename": "example.py",
  "code": "def process_first_order(order):\n    validate(order)\n    calculate_total(order)\n    save(order)\n\ndef process_second_order(order):\n    validate(order)\n    calculate_total(order)\n    save(order)",
  "use_ai": false
}
```

The example [example_review_request.json](./example_review_request.json) uses
the JSON `\n` escape for source-code line breaks.

### Upload source

```http
POST /api/reviews/upload
Content-Type: multipart/form-data
```

PowerShell example:

```powershell
curl.exe -X POST `
  -F "file=@example.py" `
  -F "use_ai=false" `
  http://127.0.0.1:8000/api/reviews/upload
```

### Review response

```json
{
  "filename": "example.py",
  "reviewer": "local-rules",
  "note": "Local heuristic checks only.",
  "summary": {
    "high": 0,
    "medium": 0,
    "low": 1,
    "total": 1,
    "by_category": {
      "quality": 0,
      "security": 0,
      "performance": 0,
      "maintainability": 1
    }
  },
  "findings": [
    {
      "category": "maintainability",
      "severity": "low",
      "line": 7,
      "message": "Possible duplicate code block.",
      "suggestion": "Extract the repeated logic into a shared helper."
    }
  ]
}
```

## 8. Validation Rules

- Code must not be blank
- Maximum source length is 100,000 characters
- Uploaded files must be UTF-8 text
- Supported extensions are `.py`, `.js`, and `.java`
- Unsupported extensions return HTTP 415
- Oversized content returns HTTP 413
- Missing AI configuration returns HTTP 503
- AI provider failures return HTTP 502
- AI finding fields and line numbers are validated

## 9. Installation

Requirements:

- Windows
- Python 3.11 or newer
- Internet access for CDN React assets
- Optional AI provider credentials

Commands:

```powershell
py -3.11 -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -e .
python -m uvicorn backend.app.main:app --reload
```

Open:

- Browser: `http://127.0.0.1:8000`
- API documentation: `http://127.0.0.1:8000/docs`

## 10. AI Provider Configuration

Copy [.env.example](./.env.example) to `.env` in the project root.

### OpenAI

```env
AI_PROVIDER=openai
AI_API_KEY=your-secret-key
AI_MODEL=gpt-4o-mini
```

### OpenAI-compatible provider

```env
AI_PROVIDER=openai-compatible
AI_API_KEY=your-secret-key
AI_BASE_URL=https://provider.example/v1
AI_MODEL=your-model
```

### Azure OpenAI

```env
AI_PROVIDER=azure
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_KEY=your-secret-key
AZURE_OPENAI_DEPLOYMENT=gpt-4o
OPENAI_API_VERSION=2024-02-01
```

Credentials must not be committed to source control.

## 11. Test Cases

The automated suite uses Python `unittest` and FastAPI's `TestClient`.

| ID | Scenario | Expected result |
|---|---|---|
| TC-P01 | Submit valid code with AI disabled | HTTP 200 and local findings |
| TC-P02 | Upload a `.py` file | HTTP 200 and local review |
| TC-P03 | Upload a `.js` or `.java` file | HTTP 200 and supported-file acceptance |
| TC-P04 | Submit invalid Python syntax | High-severity quality finding |
| TC-P05 | Submit duplicate Python blocks | Low-severity maintainability finding |
| TC-P06 | Submit poor function or variable names | Naming findings |
| TC-P07 | Enable AI review with valid settings | Local and AI findings are combined |
| TC-P08 | Enable AI with missing credentials | HTTP 503 |
| TC-P09 | Upload unsupported file type | HTTP 415 |
| TC-P10 | Submit blank code | HTTP 422 |
| TC-P11 | Upload non-UTF-8 content | HTTP 400 |
| TC-P12 | Submit AI finding outside source lines | AIReviewError |
| TC-P13 | Submit AI finding with invalid category | AIReviewError |
| TC-P14 | Serve browser interface | HTTP 200 for page, script, and styles |

Run tests:

```powershell
python -m unittest discover -s tests
```

## 12. User Workflow

1. Start the FastAPI server.
2. Open the React browser interface.
3. Paste code or upload a supported source file.
4. Confirm the selected language.
5. Choose local or AI review.
6. Submit the review.
7. Inspect severity totals and individual findings.
8. Apply only suggestions verified in source context.

## 13. Technologies

| Technology | Purpose |
|---|---|
| Python 3.11+ | Backend implementation |
| FastAPI | REST API and static serving |
| Pydantic | Request validation |
| Uvicorn | ASGI server |
| Python AST | Python syntax and structure checks |
| OpenAI SDK | OpenAI and Azure-compatible provider calls |
| python-dotenv | Environment configuration |
| React 18 | Browser interface |
| unittest | Automated test suite |

## 14. Security and Privacy

- API keys must remain in `.env`
- `.env` must not be committed
- AI review sends source code to the configured provider
- Local review does not require external data transfer
- Provider responses should be treated as advisory
- Credentials and source code should not be written to application logs

## 15. Project Layout

```text
backend/
  app/
    ai_review.py
    constants.py
    main.py
    review_service.py
    reviewer.py
frontend/
  app.js
  index.html
  styles.css
tests/
  test_ai_review.py
  test_main.py
  test_review_service.py
  test_reviewer.py
.env.example
coding_standards.json
example_review_request.json
PROJECT_EVALUATION_DOCUMENTATION.md
README.md
pyproject.toml
```
