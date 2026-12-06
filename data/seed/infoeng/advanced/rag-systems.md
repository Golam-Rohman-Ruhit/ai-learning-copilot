# Retrieval-Augmented Generation (RAG)

## The Motivation

Large language models know what they were trained on, not your documents. They hallucinate when asked about specific, private, or recent information. Retrieval-augmented generation (RAG) grounds answers in a document collection: retrieve relevant passages, then let the model generate from them.

## The Pipeline

1. Indexing: documents are parsed, chunked into passages, embedded into vectors, and stored in a vector database.
2. Retrieval: the question is embedded with the same model; the most similar chunks are returned (vector similarity search).
3. Generation: retrieved chunks plus the question are put into a prompt; the model answers and cites which chunks it used.

## Embeddings and Vector Stores

An embedding model maps text to a fixed-length vector such that semantically similar texts are close. Multilingual embedding models (e.g. BGE-M3) let an English question match Chinese documents. Vector databases (Chroma, FAISS, Milvus) provide fast approximate nearest-neighbour search with metadata filtering.

## Chunking Matters

Chunk size trades context richness against retrieval precision: large chunks contain full explanations but dilute relevance scores; small chunks match precisely but may lack context. Overlapping chunks preserve continuity across boundaries. Metadata (source, page, section, tags) must travel with each chunk for citation and filtering.

## Improving Retrieval

Metadata filtering restricts candidates by discipline, level, or knowledge point before or during ranking. Hybrid retrieval combines vector similarity with keyword matching (BM25), which is better for rare technical terms. Reranking applies a stronger model to the top candidates to refine order. Query rewriting expands or clarifies the question.

## Citations and Abstention

Citations let users verify answers against sources. A minimum evidence threshold supports abstention: when the best chunks are too dissimilar, the system says it cannot reliably answer rather than guessing.

## Evaluation

Evaluate retrieval (recall@k, how often the gold chunk is retrieved) and generation (answer correctness, citation accuracy, latency) separately. Compare against direct LLM answering and unfiltered RAG to show the added value of each component.

## Review Questions

- Why does RAG reduce hallucination?
- Name two retrieval improvements beyond plain vector search.
