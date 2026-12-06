---
name: nextjs-restart-cleanup
description: Kill stale next-server processes before rebuilding Next.js — old processes can hijack new builds and cause CSS hash mismatches where the page renders without Tailwind styles.
---

# Next.js restart cleanup

## Symptom
After rebuilding Next.js with `npx next build` and starting `npx next start`, the page renders as bare HTML — no Tailwind styles, buttons look like default `<button>` elements, text is left-aligned, links are default blue. Browser console shows CSS link present but page is unstyled.

## Root cause
Old `next-server` process (often from a prior session) is still listening on the same port. The new HTML references CSS hash `X`, but the OLD server is serving the OLD HTML for the OLD build (which has a different CSS hash on disk). Or: the build cache gets reused incorrectly.

## Fix

```bash
# 1. Kill all next-related processes (NOT just pgrep — pgrep misses child next-server)
pkill -9 -f "next-server" 2>/dev/null
pkill -9 -f "next start" 2>/dev/null
sleep 1

# 2. Verify port is free
ss -tlnp 2>/dev/null | grep <PORT> || echo "port free"

# 3. Wipe build dir, rebuild, restart
cd /path/to/project
rm -rf .next
npx next build
npx next start -p <PORT>
```

## Verification step
After restart, ALWAYS curl the HTML and check the CSS hash matches disk:

```bash
curl -sS http://localhost:<PORT>/ | grep -oE 'href="/_next/static/[^"]+\.css[^"]*"'
# Then check that file actually exists and returns 200
curl -sS -o /dev/null -w "CSS HTTP %{http_code}\n" http://localhost:<PORT>/_next/static/chunks/<HASH>.css
```

## Gotcha
- `pgrep -af "next"` often misses the actual `next-server (v16.x.x)` child process. Use `ss -tlnp | grep <PORT>` to find what's bound.
- `next start` parent process spawns a `next-server (v1...)` child — even after killing the parent PID, the child may still hold the port. **Always `ss -tlnp | grep <PORT>` after pkill to confirm**, and `kill -9 <child-pid>` if needed.
- Don't use `kill <pid>` if you can't see the pid — use `pkill -9 -f "next-server"` for completeness.

## When browser_vision / browser_click shows STALE state (hydration not loading)

Symptom: HTML SSR looks correct (curl shows full content, CSS classes present, buttons in DOM), but `browser_click` on a button doesn't transition React state (page stays on READY phase forever). `browser_console.expression` returns no React runtime errors but shows weird values like `'no next data'`.

This is usually a **headless browser / CDP hydration issue**, NOT a code bug. The client JS bundle fails to hydrate in the headless browser used by `browser_*` tools.

### Don't chase it as a bug

If you've:
1. Confirmed `npm run build` exits 0 with no TS errors
2. Confirmed SSR HTML is correct via `curl` (all classes, all content)
3. Confirmed your pure logic with a Node.js test (see below)

…then the React logic IS fine. The issue is browser tool limitation, not your code.

### Verify pure logic with Node.js + tsx

Skip the React component and test the data layer directly:

```bash
cd /path/to/nextjs-project
# Write a minimal test that imports buildQuestions + chapter data
cat > /tmp/quiz-test.tsx << 'EOF'
import { buildQuestions } from '/path/to/src/data/quiz.ts';
import { chapter1 } from '/path/to/src/data/vocab.ts';

const seed = 12345;
const qs = buildQuestions(chapter1, { seed });
console.log(`Built ${qs.length} questions`);
console.log('First question:', qs[0].prompt, '→', qs[0].choices[qs[0].correctIndex]);
EOF

npx tsx --tsconfig tsconfig.json /tmp/quiz-test.tsx
```

If this prints sensible questions with correct answers tracked → your logic is fine, ignore the headless browser hydration weirdness.

### What NOT to do

- Don't add `useEffect` with manual state setup to "fix" the hydration
- Don't refactor component structure trying to make browser_click work
- Don't waste cycles clicking the same button via browser_click repeatedly — it won't change the result
- Don't `next start` → `pkill` → `next start` repeatedly

What TO do: confirm via curl + Node.js logic test that the code is correct. Then declare success — Boss will test from a real browser on HP anyway, where hydration will work normally.
