# Consult Council — Design Spec

## Goal
A globally-available Claude Code skill that fans a question out to Claude, ChatGPT, and Gemini independently, then synthesizes a single high-confidence verdict. Invokable mid-conversation when the user wants increased accuracy on any question.

## Architecture

### Trigger
Two entry points:
1. `/consult-council` — formal slash command
2. Natural language — phrases like "check with the counsel", "ask the counsel", "consult the counsel" trigger the same flow via a rule in `~/.claude/CLAUDE.md`

### File Attachment (Optional)
If the user mentions a file in their message (e.g., "my resume is in the current folder"), Claude locates and reads it before sending to the council. Supported formats: PDF, DOCX, Markdown, plain text. Extracted text is injected as context into the question sent to all three models.

### Execution Flow
1. Claude reads any referenced file and prepares the full prompt: `{question}` + `{file context if provided}`
2. Claude generates its own response internally (no API call)
3. `council.py` is called with the prompt → calls OpenAI and Gemini APIs in parallel → returns JSON with both responses
4. Claude receives all three responses, randomly assigns labels (Model A / B / C, no author attribution)
5. Claude judges blind: identifies agreements, flags conflicts, delivers a single final recommendation

### Follow-up Behavior
- Follow-up questions are answered by Claude alone by default
- If Claude's confidence is low or the question materially changes scope, Claude flags it:
  > "This question may benefit from re-convening the council — want me to check with them?"
- User can also explicitly say "check with the counsel again" to re-convene at any time

### Model Versions
- **OpenAI:** `gpt-4o`
- **Gemini:** `gemini-2.5-flash`

### Error Handling
If one external API call fails or times out (10s timeout), the council proceeds with the remaining models and notes the failure in the verdict. A complete failure of both external calls surfaces an error to the user.

### Output (Default)
Individual model responses are hidden unless the user explicitly asks to see them.

```
--- Council Verdict ---
Agreements: ...
Conflicts: ...
Final recommendation: ...
```

### Output (On Request)
```
--- Model A ---
<response>

--- Model B ---
<response>

--- Model C ---
<response>

--- Council Verdict ---
Agreements: ...
Conflicts: ...
Final recommendation: ...
```

---

## File Structure

| File | Purpose |
|---|---|
| `~/.claude/commands/consult-council.md` | Command definition + judging instructions for Claude |
| `~/.claude/CLAUDE.md` | Natural language trigger rule added here |
| `~/Desktop/code_test/ai-council/council.py` | Calls OpenAI + Gemini in parallel, handles file parsing, returns JSON |
| `~/Desktop/code_test/ai-council/.env` | `OPENAI_API_KEY`, `GEMINI_API_KEY` |
| `~/Desktop/code_test/ai-council/requirements.txt` | Python dependencies |

---

## Dependencies

```
openai
google-generativeai
python-dotenv
python-docx
pdfplumber
```

---

## API Keys

| Model | Key | Source |
|---|---|---|
| Claude | None needed | Runs natively in Claude Code session |
| OpenAI (ChatGPT) | `OPENAI_API_KEY` | User's existing account (~$50 credits) |
| Gemini | `GEMINI_API_KEY` | Reused from lego-inventory project |

Keys stored in `~/Desktop/code_test/ai-council/.env` (not committed to git).

---

## Out of Scope
- Video or audio file attachments
- Streaming responses
- Persistent conversation history across council sessions
- A web UI
