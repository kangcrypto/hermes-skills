#!/usr/bin/env python3.12
"""
Zvec Demo — In-process vector database by Alibaba (Apache 2.0).
==============================================================
Equivalent of a Chroma demo but using zvec. Useful when:
- You want zero external service (no Chroma server)
- You want millisecond search on millions of vectors
- You want to test an alternative before committing to Chroma/Pinecone

Run on Boss VPS with: python3.12 zvec_demo.py
(Use python3.12, NOT python3 — see pitfalls section in SKILL.md)

Expected output: 2 search queries with top-3 results each, plus
on-disk file listing of the zvec data directory.
"""

import zvec
import numpy as np
import os
import shutil

# Clean up old data
DATA_DIR = "/tmp/zvec_demo_data"
if os.path.exists(DATA_DIR):
    shutil.rmtree(DATA_DIR)

# Schema: 1 vector field "emb" with 8 dimensions
schema = zvec.CollectionSchema(
    name="chat_history",
    vectors=zvec.VectorSchema("emb", zvec.DataType.VECTOR_FP32, 8),
)
collection = zvec.create_and_open(path=DATA_DIR, schema=schema)

# Dummy embedding: each topic keyword owns one dimension
# In production, use sentence-transformers or OpenAI embeddings
def make_vector(topic_keywords: str):
    topics = {
        "shizuku": 0, "termux": 1, "debian": 2, "database": 3,
        "vector": 4, "alibaba": 5, "openrouter": 6, "9router": 7,
    }
    vec = [0.0] * 8
    for kw, dim in topics.items():
        if kw in topic_keywords.lower():
            vec[dim] = 1.0
    vec = np.array(vec) + np.random.uniform(-0.1, 0.1, 8)
    return vec.tolist()

# Index 10 dummy conversations
conversations = [
    ("chat_001", "Cara install Shizuku di HP Xiaomi"),
    ("chat_002", "Termux tidak bisa connect setelah reboot"),
    ("chat_003", "Setup 9Router dengan OpenRouter API"),
    ("chat_004", "Debloat Redmi pakai MiDebloat script"),
    ("chat_005", "Pinecone vs Chroma vs Weaviate comparison"),
    ("chat_006", "Alibaba open source vector database"),
    ("chat_007", "Solusi error rish command not found"),
    ("chat_008", "Backup VPS Debian ke cloud storage"),
    ("chat_009", "Query Postgres pakai LIKE lambat banget"),
    ("chat_010", "Embedding text pakai OpenAI API"),
]

for cid, text in conversations:
    doc = zvec.Doc(id=cid, vectors={"emb": make_vector(text)})
    collection.insert([doc])

print(f"Indexed {len(conversations)} conversations\n")

def search_and_print(query, label):
    print("=" * 60)
    print(f"SEARCH: {label}")
    print("=" * 60)
    results = collection.query(
        zvec.VectorQuery("emb", vector=make_vector(query)),
        topk=3,
    )
    for i, r in enumerate(results, 1):
        doc_id = r.id if hasattr(r, 'id') else r.get('id', '?')
        score = r.score if hasattr(r, 'score') else r.get('score', 0)
        text = next(t for c, t in conversations if c == doc_id)
        print(f"  {i}. [{doc_id}] score={score:.4f}")
        print(f"     \"{text}\"")
    print()

search_and_print("shizuku error", "Topik: shizuku error")
search_and_print("vector database", "Topik: vector database")

# Show on-disk layout
print("=" * 60)
print("On-disk layout (data persisted to filesystem):")
print("=" * 60)
for root, _, files in os.walk(DATA_DIR):
    for f in files:
        path = os.path.join(root, f)
        size = os.path.getsize(path)
        print(f"  {path:50s} {size/1024:>8.1f} KB")

print("\nDone. Zvec = pure local, no API, no server, no internet.")
