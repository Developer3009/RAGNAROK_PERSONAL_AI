# Rag Module (65)

> 32 nodes · cohesion 0.10

## Key Concepts

- **DocumentRAGStore** (15 connections) — `ragnarok/memory/rag.py`
- **.ingest_file()** (11 connections) — `ragnarok/memory/rag.py`
- **._store_chunks()** (7 connections) — `ragnarok/memory/rag.py`
- **.ingest_directory()** (6 connections) — `ragnarok/memory/rag.py`
- **.search()** (6 connections) — `ragnarok/memory/rag.py`
- **Path** (6 connections)
- **_chunk_plain_text()** (5 connections) — `ragnarok/memory/rag.py`
- **.ingest_text()** (5 connections) — `ragnarok/memory/rag.py`
- **_extract_docx_text()** (5 connections) — `ragnarok/memory/rag.py`
- **_extract_pdf_pages()** (5 connections) — `ragnarok/memory/rag.py`
- **Any** (5 connections)
- **_try_embed()** (4 connections) — `ragnarok/memory/rag.py`
- **.test_rag_ingest_code_csv_docx_and_search()** (4 connections) — `tests/test_major_upgrades.py`
- **_chunk_code_lines()** (3 connections) — `ragnarok/memory/rag.py`
- **_decode_vec()** (3 connections) — `ragnarok/memory/rag.py`
- **_extract_csv_chunks()** (3 connections) — `ragnarok/memory/rag.py`
- **RAGHit** (3 connections) — `ragnarok/memory/rag.py`
- **.delete_document()** (2 connections) — `ragnarok/memory/rag.py`
- **.__init__()** (2 connections) — `ragnarok/memory/rag.py`
- **.list_documents()** (2 connections) — `ragnarok/memory/rag.py`
- **_encode_vec()** (2 connections) — `ragnarok/memory/rag.py`
- **.close()** (1 connections) — `ragnarok/memory/rag.py`
- **ndarray** (1 connections)
- **.citation()** (1 connections) — `ragnarok/memory/rag.py`
- **Extract paragraphs from a .docx archive using stdlib zipfile + ElementTree.** (1 connections) — `ragnarok/memory/rag.py`
- *... and 7 more nodes in this community*

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (11 shared connections)
- [Memory Consolidation & SQLite DB](Memory_Consolidation_&_SQLite_DB.md) (2 shared connections)
- [Hybrid RAG & Path Sandbox](Hybrid_RAG_&_Path_Sandbox.md) (1 shared connections)
- [Multi-Provider LLM & Embeddings](Multi-Provider_LLM_&_Embeddings.md) (1 shared connections)

## Source Files

- `ragnarok/memory/rag.py`
- `tests/test_major_upgrades.py`

## Audit Trail

- EXTRACTED: 62 (95%)
- INFERRED: 3 (5%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*