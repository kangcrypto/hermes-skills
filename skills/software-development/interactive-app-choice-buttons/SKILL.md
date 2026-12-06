---
name: interactive-app-choice-buttons
description: For interactive quiz/choice-based UIs — style the answer choice buttons so idle (un-answered) state has HIGH contrast text on white background, and answered-correct/answered-wrong states use SOLID background + WHITE text. Boss has flagged "samar" (faint) idle choices as a usability bug at least once; default to solid backgrounds not pastel tints for state communication.
---

# Interactive app: choice button styling

## Why this exists
Boss gave direct feedback on a quiz app: idle answer choices were too faint/pale to read. The fix isn't subtle — it's a complete contrast inversion. When you build multi-choice pickers (quiz, multiple-choice forms, answer pickers), bake the styling rules in from the start.

## The four states (every choice button needs these)

| State | Background | Text | Border | Weight |
|---|---|---|---|---|
| **Idle** (not yet answered) | `bg-white` | `text-slate-900` | `border-slate-300` | `font-semibold` |
| **Hover** (idle only) | `bg-rose-50` + `text-rose-900` | | `border-rose-500` | |
| **Correct answer** (after answer) | `bg-emerald-500` (solid green) | `text-white` | `border-emerald-600` | `font-semibold` |
| **Wrong answer user picked** | `bg-rose-500` (solid red) | `text-white` | `border-rose-600` | `font-semibold` |
| **Other options after answer** | `bg-slate-50` | `text-slate-400` | `border-slate-200` | (dimmed) |

**Tailwind v4 / Next.js 16+ friendly** — works with `@tailwindcss/postcss` or v4 inline config.

## Why NOT pastel tints (in IDLE state)

Pastel backgrounds (e.g. `bg-emerald-50 text-emerald-900`) for **idle state** are Tailwind's default idiom for "soft state" but they're TOO LOW CONTRAST on real displays, especially on dark mode browsers or in bright sunlight (Boss uses VPS, likely phone access). Idle state must be high-contrast.

## BUT — pastel tinted idle IS acceptable when paired with emoji icons + strong color contrast

Updated signal (2026-06-27 jp-vocab-quiz redesign): Boss is fine with pastel **idle** state IF each button has:
1. A distinct **emoji icon** (🍎 🌊 🌟 🌱 etc.) for visual differentiation beyond color
2. **Strong color-text contrast** even in pastel — use `text-{color}-700` or `text-{color}-800` (dark shade of same hue), NOT `text-{color}-500` or lighter
3. A **clear letter prefix** (A. B. C. D.) for screen reader + accessibility

So the rule is: **idle can be pastel as long as the text is `*-700` or `*-800`, not `*-500` or lighter**. Boss explicitly enjoyed the redesigned jp-vocab-quiz with 4 pastel themes (pink/sky/amber/emerald) + emoji icons + `text-{color}-800` for idle.

## Why SOLID backgrounds in ANSWERED state

Once answered, ambiguity is unacceptable. Solid colored backgrounds with white text are unambiguous even at a glance. This rule does NOT loosen for the answered state.

## Reference snippet — high-contrast (white idle)

```tsx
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
```

## Reference snippet — pastel idle with emoji icons (modern playful)

Use this when Boss wants a playful/kekinian aesthetic. **Pastel idle IS fine if** each button has emoji icon + dark text shade (text-{color}-700/800).

```tsx
// Define 4 themes indexed by choice position
const CHOICE_THEMES = [
  { ring: "ring-pink-300",    bg: "bg-pink-50",    hover: "hover:bg-pink-100",    text: "text-pink-800",   emoji: "🍎" },
  { ring: "ring-sky-300",     bg: "bg-sky-50",     hover: "hover:bg-sky-100",     text: "text-sky-800",    emoji: "🌊" },
  { ring: "ring-amber-300",   bg: "bg-amber-50",   hover: "hover:bg-amber-100",   text: "text-amber-800",  emoji: "🌟" },
  { ring: "ring-emerald-300", bg: "bg-emerald-50", hover: "hover:bg-emerald-100", text: "text-emerald-800",emoji: "🌱" },
] as const;

// In JSX:
{q.choices.map((c, idx) => {
  const isChosen = chosen === idx;
  const isCorrect = idx === q.correctIndex;
  const theme = CHOICE_THEMES[idx % CHOICE_THEMES.length];

  let cls =
    "group relative flex items-center gap-3 rounded-2xl border-2 px-4 py-4 text-left text-base font-semibold shadow-sm transition-all duration-200";

  if (!answered) {
    cls += ` ${theme.ring} ${theme.bg} ${theme.hover} ${theme.text} hover:-translate-y-0.5 hover:shadow-md active:scale-[0.98] cursor-pointer border-transparent`;
  } else if (isCorrect) {
    cls += " border-emerald-500 bg-emerald-500 text-white shadow-lg shadow-emerald-300/50 animate-bounce-in";
  } else if (isChosen && !isCorrect) {
    cls += " border-rose-500 bg-rose-500 text-white shadow-lg shadow-rose-300/50 animate-wiggle";
  } else {
    cls += " border-slate-100 bg-slate-50 text-slate-400 opacity-60";
  }

  return (
    <button
      key={`${q.vocabId}-${idx}`}
      onClick={() => handleChoose(idx)}
      disabled={answered}
      className={cls}
    >
      {/* Emoji or letter prefix */}
      <span
        className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl text-lg ${
          !answered
            ? `${theme.bg} ${theme.text}`      // idle: pastel square w/ dark text
            : isCorrect || (isChosen && !isCorrect)
              ? "bg-white/20 text-white"        // answered: white overlay w/ white text
              : "bg-slate-200/50 text-slate-400"
        }`}
      >
        {!answered ? theme.emoji : isCorrect ? "✓" : isChosen ? "✗" : String.fromCharCode(65 + idx)}
      </span>
      <span className="flex-1">{c}</span>
      {!answered && (
        <span className="text-xs font-bold uppercase opacity-50">
          {String.fromCharCode(65 + idx)}
        </span>
      )}
    </button>
  );
})}
```

Key contrast rules:
- Idle text must be `text-{color}-700` or `text-{color}-800` (NOT 500/600)
- Idle emoji sits in a same-color square (e.g. `bg-pink-50 text-pink-800`) for visual weight
- Answered states flip to SOLID background + WHITE text (same rule as high-contrast snippet)
- `animate-bounce-in` (correct) / `animate-wiggle` (wrong) gives tactile feedback without changing color

## Letter prefix (A. B. C. D.) — adjust per state

The A/B/C/D label span should also shift color with the button:

```tsx
<span
  className={
    answered && isCorrect ? "mr-2 text-white/80"
    : answered && isChosen && !isCorrect ? "mr-2 text-white/80"
    : "mr-2 text-slate-400"
  }
>
  {String.fromCharCode(65 + idx)}.
</span>
```

## Gotchas
- Tailwind v4 may need `font-semibold` explicit — v3 defaults differ
- Hover state must NOT change when `answered === true` (only on idle)
- `disabled={answered}` on the button prevents re-click but the visual state still needs the answered styling
- Add `shadow-sm` so buttons "lift" off the page even on white background

## When to use this skill
- Building any multi-choice picker: quiz answers, survey questions, single-select forms, voting buttons, language flashcard apps, A/B test admin UIs.
- NOT for: dropdowns (use native `<select>`), multi-select (checkboxes), text inputs.

## Reference
See `references/example-component.md` for the full QuizPlayer button block in context.
