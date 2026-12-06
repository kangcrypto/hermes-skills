# Reference: Choice button block in QuizPlayer context

This is the exact block that ships in `/root/.openclaw/workspace/jp-vocab-quiz/src/components/QuizPlayer.tsx`. Pull from this when building similar quiz components.

## Full TSX block

```tsx
{/* Choices */}
<div className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-2">
  {q.choices.map((c, idx) => {
    const isChosen = chosen === idx;
    const isCorrect = idx === q.correctIndex;
    let cls =
      "rounded-xl border-2 px-4 py-3 text-left text-sm font-semibold transition shadow-sm";
    if (!answered) {
      cls += " border-slate-300 bg-white text-slate-900 hover:border-rose-500 hover:bg-rose-50 hover:text-rose-900 cursor-pointer";
    } else if (isCorrect) {
      cls += " border-emerald-600 bg-emerald-500 text-white";
    } else if (isChosen && !isCorrect) {
      cls += " border-rose-600 bg-rose-500 text-white";
    } else {
      cls += " border-slate-200 bg-slate-50 text-slate-400";
    }
    return (
      <button
        key={`${q.vocabId}-${idx}`}
        onClick={() => handleChoose(idx)}
        disabled={answered}
        className={cls}
      >
        <span
          className={
            answered && isCorrect
              ? "mr-2 inline-block w-6 text-white/80"
              : answered && isChosen && !isCorrect
                ? "mr-2 inline-block w-6 text-white/80"
                : "mr-2 inline-block w-6 text-slate-400"
          }
        >
          {String.fromCharCode(65 + idx)}.
        </span>
        {c}
      </button>
    );
  })}
</div>
```

## Companion feedback block (the box that appears BELOW the choices after answer)

```tsx
{answered ? (
  <div className="mt-6">
    <div
      className={`rounded-lg p-3 text-sm ${
        chosen === q.correctIndex
          ? "bg-emerald-50 text-emerald-900"
          : "bg-rose-50 text-rose-900"
      }`}
    >
      {chosen === q.correctIndex ? (
        <span>✅ Benar! 「{q.prompt}」 = {q.choices[q.correctIndex]}</span>
      ) : (
        <span>
          ❌ Kurang tepat. Jawaban yang benar:{" "}
          <strong>{q.choices[q.correctIndex]}</strong> ({q.kana})
        </span>
      )}
    </div>
    <button
      onClick={handleNext}
      className="mt-3 w-full rounded-xl bg-zinc-900 px-4 py-3 text-sm font-semibold text-white hover:bg-zinc-800"
    >
      {current + 1 >= total ? "Lihat Hasil →" : "Soal Berikutnya →"}
    </button>
  </div>
) : null}
```

Note: feedback box itself uses pastel (emerald-50 / rose-50) because it's SUPPORTING info next to the bold buttons — buttons are the primary signal, box is the explanation. Don't make everything solid.

## Why this design works

1. **Idle**: white + slate-900 = max contrast, readable in any light
2. **Hover**: rose-50 = subtle hint that the button is interactive, NOT signaling wrong answer
3. **Correct**: solid emerald + white = unambiguous "this is the right answer"
4. **Wrong**: solid rose + white = unambiguous "this is what you picked and it's wrong"
5. **Other options after answer**: slate-50 + slate-400 = present but clearly de-emphasized, still readable
