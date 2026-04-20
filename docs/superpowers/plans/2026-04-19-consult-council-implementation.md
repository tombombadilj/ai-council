# Consult Council Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a globally-available `/consult-council` Claude Code command that fans a question to GPT-4o and Gemini in parallel, then synthesizes a blind verdict alongside Claude's own response.

**Architecture:** A Claude command file (`~/.claude/commands/consult-council.md`) defines the judging protocol; a Python script (`council.py`) handles the two external API calls in parallel and returns JSON; Claude reads any referenced files and generates its own response natively before judging all three blind.

**Tech Stack:** Python 3, `openai`, `google-generativeai`, `python-dotenv`, `pdfplumber`, `python-docx`, `pytest`

---

## File Map

| File | Action | Responsibility |
|---|---|---|
| `~/Desktop/code_test/ai-council/requirements.txt` | Create | Python dependencies |
| `~/Desktop/code_test/ai-council/.env.example` | Create | API key template (safe to commit) |
| `~/Desktop/code_test/ai-council/.gitignore` | Create | Exclude `.env` and `CLAUDE.md` from git |
| `~/Desktop/code_test/ai-council/README.md` | Create | Public project description (committed to GitHub) |
| `~/Desktop/code_test/ai-council/CLAUDE.md` | Create | Claude session reference (local only, gitignored) |
| `~/Desktop/code_test/ai-council/council.py` | Create | API calls, file parsing, parallel execution, JSON output |
| `~/Desktop/code_test/ai-council/tests/test_council.py` | Create | Pytest tests for all council.py functions |
| `~/.claude/commands/consult-council.md` | Create | Claude command definition + judging instructions |
| `~/.claude/CLAUDE.md` | Modify | Add natural language trigger rule |

---

## Task 1: Project Scaffolding

**Files:**
- Create: `~/Desktop/code_test/ai-council/requirements.txt`
- Create: `~/Desktop/code_test/ai-council/.env.example`
- Create: `~/Desktop/code_test/ai-council/.gitignore`

- [ ] **Step 1: Create `requirements.txt`**

```
openai
google-generativeai
python-dotenv
python-docx
pdfplumber
pytest
```

- [ ] **Step 2: Create `.env.example`**

```
OPENAI_API_KEY=your_openai_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here
```

- [ ] **Step 3: Create `.gitignore`**

```
.env
CLAUDE.md
__pycache__/
*.pyc
.pytest_cache/
```

- [ ] **Step 4: Create `.env` with real keys**

Copy `.env.example` to `.env` and fill in:
- `OPENAI_API_KEY` — from user's OpenAI account
- `GEMINI_API_KEY` — copy from `/Users/jasonchiu/Desktop/code_test/lego-inventory/.env.local` (key: `GEMINI_API_KEY`)

- [ ] **Step 5: Install dependencies**

```bash
cd ~/Desktop/code_test/ai-council
pip install -r requirements.txt
```

Expected: All packages install without errors.

- [ ] **Step 6: Commit**

```bash
cd ~/Desktop/code_test/ai-council
git add requirements.txt .env.example .gitignore
git commit -m "chore: project scaffolding and dependencies"
```

---

## Task 2: council.py — Core API Callers + Parallel Execution

**Files:**
- Create: `~/Desktop/code_test/ai-council/council.py`
- Create: `~/Desktop/code_test/ai-council/tests/__init__.py`
- Create: `~/Desktop/code_test/ai-council/tests/test_council.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/__init__.py` (empty file).

Create `tests/test_council.py`:

```python
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

import council


def test_call_openai_returns_content():
    mock_response = MagicMock()
    mock_response.choices[0].message.content = "OpenAI response"
    with patch("council.openai.OpenAI") as mock_client_class:
        mock_client = MagicMock()
        mock_client_class.return_value = mock_client
        mock_client.chat.completions.create.return_value = mock_response
        result = council.call_openai("test question")
    assert result == "OpenAI response"


def test_call_gemini_returns_text():
    mock_response = MagicMock()
    mock_response.text = "Gemini response"
    with patch("council.genai.configure"), \
         patch("council.genai.GenerativeModel") as mock_model_class:
        mock_model = MagicMock()
        mock_model_class.return_value = mock_model
        mock_model.generate_content.return_value = mock_response
        result = council.call_gemini("test question")
    assert result == "Gemini response"


def test_run_council_returns_both_responses():
    with patch("council.call_openai", return_value="OpenAI answer"), \
         patch("council.call_gemini", return_value="Gemini answer"):
        result = council.run_council("test question")
    assert result["openai"] == "OpenAI answer"
    assert result["gemini"] == "Gemini answer"
    assert result["errors"] == []


def test_run_council_handles_openai_failure():
    with patch("council.call_openai", side_effect=Exception("API error")), \
         patch("council.call_gemini", return_value="Gemini answer"):
        result = council.run_council("test question")
    assert result["openai"] is None
    assert result["gemini"] == "Gemini answer"
    assert any("OpenAI" in e for e in result["errors"])


def test_run_council_handles_gemini_failure():
    with patch("council.call_openai", return_value="OpenAI answer"), \
         patch("council.call_gemini", side_effect=Exception("API error")):
        result = council.run_council("test question")
    assert result["openai"] == "OpenAI answer"
    assert result["gemini"] is None
    assert any("Gemini" in e for e in result["errors"])
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd ~/Desktop/code_test/ai-council
pytest tests/test_council.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'council'`

- [ ] **Step 3: Create `council.py` with the API callers and `run_council()`**

```python
#!/usr/bin/env python3
"""
council.py — calls OpenAI and Gemini in parallel, returns JSON.
Usage: python council.py "question" [--file /path/to/file]
"""
import argparse
import concurrent.futures
import json
import os
from pathlib import Path

import openai
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

TIMEOUT = 10


def call_openai(prompt: str) -> str:
    client = openai.OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        timeout=TIMEOUT,
    )
    return response.choices[0].message.content


def call_gemini(prompt: str) -> str:
    genai.configure(api_key=os.environ["GEMINI_API_KEY"])
    model = genai.GenerativeModel("gemini-2.5-flash")
    response = model.generate_content(prompt)
    return response.text


def run_council(prompt: str) -> dict:
    results = {"openai": None, "gemini": None, "errors": []}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        future_openai = executor.submit(call_openai, prompt)
        future_gemini = executor.submit(call_gemini, prompt)
        try:
            results["openai"] = future_openai.result(timeout=TIMEOUT + 2)
        except Exception as e:
            results["errors"].append(f"OpenAI: {e}")
        try:
            results["gemini"] = future_gemini.result(timeout=TIMEOUT + 2)
        except Exception as e:
            results["errors"].append(f"Gemini: {e}")
    return results


def extract_text(file_path: str) -> str:
    # Implemented in Task 3
    raise NotImplementedError


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    parser.add_argument("--file", default=None)
    args = parser.parse_args()

    prompt = args.question
    if args.file:
        prompt = f"{args.question}\n\nContext from attached file:\n{extract_text(args.file)}"

    result = run_council(prompt)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd ~/Desktop/code_test/ai-council
pytest tests/test_council.py -v
```

Expected: 5 tests PASS (the `extract_text` tests are not written yet)

- [ ] **Step 5: Commit**

```bash
git add council.py tests/
git commit -m "feat: add council.py API callers and parallel execution"
```

---

## Task 3: council.py — File Parsing

**Files:**
- Modify: `~/Desktop/code_test/ai-council/council.py` (implement `extract_text`)
- Modify: `~/Desktop/code_test/ai-council/tests/test_council.py` (add file parsing tests)

- [ ] **Step 1: Add file parsing tests to `test_council.py`**

Append to `tests/test_council.py`:

```python
def test_extract_text_plain_text(tmp_path):
    f = tmp_path / "test.txt"
    f.write_text("Hello world")
    assert council.extract_text(str(f)) == "Hello world"


def test_extract_text_markdown(tmp_path):
    f = tmp_path / "test.md"
    f.write_text("# Title\nContent")
    assert council.extract_text(str(f)) == "# Title\nContent"


def test_extract_text_pdf(tmp_path):
    fake_pdf = tmp_path / "test.pdf"
    fake_pdf.write_bytes(b"fake")
    mock_page = MagicMock()
    mock_page.extract_text.return_value = "PDF content"
    mock_pdf_ctx = MagicMock()
    mock_pdf_ctx.__enter__ = MagicMock(return_value=mock_pdf_ctx)
    mock_pdf_ctx.__exit__ = MagicMock(return_value=False)
    mock_pdf_ctx.pages = [mock_page]
    with patch("pdfplumber.open", return_value=mock_pdf_ctx):
        result = council.extract_text(str(fake_pdf))
    assert result == "PDF content"


def test_extract_text_docx(tmp_path):
    fake_docx = tmp_path / "test.docx"
    fake_docx.write_bytes(b"fake")
    mock_para = MagicMock()
    mock_para.text = "DOCX paragraph"
    mock_doc = MagicMock()
    mock_doc.paragraphs = [mock_para]
    with patch("docx.Document", return_value=mock_doc):
        result = council.extract_text(str(fake_docx))
    assert result == "DOCX paragraph"
```

- [ ] **Step 2: Run new tests to verify they fail**

```bash
pytest tests/test_council.py::test_extract_text_plain_text tests/test_council.py::test_extract_text_markdown tests/test_council.py::test_extract_text_pdf tests/test_council.py::test_extract_text_docx -v
```

Expected: FAIL with `NotImplementedError`

- [ ] **Step 3: Implement `extract_text` in `council.py`**

Replace the `extract_text` stub:

```python
def extract_text(file_path: str) -> str:
    path = Path(file_path)
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages)
    elif suffix == ".docx":
        import docx
        doc = docx.Document(path)
        return "\n".join(p.text for p in doc.paragraphs)
    else:
        return path.read_text()
```

- [ ] **Step 4: Run all tests**

```bash
pytest tests/test_council.py -v
```

Expected: All 9 tests PASS

- [ ] **Step 5: Commit**

```bash
git add council.py tests/test_council.py
git commit -m "feat: add file parsing (PDF, DOCX, text, markdown)"
```

---

## Task 4: consult-council.md Command File

**Files:**
- Create: `~/.claude/commands/consult-council.md`

- [ ] **Step 1: Create the commands directory**

```bash
mkdir -p ~/.claude/commands
```

- [ ] **Step 2: Create `~/.claude/commands/consult-council.md`**

```markdown
---
description: "Consult three AI models (Claude, GPT-4o, Gemini) for a high-confidence verdict"
---

You are executing the Consult Council protocol. The user wants a high-confidence answer by consulting three AI models independently, then synthesizing a blind verdict.

**User's request:** $ARGUMENTS

## Steps

1. **Check for file references** in the user's request above. If a file is mentioned (e.g., "my resume in the current folder", "the file at X"):
   - If an explicit path is given, use it directly
   - If "current folder" or "current directory" is mentioned, search the working directory for the most likely matching file
   - Read the file using the Read tool and store the extracted text as context

2. **Generate your own response** to the question (incorporating file context if any). Store it internally — do not show it yet.

3. **Build the prompt** for external models:
   - If no file: use the question as-is
   - If file context: `"<question>\n\nContext from attached file:\n<file text>"`

4. **Run the council script:**
   ```bash
   python ~/Desktop/code_test/ai-council/council.py "<prompt>" [--file "<path>" only if a file path was explicitly identified]
   ```
   Parse the JSON output. If both external calls failed (both null + errors), report the error to the user and stop.

5. **Blind judging:** Randomly assign Model A, B, C to {your response, openai response, gemini response}. Do NOT reveal which model is which.

6. **Synthesize a verdict:**
   - If `errors` is non-empty, note which model failed at the top of the verdict (e.g., "Note: Gemini was unavailable — verdict based on 2 models")
   - Identify key points of agreement
   - Flag meaningful conflicts
   - Deliver one final recommendation

7. **Default output (individual responses hidden):**
   ```
   --- Council Verdict ---
   Agreements: ...
   Conflicts: ...
   Final recommendation: ...
   ```
   If the user explicitly asks to see individual model responses, show them labeled Model A / B / C.

## Follow-up Behavior
Answer follow-up questions yourself. If your confidence is low or the follow-up materially changes the original question's scope, say:
> "This may benefit from re-convening the counsel — want me to check with them?"
```

- [ ] **Step 3: Smoke test — verify the command is recognized**

In a Claude Code session, type:
```
/consult-council What is 2+2?
```

Expected: Claude runs the protocol, calls council.py, returns a Council Verdict.

- [ ] **Step 4: Commit**

```bash
cd ~/.claude
git add commands/consult-council.md 2>/dev/null || true
# Note: ~/.claude may not be a git repo — if not, skip this commit
```

---

## Task 5: Global CLAUDE.md — Natural Language Trigger

**Files:**
- Modify: `~/.claude/CLAUDE.md`

- [ ] **Step 1: Add the trigger rule to `~/.claude/CLAUDE.md`**

Append the following section after the existing `## Preferences` section:

```markdown
## Consult Council
When the user says phrases like "check with the counsel", "ask the counsel", "consult the counsel", or "get the council's opinion", follow the protocol defined in `~/.claude/commands/consult-council.md` exactly as if `/consult-council` was invoked with the user's question as the argument.
```

- [ ] **Step 2: Smoke test — natural language trigger**

In a Claude Code session, say:
```
Can you check with the counsel? I want to know the best way to negotiate a salary.
```

Expected: Claude recognizes the trigger phrase and executes the full council protocol without the user typing `/consult-council`.

- [ ] **Step 3: Commit (ai-council repo)**

```bash
cd ~/Desktop/code_test/ai-council
git add .
git commit -m "feat: complete consult-council implementation"
```

---

## Task 6: README.md and CLAUDE.md

**Files:**
- Create: `~/Desktop/code_test/ai-council/README.md`
- Create: `~/Desktop/code_test/ai-council/CLAUDE.md`

- [ ] **Step 1: Create `README.md`**

```markdown
# AI Council

> **Note:** This is a simplified personal tool, not a production framework.
> It is designed to increase response confidence for open-ended questions by
> consulting multiple AI models independently and synthesizing a single verdict.

## What It Does

Fans a question out to three AI models (Claude, GPT-4o, Gemini 2.5 Flash)
independently, then synthesizes a blind verdict — no model sees another's
response before judging.

## How to Use

Invoke from any Claude Code session:

```
/consult-council <your question>
```

Or naturally:
```
Can you check with the counsel? <your question>
```

Attach a file by mentioning it in your message:
```
My resume is in the current folder. Check with the counsel — what's the best
way for someone with my background to make $1,000 in 30 days?
```

## Setup

1. Copy `.env.example` to `.env` and fill in your API keys
2. Install dependencies: `pip install -r requirements.txt`

## Supported File Types

PDF, DOCX, Markdown, plain text
```

- [ ] **Step 2: Create `CLAUDE.md`**

```markdown
# AI Council — Claude Reference

## What This Is
A personal tool that fans questions to Claude (native), GPT-4o, and Gemini 2.5 Flash
independently, then synthesizes a blind verdict. Invoked via `/consult-council` or
natural language ("check with the counsel") from any Claude Code session.

## Key Files
| File | Purpose |
|---|---|
| `council.py` | Calls OpenAI and Gemini in parallel, returns JSON |
| `~/.claude/commands/consult-council.md` | Claude command definition |
| `.env` | API keys (gitignored) |

## API Keys
- `OPENAI_API_KEY` — OpenAI account
- `GEMINI_API_KEY` — Google AI Studio (reused from lego-inventory project)
- Claude key not needed — runs natively in Claude Code

## Running Tests
```bash
cd ~/Desktop/code_test/ai-council
pytest tests/ -v
```

## Models
- OpenAI: `gpt-4o`
- Gemini: `gemini-2.5-flash`
```

- [ ] **Step 3: Commit**

```bash
cd ~/Desktop/code_test/ai-council
git add README.md
git commit -m "docs: add README and CLAUDE.md"
```

Note: `CLAUDE.md` is gitignored and will not be committed.
