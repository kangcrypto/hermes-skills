import type { Chapter, Vocab } from "./types";
export type { Chapter, Vocab };

// ========================================================
// REPLACE THIS WITH YOUR REAL VOCAB DATA
// Each chapter = array of Vocab objects.
// ========================================================
export const chapter1: Chapter = {
  slug: "bab-1",
  title: "Bab 1 — Starter",
  description: "Ganti dengan vocab asli dari buku/lembaran Anda",
  vocab: [
    { id: "1-01", jp: "私", kana: "わたし", romaji: "watashi", id_meaning: "saya" },
    { id: "1-02", jp: "あなた", kana: "あなた", romaji: "anata", id_meaning: "kamu" },
    { id: "1-03", jp: "人", kana: "ひと", romaji: "hito", id_meaning: "orang" },
    // Tambah vocab di sini...
  ],
};

export const allChapters: Chapter[] = [chapter1];

export const totalVocabCount = allChapters.reduce(
  (sum, c) => sum + c.vocab.length,
  0
);
