# AI Code Review Assistant

FastAPI and React application that performs lightweight local code-quality
checks and can optionally send Python, JavaScript, and Java source code to an
OpenAI or OpenAI-compatible provider. Local checks cover duplicate blocks,
poor Python names, oversized functions and parameters, TODO markers, and long
lines.

## Requirements

- Python 3.11 or newer
- A configured OpenAI-compatible provider

## Install and run

```powershell
py -3.11 -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -e .
python -m uvicorn backend.app.main:app --reload
```

Open `http://127.0.0.1:8000` for the browser interface and
`http://127.0.0.1:8000/docs` for the API documentation.

Keep the terminal running while testing. To verify the app from another
terminal:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/reviews `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"filename":"example.py","code":"def BadName():\n    tmp = 1\n    return tmp","use_ai":false}'
```

For this verification request, `use_ai: false` runs local-only checks and does
not require provider credentials.

## Configure optional AI review

Copy [.env.example](./.env.example) to `.env` in the project root, then set
the provider credentials:

```env
AI_PROVIDER=openai
AI_API_KEY=your-secret-key
AI_MODEL=gpt-4o-mini
```

Azure OpenAI:

```env
AI_PROVIDER=azure
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_KEY=your-secret-key
AZURE_OPENAI_DEPLOYMENT=gpt-4o
```

For another OpenAI-compatible endpoint:

```env
AI_PROVIDER=openai-compatible
AI_API_KEY=your-secret-key
AI_BASE_URL=https://provider.example/v1
AI_MODEL=your-model
```

## Review source code

An example request body is available in
[example_review_request.json](./example_review_request.json).
It demonstrates duplicate-code-block detection. Set `use_ai` to `true` to
additionally send the source code to the configured AI provider.

```powershell
$body = Get-Content -Raw .\example_review_request.json
Invoke-RestMethod `
  -Uri "http://127.0.0.1:8000/api/reviews" `
  -Method Post `
  -ContentType "application/json" `
  -Body $body
```

Uploads accept `.py`, `.js`, and `.java` files:

```powershell
curl.exe -X POST `
  -F "file=@example.py" `
  http://127.0.0.1:8000/api/reviews/upload
```

## Run tests

```powershell
python -m unittest discover -s tests
```
