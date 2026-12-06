---
name: parse-broken-json-to-ts
description: Recover data from broken/malformed JSON files (LLM-generated drafts, copy-paste artifacts, partial exports) and import into a TypeScript data file matching an existing schema. Use when user shares a data file that's "almost JSON" — missing commas, broken lines, field name typos, mixed valid/invalid entries.
---

# Parse broken JSON → match TS schema → import

When a user shares a data file (`.txt`, `.json`, or pasted text) that contains JSON-like entries but is malformed (typical with LLM output or hand-edited data), recover valid entries and emit TypeScript matching an existing project's schema.

## When to use

- User shares a `.txt` or `.json` file with broken JSON (e.g., `{"chapter": 5, "kanji": "行く"` then mid-line break, field typos like `"k"` instead of `"kana"`, mixed quote styles)
- The data needs to land in a TypeScript file with a specific existing schema (don't invent a new one)
- User wants minimal manual cleanup — script does the heavy lifting, you review flagged items

## Step 1: Inspect the schema

1. Read the target TS file (e.g., `src/data/vocab.ts`) to understand:
   - Field names + types (e.g., `id`, `jp`, `kana`, `romaji`, `id_meaning`, `tags`)
   - ID format pattern (e.g., `"{chapter}-{number:02d}"`)
   - Existing chapter structure (e.g., `chapter1: Chapter = { slug, title, jp_title, description, vocab: [...] }`)
   - Container/registration pattern (e.g., `allChapters: Chapter[]`)

2. Read the raw input file completely (use `read_file` with offset/limit for large files) — broken entries often span multiple lines so don't truncate.

## Step 2: Write a permissive parser

Don't use strict `json.loads` — it will fail. Use a regex-based extractor with these principles:

```python
import re
pattern = re.compile(
    r'"chapter"\s*:\s*(\d+)\s*,?\s*'
    r'"kanji"\s*:\s*"([^"]+)"\s*,?\s*'
    r'(?:"kana"|"k")\s*:\s*"([^"]*)"\s*,?\s*'
    r'"meaning"\s*:\s*"([^"]*)"',
    re.DOTALL
)
```

Key tricks:
- `\s*` instead of exact whitespace matching (handles newlines within entries)
- `(?:"kana"|"k")` — accept multiple field name variations, common in LLM output
- `"([^"]*)"` for the last field — empty allowed
- `re.DOTALL` — let `.` match newlines if needed

## Step 3: Clean + dedupe + flag

After extraction:

```python
seen = set()
unique = []
for e in entries:
    key = (e["chapter"], e["jp"])
    if key not in seen:
        seen.add(key)
        unique.append(e)
```

Flag suspicious entries (don't auto-drop, just mark):
- `not e['kana']` — missing kana
- `re.match(r'^\W', e['jp'])` — leading non-word (often a sign of mid-line break)
- Cross-chapter duplicates — log them so user can decide keep-both vs merge

## Step 4: Generate TypeScript output

Match the existing schema EXACTLY. Read 2-3 existing chapter blocks as a template:

```python
ts_lines.append(f"export const chapter{ch}: Chapter = {{")
ts_lines.append(f'  slug: "bab-{ch}",')
ts_lines.append(f'  title: "{id_title}",')
ts_lines.append(f'  jp_title: "{jp_title}",')
ts_lines.append(f'  description: "{desc}",')
ts_lines.append(f"  vocab: [")
for i, e in enumerate(entries, 1):
    ts_lines.append(
        f'    {{ id: "{ch}-{i:02d}", jp: "{e["jp"]}", '
        f'kana: "{e["kana"]}", id_meaning: "{e["meaning"]}" }},'
    )
ts_lines.append("  ],")
ts_lines.append("};")
```

Update the `allChapters` registration line to include the new chapters.

## Step 5: Patch the project file

Read the target TS file. Find the existing `allChapters` line and replace it. Insert generated chapters BEFORE the `allChapters` line. Use `re.sub` with the exact original line as the search pattern.

## Step 6: Build + verify

Run the project's build command. If TypeScript errors, inspect — usually it's a quote-escaping issue (data had `"` inside string). Fix manually with `patch` tool.

Verify the output by:
- Server-rendering each chapter URL and checking vocab count in HTML
- Visually confirm tabs render correctly
- Spot-check 3-5 entries against the source file

## Step 7: Commit + push

If user said "upload to GitHub" or similar, do it. Workflow for git push from VPS without `gh` CLI:

```python
# Write helper script to a temp file, then execute it
# This avoids leaking token in command-line args
script = f'''#!/bin/bash
TOKEN=*** "/path/to/token.txt")
git -C /path/to/repo remote set-url origin "https://owner:${{TOKEN}}@github.com/owner/repo.git"
git -C /path/to/repo push -u origin main
RC=$?
git -C /path/to/repo remote set-url origin "https://github.com/owner/repo.git"
exit $RC
'''
# chmod +x and run
```

## Pitfalls to avoid

- **Don't trust the data blindly**: Even after parsing, ALWAYS show user the suspicious entries (missing kana, leading-space jp, suspiciously short meanings). Let user decide.
- **Don't invent fields**: If existing schema has `romaji`, but input has none, leave it out (don't auto-generate).
- **Don't deduplicate cross-chapter without asking**: Some vocab appear in multiple chapters by design (textbook pattern). Default to keep-both.
- **Quote escaping**: If meaning contains literal `"`, it breaks the TS template. Escape as `\\\"`.
- **Trailing whitespace in fields**: strip them; they cause subtle display bugs.
- **JS file with `\'` in `"..."` strings is suspicious**: If a `.js` file (not `.ts`, not `.json`) was copy-pasted from JSON source, you may have `\'` (backslash-apostrophe) in double-quoted strings. In JS strict mode this is an invalid escape. Strategy: convert the whole file to use **template literals** (backticks) for text fields containing apostrophes — `text: \`It's mine\`` works, `text: "It\'s mine"` may fail strict parse. See "JS string escape recovery" below.
- **Never bulk-replace escape sequences in a data file without a backup**: One regex pass on 300+ lines can corrupt the whole file in 2 seconds and you can't easily undo. Always `cp` the file to `/tmp/data.js.bak` BEFORE running any sed/regex transformation. If file gets worse, restore + try a different approach.
- **Regex `text:\s*"((?:[^"\\]|\\.)*)"` over-greedy on `["`: When converting `text: "...", options: ["a", "b"]` to template literals, the regex stops at the first `"` which is inside the `options: [...]` array, not the closing of `text:`. The fix: use a more specific regex that requires the closing `"` to be followed by `,` and then a known next field, or process line-by-line with a proper parser instead of regex.

## When the file is JS literal data (not TS) — same skill applies

This skill's techniques work for `.js` files containing a single `const quizData = { chapters: [...] };` literal too. The output schema in this case is whatever the existing JS file uses — don't invent a TS interface. Just regenerate the JS literal block with clean strings. Validation is the same: `node --check file.js` for syntax, then `new Function("module", code + "\nmodule.exports = quizData;")` to actually load and inspect fields.

Use case: vanilla HTML/JS quiz apps (no build step, served via `python3 -m http.server`) where the data file is plain JS.

## Recovery decision tree — when escape errors are widespread

After ONE failed regex pass on a corrupted data file, follow this decision tree before trying another patch:

1. **How many corrupted lines?** Count the regex-escape errors. If ≤ 3, try targeted patches. If 5–10, try line-by-line parser (write a small state machine that knows field boundaries — slower but safer). If 10+ or pattern is random, STOP patching.

2. **Can the user provide clean source?** The cleanest recovery for 10+ random escape errors is **regenerate from clean source**. Options:
   - Ask user to paste the original clean content (user can usually find it)
   - Regenerate from a known-good reference (e.g., regenerate quiz questions from the textbook's chapter progression using your own knowledge — questions don't have to be identical, they just need to match the schema)
   - Both — user provides, you reformat to schema.

3. **Don't burn 30+ minutes on regex rescue** when regenerate takes 5 minutes. Patching 50-chapter data files via regex is a losing game.

This was learned the hard way: I made an over-aggressive regex pass that corrupted 7+ valid lines (`text: "What does ...` → `text: What does ...` with opening quote stripped). The undo was harder than just regenerating from scratch.

## Verification — load + count + per-chapter breakdown

After any data file is written, ALWAYS run a strict validation pass before committing:

```bash
node --check data.js   # syntax only — silent on some quote issues
node -e '
const fs = require("fs");
const code = fs.readFileSync("data.js", "utf-8");
const m = { exports: {} };
new Function("module", code + "\nmodule.exports = quizData;")(m);
const d = m.exports;
// Per-chapter summary
d.chapters.forEach(c => {
  const types = c.questions.reduce((acc, q) => {
    acc[q.type] = (acc[q.type]||0)+1; return acc;
  }, {});
  console.log(`Bab ${c.id}: ${c.questions.length} soal (${Object.entries(types).map(([k,v])=>k+":"+v).join(", ")})`);
});
console.log("Total:", d.chapters.reduce((s,c) => s + c.questions.length, 0));
'
```

`node --check` is silent on some issues (inner unescaped quotes in `"..."` strings pass `--check` but fail `new Function`). Always do BOTH checks. The `new Function` form is the gold standard — it actually parses and runs the data, surfacing any errors that would hit the browser.

## Browser verification before commit

For web-app data files (HTML/JS quiz, etc.), after the data loads cleanly in Node:

1. `python3 -m http.server <port> > /tmp/server.log 2>&1 &` (or `terminal(background=true)`)
2. `curl -sS http://localhost:<port>/<file> -o /dev/null -w "HTTP %{http_code}\n"` for each asset (index.html, data.js, app.js, style.css)
3. `browser_navigate(url: "http://localhost:<port>/")` then `browser_snapshot()` to confirm UI renders
4. Click through 2-3 questions to confirm quiz logic works (correct/wrong feedback visible, next button enables)
5. `process(action="kill", session_id=...)` to stop the server
6. THEN commit

Skipping browser verification = shipping broken UI. Boss has flagged broken quiz apps multiple times.

## JS string escape recovery (when broken `.js` data file)

If a `.js` data file has many `\'` escape artifacts from JSON-to-JS conversion, the cleanest fix is to rewrite the file to use **template literals** for any string field that may contain apostrophes. Don't try to fix one escape at a time — it's not scalable and easy to introduce new bugs.

```python
# Robust approach: process line by line, don't rely on regex across lines
import re

text_pattern = re.compile(r'(text:\s*)"((?:[^"\\]|\\.)*)"')
def fix_text_field(match):
    prefix = match.group(1)
    body = match.group(2)
    # Decode the body (handles \" inside the string)
    try:
        decoded = json.loads(f'"{body}"')
    except json.JSONDecodeError:
        decoded = body  # fallback: use raw
    # Use template literal - body can contain ' and " freely
    safe = decoded.replace('\\', '\\\\').replace('`', '\\`').replace('${', '\\${')
    return f"{prefix}`{safe}`"

new_content = text_pattern.sub(fix_text_field, content)
```

But the line-by-line regex still has the over-greedy problem above. The real fix is to **rewrite the data file from a known-good source** (e.g., regenerate via Python script that emits clean JS) rather than trying to patch corrupt source.

## When the corruption is too widespread to fix (e.g., 8+ random escape errors in 50 chapters of data), **the better move is to ask the user to provide clean source data, or to skip the data layer fix and document the issue** rather than spend 30+ minutes on a regex that may make things worse.

## Support scripts

- `scripts/js-escape-recovery.py` — automated backup + fix + validate for the `\'`-in-`"..."` problem. Run `python3 scripts/js-escape-recovery.py <broken-file.js>` to attempt a safe recovery (auto-backs up to `.bak` first). If fix doesn't fully resolve, restore and try a different approach.

## Reference notes

- `references/recovery-recipe-via-regen.md` — when regex patch fails, regenerate from textbook progression instead. Includes a working question-template + browser-verify sequence used on `japan-kaiwa-quiz` (50 bab, 234 soal).

## Tools used

- `read_file` — read both schema file and raw input
- `write_file` — write the parser script + TS output to /tmp/
- `execute_code` — run the parser, validate counts
- `patch` — apply edits to project file (more reliable than terminal sed for multiline)
- `terminal` — npm build, git operations, server start for visual verify

## Example invocation

User says: "kamu samain format nya dulu kaya kemaren semua kotoba nya baru upload ke github"

→ 1. Read `src/data/vocab.ts` for schema
→ 2. Read `kotoba.txt` raw (likely broken JSON)
→ 3. Write Python parser to /tmp/parse-kotoba.py
→ 4. Run, check per-chapter counts, flag suspicious entries
→ 5. Write TS output, patch vocab.ts
→ 6. npm run build
→ 7. Visual verify via browser at `/?bab=bab-N`
→ 8. Commit + push via helper script
