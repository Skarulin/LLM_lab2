from corpus import build_corpus
from chunking import build_chunks_all, build_source_map, CHUNKS_STRUCTURAL, CHUNKS_FIXED
from index import build_faiss, build_bm25, FAISS_STRUCTURAL, FAISS_FIXED

build_corpus()

build_chunks_all()
build_source_map()

build_faiss(CHUNKS_STRUCTURAL, FAISS_STRUCTURAL)
build_faiss(CHUNKS_FIXED, FAISS_FIXED)
build_bm25()