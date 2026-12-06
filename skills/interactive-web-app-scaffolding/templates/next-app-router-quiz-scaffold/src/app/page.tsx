import { allChapters, totalVocabCount } from "@/data/vocab";
import QuizPlayer from "@/components/QuizPlayer";

type Props = {
  searchParams: Promise<{ bab?: string }>;
};

export default async function Home({ searchParams }: Props) {
  const params = await searchParams;
  const selectedSlug = params.bab ?? allChapters[0]?.slug;
  const selected =
    allChapters.find((c) => c.slug === selectedSlug) ?? allChapters[0];

  return (
    <main className="mx-auto w-full max-w-2xl px-4 py-8 sm:py-12">
      <header className="mb-8 text-center">
        <p className="text-xs uppercase tracking-[0.3em] text-rose-600">
          Your subtitle
        </p>
        <h1 className="mt-2 text-3xl font-bold text-zinc-900 sm:text-4xl">
          🇯🇵 Your App Name
        </h1>
        <p className="mt-2 text-sm text-zinc-500">
          Total {totalVocabCount} kata dari{" "}
          {allChapters.filter((c) => c.vocab.length > 0).length} bab.
        </p>
      </header>

      <nav className="mb-6 flex flex-wrap justify-center gap-2">
        {allChapters.map((c) => {
          const active = c.slug === selected?.slug;
          const empty = c.vocab.length === 0;
          return (
            <a
              key={c.slug}
              href={`/?bab=${c.slug}`}
              className={`rounded-full px-4 py-1.5 text-sm ring-1 transition ${
                active
                  ? "bg-zinc-900 text-white ring-zinc-900"
                  : empty
                    ? "bg-zinc-50 text-zinc-400 ring-zinc-200"
                    : "bg-white text-zinc-700 ring-zinc-300 hover:bg-zinc-50"
              }`}
            >
              {c.title}
              <span className="ml-1.5 text-xs opacity-70">({c.vocab.length})</span>
            </a>
          );
        })}
      </nav>

      {selected ? <QuizPlayer chapter={selected} /> : null}
    </main>
  );
}
