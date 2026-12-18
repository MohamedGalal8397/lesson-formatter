# Lesson Formatter

Paste messy lesson notes (Arabic + English), get them back as a clean, organised lesson.

**Run:** double-click `formatter.bat` (or the desktop shortcut; to create or fix it, run `powershell -ExecutionPolicy Bypass -File make_shortcut.ps1`). The page opens at http://127.0.0.1:8770. Keep the black window open while you use it.

## The two buttons

| Button | What it does | Needs |
|---|---|---|
| **رتّب سريع** (Ctrl+Enter) | Rebuilds the structure: title, parts, tables from tab-separated rows, code blocks, `Term: explanation` lists, inline code for `_id` / `$lookup` / `ObjectId`. Doesn't change your words. | Nothing, works offline |
| **رتّب وظبّط بالـ AI** (Ctrl+Shift+Enter) | Claude rebuilds the structure, fixes typos and rewrites confusing sentences, keeping your Egyptian Arabic and every idea. It adds no new content. | One of the two setups below |

Results: preview or raw Markdown, **نسخ منسّق** (paste into Word / Notion / Google Docs), **نسخ Markdown**, **حفظ MD**, **حفظ HTML**.
Your last input and output are kept in the browser.

## Turning on the AI button (pick one)

1. **Claude Code CLI**, which uses your Claude subscription with no API key:
   `npm install -g @anthropic-ai/claude-code`, run `claude` once to sign in, then restart `formatter.bat`.
2. **Anthropic API**, which is billed per use:
   `pip install anthropic`, set `ANTHROPIC_API_KEY` in your Windows environment variables, then restart `formatter.bat`.

The top-right dot turns green when AI is ready. Model: `claude-opus-5-5`; to change it, set `FORMATTER_MODEL`.
With the API, server-side fallback is on, so if the model declines a request, the API retries it on a fallback model.

## Files
- `formatter_app.py`: local server, bound to 127.0.0.1 only
- `quick_format.py`: offline formatter (`python quick_format.py notes.txt` also works from the terminal)
- `formatter.html`: the page
- `formatter.ico`, `assets/formatter.svg`, `assets/formatter-256.png`: the app icon; regenerate with `python make_icon.py` (needs Pillow)
- `make_shortcut.ps1`: creates the desktop shortcut with the icon
