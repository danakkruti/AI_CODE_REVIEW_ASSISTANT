const h = React.createElement;
const languageNames = { py: "Python", js: "JavaScript", java: "Java" };

async function reviewRequest(code, filename, useAI) {
  const response = await fetch("/api/reviews", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code, filename: filename || null, use_ai: useAI }),
  });
  if (!response.ok) {
    let message = `Review failed (${response.status}).`;
    try {
      const body = await response.json();
      if (typeof body.detail === "string") {
        message = body.detail;
      } else if (body.detail) {
        message = JSON.stringify(body.detail);
      }
    } catch {
      // Keep the HTTP status message if the server response isn't JSON.
    }
    throw new Error(message);
  }
  return response.json();
}

function App() {
  const [code, setCode] = React.useState("");
  const [filename, setFilename] = React.useState("");
  const [language, setLanguage] = React.useState("py");
  const [uploadedLanguage, setUploadedLanguage] = React.useState("");
  const [useAI, setUseAI] = React.useState(false);
  const [result, setResult] = React.useState(null);
  const [error, setError] = React.useState("");
  const [busy, setBusy] = React.useState(false);
  const fileInput = React.useRef(null);

  async function loadSource(file) {
    if (!file) return;
    const extension = file.name.split(".").pop()?.toLowerCase();
    if (!["py", "js", "java"].includes(extension)) {
      setError("Choose a Python (.py), JavaScript (.js), or Java (.java) source file.");
      return;
    }
    try {
      const source = await file.text();
      if (source.length > 100000) {
        setError("Source files must not exceed 100,000 characters.");
        return;
      }
      setCode(source);
      setFilename(file.name);
      setLanguage(extension);
      setUploadedLanguage(extension);
      setResult(null);
      setError("");
    } catch {
      setError("The selected source file could not be read as text.");
    } finally {
      if (fileInput.current) fileInput.current.value = "";
    }
  }

  async function submitReview(event) {
    event.preventDefault();
    if (!code.trim() || busy) return;
    if (uploadedLanguage && uploadedLanguage !== language) {
      setError(
        `Language mismatch: the uploaded file has a .${uploadedLanguage} extension, but ${languageNames[language]} is selected. Choose ${languageNames[uploadedLanguage]} for this file, or upload a .${language} file.`,
      );
      setResult(null);
      return;
    }
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const baseName = (filename || "pasted-code").replace(/\.(py|js|java)$/i, "");
      setResult(await reviewRequest(code, `${baseName}.${language}`, useAI));
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  const summary = result?.summary;
  return h("main", { className: "page" },
    h("header", { className: "header" },
      h("a", { className: "brand", href: "/" },
        h("span", { className: "brand-mark", "aria-hidden": true }, "CR"),
        h("span", null, "Code Review", h("small", null, "ASSISTANT")),
      ),
      h("span", { className: "local-badge" }, h("i"), " Local review ready"),
    ),
    h("section", { className: "intro" },
      h("div", { className: "eyebrow" }, "AI-ASSISTED CODE QUALITY"),
      h("h1", null, "Review code with confidence."),
      h("p", null, "Run configurable checks on your source code, then optionally add an AI-powered review."),
    ),
    error && h("div", { className: "error", role: "alert" },
      h("span", null, error),
      h("button", { type: "button", "aria-label": "Dismiss error", onClick: () => setError("") }, "×"),
    ),
    h("div", { className: "workspace" },
      h("section", { className: "editor-card" },
        h("form", { onSubmit: submitReview },
          h("div", { className: "card-heading" },
            h("div", null, h("h2", null, "Source code"), h("p", null, "Paste code or select a source file to review.")),
            h("button", { className: "outline-button", type: "button", onClick: () => fileInput.current?.click() }, "↑ Upload file"),
            h("input", {
              ref: fileInput,
              className: "hidden-input",
              type: "file",
              accept: ".py,.js,.java,text/plain",
              onChange: (event) => loadSource(event.target.files?.[0]),
            }),
          ),
          h("div", { className: "editor-meta" },
            h("label", { htmlFor: "language" }, "LANGUAGE"),
            h("select", {
              id: "language",
              value: language,
              onChange: (event) => { setLanguage(event.target.value); setResult(null); setError(""); },
            },
              h("option", { value: "py" }, "Python"),
              h("option", { value: "js" }, "JavaScript"),
              h("option", { value: "java" }, "Java"),
            ),
            h("span", { className: "language-hint", title: filename }, filename || "Pasted code"),
          ),
          h("textarea", {
            className: "code-input",
            value: code,
            onChange: (event) => { setCode(event.target.value); setUploadedLanguage(""); setResult(null); setError(""); },
            placeholder: "Paste your source code here…",
            spellCheck: false,
            maxLength: 100000,
            "aria-label": "Source code",
          }),
          h("div", { className: "editor-footer" },
            h("span", null, `${code.length.toLocaleString()} / 100,000 characters`),
            h("label", { className: "ai-toggle" },
              h("input", { type: "checkbox", checked: useAI, onChange: (event) => setUseAI(event.target.checked) }),
              h("span", { className: "toggle-track" }),
              h("span", null, "Include AI review"),
            ),
          ),
          h("div", { className: "submit-row" },
            h("span", null, "This review sends code to your configured OpenAI-compatible provider."),
            h("button", { className: "review-button", type: "submit", disabled: busy || !code.trim() },
              busy ? h("span", { className: "spinner" }) : h("span", { "aria-hidden": true }, "✦"),
              busy ? " Reviewing…" : " Review code",
            ),
          ),
        ),
      ),
      h("section", { className: "results-card" },
        h("div", { className: "results-heading" },
          result && h("span", { className: "complete-badge" }, "Complete"),
        ),
        !result
          ? h("div", { className: "empty-results" },
              h("div", { className: "empty-icon", "aria-hidden": true }, "✦"),
              h("strong", null, "Ready when you are"),
              h("p", null, "Submit source code to see actionable findings, severity levels, and suggestions."),
            )
          : h(React.Fragment, null,
              h("div", { className: "summary-grid" },
                ["high", "medium", "low", "total"].map((key) =>
                  h("div", { className: `summary-item ${key}`, key },
                    h("span", null, key === "total" ? "TOTAL" : key.toUpperCase()),
                    h("strong", null, summary[key]),
                  ),
                ),
              ),
              result.findings.length === 0
                ? h("div", { className: "no-findings" }, h("span", { "aria-hidden": true }, "✓"), h("strong", null, "No findings"), h("p", null, "No actionable issues were reported for this review."))
                : h("div", { className: "findings-list" },
                    result.findings.map((finding, index) =>
                      h("article", { className: "finding", key: `${finding.line}-${index}` },
                        h("div", { className: "finding-top" },
                          h("span", { className: `severity ${finding.severity}` }, finding.severity),
                          h("span", { className: "category" }, finding.category),
                          h("span", { className: "line-number" }, `Line ${finding.line}`),
                        ),
                        h("h3", null, finding.message),
                        h("p", null, finding.suggestion),
                      ),
                    ),
                  ),
              h("p", { className: "result-note" }, result.note),
            ),
      ),
    ),
    h("footer", null, "Review findings are advisory. Verify suggestions in context before applying them."),
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(
  h(React.StrictMode, null, h(App)),
);
