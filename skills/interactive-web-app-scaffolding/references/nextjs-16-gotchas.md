# Next.js 15/16 Concrete Gotchas

These bite when you write Next.js code from training-data memory (Next 13/14 conventions). Each item has: the symptom, the cause, the fix.

## 1. `params` is now `Promise<{ ... }>`

**Symptom:** TypeScript error `Type 'Promise<...>' is not assignable to type '...'`, or runtime error reading `params.slug` and getting `undefined`.

**Cause:** In Next 15+, dynamic route params are async to support streaming + partial prerendering.

**Fix:**
```tsx
// ❌ Next 13/14 way
export default function Page({ params }: { params: { slug: string } }) {
  return <div>{params.slug}</div>;
}

// ✅ Next 15/16 way
export default async function Page({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  return <div>{slug}</div>;
}
```

Same applies to `searchParams` — also a `Promise` now.

## 2. `cookies()`, `headers()`, `draftMode()` are async

```tsx
// ❌ old
const cookieStore = cookies();
const token = cookieStore.get('session');

// ✅ new
const cookieStore = await cookies();
const token = cookieStore.get('session');
```

If you call them in a Server Component, you must `await`. If you call them in a route handler or middleware, also `await`.

## 3. `fetch()` is no longer cached by default

In Next 15+, `fetch()` in Server Components is **not** cached by default. To get the old behavior:

```tsx
// explicit cache opt-in
const res = await fetch('https://api.example.com/data', { cache: 'force-cache' });
```

Or use the per-request `cache: 'no-store'` / `next: { revalidate: 3600 }` patterns explicitly. No more implicit forever-cache.

## 4. `'use client'` doesn't make everything client-only by default

If you `'use client'` a component that imports a Server Component, **it doesn't work** — Server Components can't be imported into Client Components. You must pass them as `children` props from a Server Component parent.

```tsx
// Server Component (page.tsx)
import ClientForm from './ClientForm';
import ServerPanel from './ServerPanel'; // RSC

export default function Page() {
  return (
    <ClientForm>
      <ServerPanel /> {/* passed as children, still rendered on server */}
    </ClientForm>
  );
}

// Client Component
'use client';
export default function ClientForm({ children }) {
  // children is the pre-rendered Server Component
  return <form>{children}<input /></form>;
}
```

## 5. `next start` requires a fresh `next build`

If you `rm -rf .next` and forget to rebuild, `next start` errors with:

```
Error: Could not find a production build in the '.next' directory.
Try building your app with 'next build' before starting the production server.
```

Workflow:
```bash
npx next build    # produces .next/
npx next start    # reads .next/
```

## 6. The bundled `AGENTS.md` warning is REAL

After `create-next-app`, the project root contains:

```
<!-- BEGIN:nextjs-agent-rules -->
# This is NOT the Next.js you know
This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` before writing any code. Heed deprecation notices.
<!-- END:nextjs-agent-rules -->
```

Don't ignore it. The docs are at:
```
node_modules/next/dist/docs/01-app/01-getting-started/
node_modules/next/dist/docs/01-app/02-guides/
node_modules/next/dist/docs/01-app/03-api-reference/
```

At minimum read:
- `01-getting-started/03-layouts-and-pages.md`
- `01-getting-started/05-server-and-client-components.md`
- `01-getting-started/15-route-handlers.md` (if you have API routes)

## 7. Turbopack may break some imports

`create-next-app` in 2025+ may default to Turbopack. For projects with non-trivial CSS / font / image imports, start with **webpack** (`--no-turbopack`) and opt into Turbopack later if you need the build speed.

```bash
npx --yes create-next-app@latest myapp --no-turbopack --yes
```

## 8. Version pinning

Next.js 16.2.9 was current as of June 2026. When you scaffold a new project, `create-next-app@latest` gives you the bleeding edge. If you need stability for a longer-running project, pin:

```bash
npx --yes create-next-app@15 myapp  # last 15.x major
```

## 9. Multiple lockfiles warning

If your parent dir has a `package-lock.json` AND the new project has one, Next warns:

```
⚠ Warning: Next.js inferred your workspace root, but it may not be correct.
We detected multiple lockfiles and selected the directory of /root/package-lock.json
as the root directory.
```

Not fatal, but noisy. Either set `turbopack.root` / `outputFileTracingRoot` in `next.config.js`, or scaffold in a fresh directory without an outer `package.json`.

## 10. Tailwind v4 + Next 16 works out of the box, but

If you hand-write CSS, Next 16 ships with **PostCSS-based Tailwind v4** by default — different config syntax from Tailwind v3. The `@tailwind base; @tailwind components; @tailwind utilities;` directives in `globals.css` are v3. In v4 you write:

```css
@import "tailwindcss";
```

Single line. If you copy a v3 tutorial's `globals.css`, things break silently. Check `package.json` → `tailwindcss` version.
