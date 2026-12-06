# Vanilla Quiz Pitfalls (HTML + JS, no build)

Specific gotchas for the no-build-step vanilla HTML/JS quiz pattern (data.js + app.js + index.html + style.css + readings.js, served with `python3 -m http.server`). Used for Boss's `Japan-Kaiwa-Quiz` and `Japan-Particle-Quiz`.

Each pitfall below bit me at least once. Read this **before** building any Japanese/foreign-language quiz in this stack.

## Japanese IME input: `lang="ja"` + `spellcheck="false"` are non-negotiable

For any text input where Boss types Japanese (hiragana/katakana/kanji) on mobile or desktop, default to these attributes on `<input type="text">`:

```html
<input type="text" id="answer-input" lang="ja"
       placeholder="答えを入力 (Type your answer...)"
       autocomplete="off"
       autocapitalize="off"
       autocorrect="off"
       spellcheck="false"
       inputmode="text">
```

Why each attr:
- `lang="ja"` — Android Chrome / iOS Safari use this to enable the Japanese IME keyboard. Without it, the system keyboard may show Latin layout and reject kana input
- `autocomplete="off"` — prevents browsers from offering saved text that interferes with the IME
- `autocapitalize="off"` — prevents first-letter capitalization (ruins kana input)
- `autocorrect="off"` — disables auto-correct (English spelling suggestions break kana)
- `spellcheck="false"` — disables spell check underline (red squiggles under kana distracts)
- `inputmode="text"` — explicit signal to mobile that this is free text input

Boss will report "input gak bisa diisi Japanese characters" if you skip this. Same pattern applies to `<textarea>` if Boss types Japanese there.

## Kanji lookup with position tracking — avoid partial-match traps

Naive kanji finder:
```javascript
// ❌ BAD — matches "日" and "本" inside "日本", returning both
for (const k of Object.keys(kanjiReadings).sort((a,b) => b.length - a.length)) {
    if (text.includes(k)) found.push({kanji: k, reading: kanjiReadings[k]});
}
```

If `kanjiReadings` has both `日本: にほん` AND `日: ひ` AND `本: ほん`, sorting by length descending gives `日本` first, but then the loop finds `日` next and matches it INSIDE the already-found `日本`. Result: redundant reading entries, sometimes contradicting meanings.

Correct: track covered positions, skip any kanji whose span overlaps:
```javascript
function getReadings(text) {
    if (!text || typeof kanjiReadings === "undefined") return [];
    const found = [];
    const seen = new Set();
    const positions = []; // ranges already covered
    const isCovered = (start, end) =>
        positions.some(([s, e]) => start < e && end > s);
    const keys = Object.keys(kanjiReadings).sort((a, b) => b.length - a.length);
    for (const k of keys) {
        if (seen.has(k)) continue;
        let from = 0;
        let idx;
        while ((idx = text.indexOf(k, from)) !== -1) {
            const end = idx + k.length;
            if (!isCovered(idx, end)) {
                found.push({kanji: k, reading: kanjiReadings[k]});
                seen.add(k);
                positions.push([idx, end]);
                break;
            }
            from = end;
        }
    }
    return found;
}
```

Always extract kanji from **all relevant fields** of a question object (text, hint, dialogue lines, options), not just the main text:
```javascript
function getQuestionReadings(q) {
    const parts = [q.text || "", q.hint || ""];
    if (q.dialogue) Object.values(q.dialogue).forEach(line => parts.push(line));
    if (Array.isArray(q.options)) q.options.forEach(opt => parts.push(opt));
    return getReadings(parts.join(" "));
}
```

## Recovering corrupted `readings.js` (or any kanji dict) via regex extraction

When `node --check readings.js` fails with "Unexpected string" mid-file, the file has been corrupted (manual edit error, partial paste, or merge gone wrong — one stray `};` early-close is enough to brick it). Don't try to fix it manually.

Recover by extracting **all valid key: value pairs** anywhere in the file:
```python
import re
with open("readings.js") as f: content = f.read()
entries = re.findall(r'"([^"]+)":\s*"([^"]+)"', content)
seen = set()
unique = [(k, v) for k, v in entries if k not in seen and not seen.add(k)]
# Re-write as clean file (sort: longest keys first → bias toward compound words)
output = "const kanjiReadings = {\n"
sorted_entries = sorted(unique, key=lambda x: (-len(x[0]), x[0]))
lines = [f'  "{k}": "{v}"{"," if i < len(sorted_entries)-1 else ""}'
         for i, (k, v) in enumerate(sorted_entries)]
output += "\n".join(lines) + "\n};\n"
with open("readings.js", "w") as f: f.write(output)
```

This rescued Boss's `kanjiReadings` from a broken merge: 372 entries recovered from 277 lines of corrupted source.

Verify: `node --check readings.js` exits 0; `eval(readFileSync("readings.js"))` returns `Object.keys(kanjiReadings).length` matching your unique count.

## Reading coverage check: figure out which kanji you need

Before claiming "all furigana work", measure coverage:

```python
import re

with open("data.js") as f: quiz = f.read()
with open("readings.js") as f: readings = f.read()

quiz_text = re.sub(r'["\',\[\]\{\}\d:a-zA-Z\.\?\!\s()/\-_]+', ' ', quiz)
quiz_kanji = set(c for c in quiz_text if re.match(r'[\u4e00-\u9fff]', c))

registered = set(m for m in re.findall(r'"([^"]+)":', readings))
existing_kanji = set()
for r in registered:
    for c in r:
        if re.match(r'[\u4e00-\u9fff]', c):
            existing_kanji.add(c)

missing = sorted(quiz_kanji - existing_kanji)
print(f"Quiz uses {len(quiz_kanji)} kanji; readings covers {len(existing_kanji)}; missing {len(missing)}")
print(f"Missing: {''.join(missing[:50])}")
```

Output tells you exactly which kanji to add. For Boss's Japan-Kaiwa-Quiz: 197 kanji used, 213 in readings, **75 missing** — adding those was the difference between "furigana never shows up" and "every question has furigana for every kanji".

## Browser cache: bypass with `?bust=N` query param on local server

Python's `python3 -m http.server` doesn't send no-cache headers. When you edit a JS file and reload the page, the browser often serves the old version from disk cache. Symptom: `node --check` passes on the new file, but `browser_console(expression="Object.keys(kanjiReadings).length")` returns the old count.

Fix: append a cache-busting query param to the URL: `http://localhost:4547/?bust=12345`. Each test gets a fresh cache miss.

```python
browser_navigate(url="http://localhost:4547/?bust=555")
browser_click(...)
browser_navigate(url="http://localhost:4547/?bust=556")  # reload — fresh cache
```

Production deploy to GitHub Pages / Netlify / Vercel doesn't have this problem — they send proper cache-busting headers via content-hashed asset URLs (`/assets/index-abc123def.js`).

## README examples must match the project's actual topic

When writing README examples for a project, **open the project's actual `data.js`** and base examples on real question objects. Don't pull examples from a sibling project even if the structure is identical.

Concrete bug from this session: I copy-pasted "「会社員」 artinya?" (a vocab question about jobs) into the particle quiz README, but particle quiz is about grammar particles (は/も/の/を/に/へ/で/と), not vocab. Boss caught it instantly: "ini yang particle tipe soalnya salah ni malah copy paste yang kaiwa". Fix: replace with actual particle examples like "「わたしは学生です」 — What does 「は」 mark?".

Rule: every section in a project README should pass "would this example still be valid if I switched the project name to another project?" If not, the example is project-specific and needs to be sourced from that project's actual data.

## Quick verification ritual for vanilla quizzes

```bash
# 1. JS parses without errors
node --check data.js
node --check app.js

# 2. data.js structure valid (catch missing commas, wrong types)
node -e '
const fs = require("fs");
const m = { exports: {} };
const code = fs.readFileSync("data.js", "utf-8") + "\nmodule.exports = quizData;";
new Function("module", code)(m);
const d = m.exports;
console.log("Chapters:", d.chapters.length);
console.log("Types:", [...new Set(d.chapters.flatMap(c => c.questions.map(q => q.type)))]);
console.log("Total:", d.chapters.reduce((s,c) => s + c.questions.length, 0));
'

# 3. Start local server (background, with notify_on_complete)
cd <project> && python3 -m http.server <port>

# 4. Curl all files return 200
for f in index.html style.css data.js app.js readings.js; do
  curl -sS http://localhost:<port>/$f -o /dev/null -w "$f HTTP %{http_code} %{size_download}b\n"
done

# 5. Browser navigate with CACHE BUST + vision check
browser_navigate(url="http://localhost:<port>/?bust=12345")
browser_vision(question="Does the chapter select screen render with all chapter cards?")

# 6. Click into one chapter, verify quiz screen + furigana
browser_click(ref=<first_chapter>)
browser_console(expression="document.querySelectorAll('.option-btn').length + ' options, has furigana btn: ' + !!document.getElementById('furigana-btn')")
browser_vision(question="Does the quiz screen show question + 4 options + score + furigana button (if kanji)?")

# 7. Try a fill question (different layout)
# Click "Next" through choice questions until you hit a fill type, then verify input field

# 8. Kill server
process(action="kill", session_id=<session_id>)
```

## Mobile-specific fill input bugs — focus timing + tap targets + button type

The IME attributes above (lang, autocorrect, autocapitalize, spellcheck, inputmode) are necessary but **not sufficient** for mobile to work right. Three more patterns bit me when Boss tested `Japan-Particle-Quiz` from a Xiaomi HP after the IME attrs were already in place — desktop headless passed with flying colors but Boss's HP couldn't accept input or tap Submit.

### 1. `<button>` defaults to `type="submit"` — always explicit `type="button"`

```html
<!-- ❌ WRONG — implicit submit, can cause form submit if a parent ever wraps in <form> -->
<button id="submit-typing" class="btn primary">Submit</button>
<button id="next-btn"     class="btn primary hidden">Next →</button>

<!-- ✅ RIGHT — explicit type prevents any future form-submit surprise -->
<button id="submit-typing" type="button" class="btn primary submit-btn">Submit</button>
<button id="next-btn"     type="button" class="btn primary hidden">Next →</button>
```

Symptom: works fine until someone wraps the inputs/buttons in a `<form>` (analytics, search-as-you-type, autocomplete). Then click-on-Submit silently submits an empty form, or focus jumps to the URL bar. **Always set `type="button"` on any non-form-submit button** — costs 0 design but saves a future `git bisect` session.

### 2. `<input>.focus()` immediately after `display: none → block` causes mobile keyboard jump

On iOS Safari + MIUI Chrome, calling `.focus()` in the same frame as `.classList.remove('hidden')` causes the soft keyboard to open BEFORE the browser has computed the input's final position. Result: the page scrolls to a stale position, the keyboard covers the Submit button, and the user thinks "I can't tap submit".

Fix — defer focus with double-`requestAnimationFrame` and use `focus({ preventScroll: true })`:

```js
} else if (q.type === 'fill') {
    elements.inputArea.classList.remove('hidden');
    elements.answerInput.value = '';
    // Defer focus until after layout settles — prevents mobile keyboard jump
    requestAnimationFrame(() => {
        requestAnimationFrame(() => {
            elements.answerInput.focus({ preventScroll: true });
        });
    });
}
```

`preventScroll: true` stops the browser auto-scrolling to bring the input into view (on mobile, the soft keyboard handles its own scroll, so auto-scroll-on-focus is double-scrolling).

### 3. Mobile tap targets too small / input crammed beside Submit — wraps needed

A side-by-side `<input> + <button>` in a flex row renders fine on desktop but Submit becomes ~50px wide on mobile — easy to miss-tap. Wrap to full-width stacked rows under 600px viewport width, with 48px min-height (iOS HIG-compliant tap target):

```css
.input-area {
    display: flex;
    gap: 8px;
    margin-bottom: 16px;
}
.answer-input {
    flex: 1;
    min-width: 0;
    padding: 14px 18px;
    border: 2px solid var(--border);
    border-radius: var(--radius-md);
    font-size: 1.06em;
    background: var(--surface);
    color: var(--text);
    transition: border-color var(--transition), box-shadow var(--transition);
    font-family: inherit;
    touch-action: manipulation;                               /* disable 300ms double-tap delay */
    -webkit-tap-highlight-color: transparent;                 /* remove gray flash on tap */
}
.answer-input:focus {
    outline: none;
    border-color: var(--primary);
    box-shadow: 0 0 0 3px rgba(91, 62, 138, 0.12);
}
.submit-btn {
    touch-action: manipulation;
    -webkit-tap-highlight-color: transparent;
    white-space: nowrap;
}

@media (max-width: 600px) {
    .input-area { flex-wrap: wrap; }
    .answer-input { flex: 1 1 100%; min-height: 48px; }   /* full-width row, iOS HIG tap target */
    .submit-btn   { flex: 1 1 100%; min-height: 48px; }   /* full-width row below input */
}
```

`touch-action: manipulation` is the unsung hero — it disables the 300ms tap delay browsers add on non-responsive pages AND removes the "double-tap to zoom" warning. Without it, every tap on a small element has 300ms latency before the click fires, which makes the quiz feel broken on mobile even when it isn't.

### Mobile verification recipe — headless with mobile viewport + Android UA

Desktop headless (`viewport=1280×800`) won't catch ANY of the above. Boss will say "works for me" but their Xiaomi says "can't type, can't click submit". Always re-test on mobile after any input-related change:

```python
# Spawn a headless browser with mobile viewport + Android Chrome UA
mcp_stealth_browser_spawn_browser(
    headless=True,
    viewport_width=393,        # Pixel-class width
    viewport_height=844,       # Pixel-class height
    user_agent="Mozilla/5.0 (Linux; Android 13; Mi 11) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
)
mcp_stealth_browser_navigate(url="http://localhost:<port>/?cb=mobile1")   # cache-bust

# Drive the full fill flow with real-like interactions
mcp_stealth_browser_click_element(selector="#answer-input")            # tap to focus
mcp_stealth_browser_type_text(selector="#answer-input",
                              text="は", delay_ms=100)                  # real keyboard event
mcp_stealth_browser_take_screenshot(file_path="/tmp/after-type.png")   # visual confirm char in input
mcp_stealth_browser_click_element(selector="#submit-typing")           # tap to submit
mcp_stealth_browser_execute_script(script="""(() => JSON.stringify({
    feedback: document.getElementById('feedback').textContent,
    nextVisible: !document.getElementById('next-btn').classList.contains('hidden')
}))()""")
# Expect: feedback shows Correct/Wrong, next btn visible → end-to-end works on mobile viewport
```

Then visually confirm via `vision_analyze` that:
- Input is full-width on row 1 (393 viewport)
- Submit button is full-width on row 2 below it (not crammed beside input)
- After typing `は`, the character actually appears inside the input box
- After clicking Submit, the green/red feedback box appears and Next button shows

If the headless mobile screenshot **looks right but Boss still reports "can't tap"**, the cause is almost always (a) browser cache serving old HTML/CSS/JS, or (b) an IME keyboard conflict with the input attributes. Fix (a) via `?cb=<unique>` cache-bust on hard reload; fix (b) by removing one attr at a time (start with `inputmode="text"` — some Japanese IMEs only want `inputmode="kana"` or no inputmode at all).

## State-machine helpers must also call `showScreen(...)` — DOM rebuild alone doesn't switch view

Symptom (happened on Japan-Particle-Quiz, reported as "Back to Topics button gabisa di klik setelah kuis selesai"):

```js
// ❌ Broken — rebuilds grid but DOES NOT switch the active screen
function initChapterSelect() {
    elements.chapterGrid.innerHTML = '';
    quizData.chapters.forEach(chapter => {
        const card = document.createElement('div');
        card.className = 'chapter-card';
        card.innerHTML = `...`;
        card.addEventListener('click', () => startQuiz(chapter));
        elements.chapterGrid.appendChild(card);
    });
    // ← missing: showScreen('chapterSelect');
}

elements.backBtn.addEventListener('click', initChapterSelect);
elements.homeBtn.addEventListener('click', initChapterSelect);
```

User-visible result: button click registers, listener fires, chapter cards get rebuilt with fresh click handlers — but the `.active` class never leaves the quiz/result screen, so the chapter-select view stays `display: none`. Looks like the button "does nothing". The same bug bites multiple buttons because they share the handler (`#back-btn` from quiz screen AND `#home-btn` from result screen both broken by one omission).

**Fix — one line**: every state-transition function ends with `showScreen(...)`. `startQuiz`, `showResults`, and `initChapterSelect` all need it.

```js
function initChapterSelect() {
    elements.chapterGrid.innerHTML = '';
    quizData.chapters.forEach(chapter => { /* ... */ });
    showScreen('chapterSelect');   // ← the missing line
}
```

Class-level rule: any function whose name says it returns to a specific screen (`back`, `home`, `goToMenu`, `initLobby`, `returnToList`) must both rebuild the relevant DOM **and** call `showScreen(...)`. Pair them in a code-review checklist:

| Handler | Must call |
|---|---|
| `backBtn → initChapterSelect` | `showScreen('chapterSelect')` |
| `homeBtn → initChapterSelect` | `showScreen('chapterSelect')` |
| `chapterCard → startQuiz` | `showScreen('quiz')` |
| `nextBtn → lastQuestion` | `showScreen('result')` |

### Debugging a "button does nothing" report — fast headless recipe

Don't reach for full vision screenshots first. Reproduce with `mcp_stealth_browser` + a 5-line JS expression to diff `.screen.active` before/after the click:

```js
(() => {
  const before = document.querySelector('.screen.active').id;
  document.querySelector('#home-btn').click();
  const after = document.querySelector('.screen.active').id;
  return JSON.stringify({before, after});   // {"before":"result-screen","after":"result-screen"} = bug confirmed
})()
```

If `before === after` AND the click handler DID fire (verify by attaching a one-shot listener: `btn.addEventListener('click', () => window.__clicked = true)` then check), the handler ran but the function it called had a **silent side-effect-only path** (rebuild DOM, no screen switch). Look for missing `showScreen(...)` calls. This pattern separates "click handler isn't bound" (different bug class) from "handler ran but forgot to update view state" — the latter is the dominant class in screen-toggle SPAs.

### Verify cache busting actually took effect

When the fix is to a `.js` file loaded via `<script src="app.js">` and the local server (`python3 -m http.server`) sends no cache headers, the browser will sometimes serve the OLD app.js even after you confirm the patch is on disk via `grep`. To prove the new file is loaded:

```bash
# Server-side proof — grep the served file for the patch line
curl -s "http://localhost:<port>/app.js" | grep -n "showScreen('chapterSelect')"
# Expect: line-numbered match. If empty, browser may be serving cached
```

```js
// Browser-side proof (after navigating with cache-bust query param)
browser_navigate(url="http://localhost:<port>/?cb=2")     // cache-bust param
// Then run the diff-execute_script test above and confirm `after` flips
```

The `?cb=2` (or any unique query string) makes the browser treat it as a fresh URL and skip the cached `app.js`. Without it, headless browsers especially love to serve stale JS for hours.

## Deploy options

- **GitHub Pages**: push to `main`, enable Pages in repo settings, URL becomes `https://<owner>.github.io/<repo>/`
- **Vercel**: drag folder to Vercel dashboard or `vercel deploy --prod`
- **Netlify**: drag folder to Netlify drop zone
- **VPS / any static host**: `scp -r ./* user@server:/var/www/quiz/`
- **Local**: `python3 -m http.server` then open browser

No build step needed anywhere. Pure static files.