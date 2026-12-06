# Next App Router Quiz Scaffold — directory map

This template is the verified-working scaffold from the Boss's JP vocab quiz project (Minna no Nihongo Seri 2, June 2026). Drop these files into a fresh `create-next-app` project and they wire up immediately.

## Files in this template

```
src/
  app/
    page.tsx                  # Server Component, chapter selector + QuizPlayer host
  components/
    QuizPlayer.tsx            # Client Component, 3-phase state machine
  data/
    types.ts                  # Vocab, Chapter, Question, AnswerRecord types
    vocab.ts                  # Per-chapter data + totalVocabCount helper
    quiz.ts                   # Pure functions: createRng, shuffle, buildQuestions
```

## Quick-recipe to adapt for a new vocab dataset

1. Replace the data in `src/data/vocab.ts` with your own chapters/words
2. Adjust labels in `src/app/page.tsx` (header text, footer)
3. Change color theme in `QuizPlayer.tsx`:
   - `bg-rose-600` → your primary
   - `bg-emerald-500` → correct state
   - `border-rose-500` → wrong state

## Verify it works after adapting

```bash
cd <project>
npx tsc --noEmit                                # expect 0 errors
npx next build 2>&1 | tail -10                 # expect "Compiled successfully"
npx next start -p 3737 &
sleep 2
curl -sS http://localhost:3737/ | grep -c "Mulai Kuis"   # expect >= 1
browser_navigate(url="http://localhost:3737/?bab=bab-1")
browser_vision(question="Does the quiz UI render with kanji and Indonesian choices?")
pkill -f "next start"
```

If tsc passes, build passes, curl returns content, AND vision confirms layout — you're shipping.

## What's intentionally NOT in the template

- **No backend / database** — pure static data, fits Boss's single-player learning tool pattern
- **No auth** — Boss's projects are personal-use, single-user
- **No tests** — for a 4-file MVP, manual browser verify is faster; add tests only when logic gets complex (e.g. spaced-repetition scheduler)
- **No i18n** — UI is Indonesian + kanji, the only "language switching" is between kanji prompt and hiragana hint
- **No audio / TTS** — Japanese TTS is a separate skill (`local-voice-chatbot`), keep this scaffold lean
