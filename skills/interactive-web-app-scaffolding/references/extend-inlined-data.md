# Extending an inlined data object (single-file HTML prototype)

The class of task: Boss has a working single-file HTML prototype with all its data inlined as a `const lessonsData = { ... }` (or `quizData`, `chaptersData`, whatever) inside the `<script>` tag. The first N entries are filled; entries N+1 onward are placeholders or missing. Boss says "isi sisanya" / "fill the rest" / "lanjutkan sampai bab X".

This is **distinct from** both greenfield scaffolding (this skill's main scope) and adding chapters to a TypeScript data file (`src/data/vocab.ts`). The data lives inside a `<script>` tag, the schema is whatever the original author used, and the original code may have latent bugs that only surface once you actually navigate the data.

## Workflow — 5 steps

### Step 1: Read the schema, don't invent one

The first 5 (or however many) entries define the contract. Before writing a single new entry, look at every field used by an existing one and mirror it exactly:

```javascript
// Original schema (from existing entries)
{
  id: 1,
  number: "01",
  title: "Salam dan Perkenalan Diri",
  jpTitle: "自己紹介 (Jikoshōkai)",
  description: "...",
  estimatedTime: "25 menit",
  vocab: [ { jp, romaji, meaning, type }, ... ],
  grammar: [ { title, explanation, examples: [ { jp, romaji, meaning }, ... ] }, ... ],
  dialogues: [ { title, lines: [ { speaker, text, romaji }, ... ] }, ... ],
  exercises: [ { type, question, options, correctIndex, explanation }, ... ],
  summaryPoints: [ "point 1", "point 2", ... ]
}
```

Check which fields are **always present** vs **optional** (e.g. `exercises: []` and `dialogues: []` are valid placeholders for the first few chapters; later chapters should have real content).

Don't invent a new field. Don't skip a required field. Don't reorder. The render functions in the page assume the original shape.

### Step 2: Generate the new entries in a separate file, then merge

Writing 20 chapters of structured data inline in chat is error-prone (line numbers, escaping, truncation). Write to a Python scratch file, build the data structure, then dump as JavaScript object literal text:

```python
# 1. Build data as Python dicts/lists (clean syntax, easy to debug)
lessons = {}
for n in range(6, 26):
    lessons[n] = {
        "id": n,
        "number": f"{n:02d}",
        "title": "...",
        "jpTitle": "...",
        "vocab": [ { "jp": ..., "romaji": ..., "meaning": ..., "type": ... }, ... ],
        "grammar": [ ... ],
        "dialogues": [ ... ],
        "exercises": [ ... ],
        "summaryPoints": [ ... ]
    }

# 2. Dump as JS object literal text
out = ""
for n in sorted(lessons):
    out += f"            {n}: {{\n"
    out += f'                id: {n},\n'
    out += f'                number: "{n:02d}",\n'
    # ... etc
    out += "            },\n\n"

with open("/root/_lessons_combined.txt", "w") as f:
    f.write(out)
```

Then patch the HTML by replacing a placeholder anchor (e.g. `__LESSONS_6_TO_25__`) with the file contents. This is the "patch + merge" pattern — keeps the original file's hand-written structure intact and only adds the new bulk.

### Step 3: Validate JS syntax IMMEDIATELY after merging

After every merge, extract the `<script>` block and run `node --check` on it:

```bash
python3 -c "
import re
with open('/root/minna-web-nihongo.html') as f: html = f.read()
script = re.search(r'<script>(.*?)</script>', html, re.DOTALL).group(1)
open('/tmp/_check.js', 'w').write(script)
"
node --check /tmp/_check.js
```

If it fails, see the "Missing comma between object literals" pitfall below.

### Step 4: Render-pipeline review — look for latent show-stoppers

The data layer being full now means you can finally exercise the original code end-to-end. While you're here, scan for these cheap-to-spot bugs that bite the moment you actually click around:

- **View switcher doesn't handle the target view** — e.g. `function showView(view) { if (view === 'home') {...} else if (view === 'lessons') {...} }` with no `else if (view === 'lesson')` branch. Calling it for the lesson view is a silent no-op and the page goes blank. Grep for the function, list the views it handles, compare to the views defined in HTML.
- **Hardcoded counts** — "3/12 Pelajaran" in a card where `Object.keys(lessonsData).length` is now 25. Search for digits-near-"Pelajaran" or any literal that should derive from the data.
- **Init arrays sized to the old data** — e.g. `userProgress = { 1: {}, ..., 5: {} }` and the system tries to look up `userProgress[20]`. Either widen the init array or add a defensive fallback (`if (!userProgress[id]) userProgress[id] = {...}`).
- **Card grid that slices the first N** — `Object.keys(data).slice(0, 3)` is fine; `Object.keys(data).slice(0, 3)` rendered as a 12-column fixed grid is not. Make sure layouts adapt to the new count.

Fix them inline in the same session — Boss has the file open, won't want a separate PR for "the original was buggy".

### Step 5: Visual verify in browser with cache-bust

```bash
# Local server
cd /root && python3 -m http.server 8765 &

# Browser navigate with cache-bust (HTTP server sends no cache headers)
mcp_stealth_browser_navigate(url="http://localhost:8765/<file>.html?v=1")
browser_console(expression="Object.keys(lessonsData).length + ' chapters loaded'")
browser_vision(question="Does the chapter list render all 25 cards? Any visual issues?")
```

The `?v=N` query param busts the cache — same trap as the vanilla-quiz-pitfalls ref.

## Pitfall: Missing comma between object literals → wrong line number

When you concatenate two valid-looking object literals with nothing in between, **node --check reports "SyntaxError: Unexpected number" pointing to the next property key, not the missing comma**:

```javascript
const lessonsData = {
    12: {
        summaryPoints: ["..."]
    }
              // ← forgot comma here
    13: {      // ← error reported here: "Unexpected number 13"
        id: 13,
    }
}
```

The error message and line number are misleading — they point to the next entry, not the boundary. **Always look at the line ABOVE the reported error line for a missing comma** (or trailing `}` without `,`).

Multi-chunk merges hit this twice — once per junction between the original code and your new bulk. After every `node --check` failure:

1. Note the reported line
2. Walk backward from that line
3. Find the nearest `}` that isn't followed by `,`
4. Add the comma

Defensive measure: **always end your injected bulk with `,\n\n` on the closing brace** of each entry, and start the next entry on its own line. Don't rely on "we'll add commas later" — the human/AI concatenating the data will forget at least one.

Quick grep to find every junction at risk:

```bash
# Find every "}" followed (after whitespace) by a digit-keyed property on the next line
grep -nE '^\s+\}\s*$' <file> | head -5  # candidate closers
# Then for each, check the line 1-2 below for a missing comma
```

## Pitfall: Babel/parser bails at the first syntax error, not the last

If your merge introduced TWO missing commas, `node --check` will only report the first one. After fixing, re-run — the second will then surface. Budget 2-3 iterations of "fix, re-check, fix again" when merging large inlined data blocks.

## Pitfall: `node --check` line numbers don't match your editor

When you extract the `<script>` to a temp file and run `node --check` on the temp file, the line numbers in the error are relative to the temp file (which has no `<script>` tag, no HTML above it, no minified bundle). The line you need to fix is in the original HTML. Translate:

- Temp file line N → HTML line N + (lines of HTML before the `<script>` tag)
- OR just `grep -n` the pattern from the error message in the original HTML directly

## Pitfall: rendered-quote characters in pasted source

If you copy-paste vocab/grammar text from a book PDF, the quotes may be typographic (`"`, `'`, `'`) instead of ASCII (`"`, `'`). Inside a JS string literal, the typographic ones are valid (string contents), but they break any subsequent grep / extract / re-paste workflow. Run a sanitize pass before injecting:

```bash
sed -i 's/“/"/g; s/”/"/g; s/‘/'\''/g; s/’/'\''/g' <bulk_file>
```

## Pitfall: trailing comma in last array element

JSON spec forbids trailing commas, but JavaScript allows them. `node --check` accepts `[1, 2, 3,]`. The original file's array closures may or may not have trailing commas. Match the original style — don't be the one entry that adds or removes a trailing comma, it makes diffs noisy.

## Pitfall: chapter ID vs chapter number formatting

If chapter 1 has `id: 1, number: "01"`, then chapter 6 must be `id: 6, number: "06"`. Mismatched formatting (e.g. `number: "6"`) will break the "BAB 06" badge rendering. Use zero-padding consistently — `f"{n:02d}"` in Python, `(n).toString().padStart(2, '0')` in JS.
