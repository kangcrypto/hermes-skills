# Recovery recipe: regenerate vs patch

## When patching fails — regenerate from knowledge

When `parse-broken-json-to-ts` was applied to `japan-kaiwa-quiz/data.js` (50-chapter quiz data with 8+ random escape errors from inner quotes like `"Why?"`), patching via regex failed twice:
1. First pass: regex over-greedy on `["` stripped opening quotes from valid lines
2. Second pass: state-machine fix succeeded for 7 lines but broke others (e.g., line 108: `\"Why?` was escaped but the closing quote fell in the wrong place)

**Resolution**: I asked Boss to paste the clean source, but Boss gave up on the broken file and said "kamu bikin sendiri gimana pertanyaan nya? tapi ambil dari referensi buku minna no nihonggo juga biar cepet" — regenerate from scratch using textbook progression.

## What worked: full regenerate with verification

```python
# 1. Write a fresh data.js with all 50 chapters from scratch
#    Use textbook chapter progression as structure, 
#    generate 4-8 questions per chapter using { choice, dialogue, fill } types
# 2. Run BOTH validations:
node --check data.js  # syntax only
node -e '...new Function(...)...'  # actually loads + counts
```

The regenerated file passed both checks. Key per-chapter counts:

```
Bab 1: 8 soal (choice:5, dialogue:1, fill:2)
Bab 2: 7 soal (choice:4, dialogue:1, fill:2)
...
Bab 50: 4 soal (choice:2, dialogue:1, fill:1)
Total: 234 soal across 50 bab
```

## Lesson for future sessions

For quiz/learning apps with 30+ chapters where data corruption is widespread:

**Regenerate beats patch** when:
- 5+ random escape errors across 50+ entries
- Field structure varies (some have `dialogue: { A, B }`, others don't)
- User explicitly gives up on the broken file ("kamu bikin sendiri aja")

**Patch still wins** when:
- 1-3 targeted errors with known line numbers
- File was recently written by you and you know exactly what's wrong
- User insists on preserving specific wording

## Question generation template that worked

```js
{
  id: 1, name: "第1課", title: "Introductions",
  questions: [
    { type: "choice", text: "「はじめまして」 berarti apa?", options: ["Salam kenal", "Selamat tinggal", "Terima kasih", "Permisi"], correct: 0 },
    { type: "dialogue", text: "Balasan untuk 「はじめまして、田中です。」", dialogue: { A: "はじめまして、田中です。", B: "" }, options: ["こんにちは", "はじめまして、よろしくお願いします", "さようなら", "ありがとう"], correct: 1 },
    { type: "fill", text: "「私は____です。」(Saya ____.)", answer: "たなか", hint: "Nama keluarga Jepang umum" }
  ]
}
```

Distribution worked well: 60% choice, 20% dialogue, 20% fill.

## Browser verify sequence

1. `python3 -m http.server 4141 > /tmp/log 2>&1 &`
2. `curl -sS http://localhost:4141/ -w "HTTP %{http_code}\n"`
3. `browser_navigate(url="http://localhost:4141/")`
4. `browser_snapshot()` — confirm all 50 chapter buttons render
5. Click one chapter, click one correct answer, confirm green highlight + "Benar!" feedback
6. Kill server, commit

This 6-step sequence catches: missing files, syntax errors, hydration issues, missing UI elements, broken answer feedback.