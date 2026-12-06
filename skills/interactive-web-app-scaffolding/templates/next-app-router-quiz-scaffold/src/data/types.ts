// Shared types — single source of truth.

export type Vocab = {
  id: string;
  jp: string;
  kana: string;
  romaji?: string;
  id_meaning: string;
  tags?: string[];
};

export type Chapter = {
  slug: string;
  title: string;
  jp_title?: string;
  description?: string;
  vocab: Vocab[];
};

export type Question = {
  vocabId: string;
  prompt: string;
  kana: string;
  romaji?: string;
  choices: string[];
  correctIndex: number;
};

export type AnswerRecord = {
  vocabId: string;
  prompt: string;
  kana: string;
  choices: string[];
  correctIndex: number;
  chosenIndex: number;
  correct: boolean;
};
