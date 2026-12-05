import json
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi
from chunking import CHUNKS_STRUCTURAL, CHUNKS_FIXED

ENCODER_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

FAISS_STRUCTURAL = "indexes/faiss_structural.index"
FAISS_FIXED = "indexes/faiss_fixed.index"
BM25_CORPUS = "indexes/bm25_corpus.json"

def build_faiss(chunks_path, out_index):
    with open(chunks_path, "r", encoding="utf-8") as f:
        chunks = json.load(f)
    model = SentenceTransformer(ENCODER_NAME)
    vectors = model.encode([c["text"] for c in chunks], normalize_embeddings=True, show_progress_bar=True)
    vectors = np.asarray(vectors, dtype=np.float32)
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    faiss.write_index(index, out_index)
    print("faiss:", out_index, "size:", len(chunks))

def build_bm25():
    with open(CHUNKS_STRUCTURAL, "r", encoding="utf-8") as f:
        chunks = json.load(f)
    tokenized = [c["text"].lower().split() for c in chunks]
    payload = {"chunks": chunks, "tokenized": tokenized}
    with open(BM25_CORPUS, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    print("bm25 corpus:", BM25_CORPUS, "size:", len(chunks))