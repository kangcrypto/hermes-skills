// Quiz engine: seedable shuffle + question generation. Pure functions, no React.

import type { Chapter, Vocab, Question } from "./types";

// Mulberry32 PRNG — small, fast, deterministic. Lets us reproduce a quiz from a seed.
export function createRng(seed: number): () => number {
  let a = seed >>> 0;
  return function () {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function shuffle<T>(arr: readonly T[], rng: () => number): T[] {
  const out = [...arr];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

export function pickN<T>(arr: readonly T[], n: number, rng: () => number): T[] {
  return shuffle(arr, rng).slice(0, n);
}

function buildQuestionFor(
  target: Vocab,
  pool: readonly Vocab[],
  rng: () => number
): Question {
  const distractors = pool
    .filter((v) => v.id !== target.id)
    .map((v) => v.id_meaning);
  const choices = shuffle(
    [target.id_meaning, ...pickN(distractors, 3, rng)],
    rng
  );
  return {
    vocabId: target.id,
    prompt: target.jp,
    kana: target.kana,
    romaji: target.romaji,
    choices,
    correctIndex: choices.indexOf(target.id_meaning),
  };
}

export type BuildOptions = {
  count?: number;
  seed?: number;
};

export function buildQuestions(
  chapter: Chapter,
  options: BuildOptions = {}
): Question[] {
  const { count, seed = Date.now() } = options;
  if (chapter.vocab.length === 0) return [];

  const rng = createRng(seed);
  const targets = shuffle(chapter.vocab, rng);
  const limited = typeof count === "number" ? targets.slice(0, count) : targets;

  return limited.map((v) => buildQuestionFor(v, chapter.vocab, rng));
}
