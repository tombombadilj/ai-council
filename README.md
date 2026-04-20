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
