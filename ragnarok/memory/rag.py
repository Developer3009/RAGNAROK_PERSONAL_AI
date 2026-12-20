"""
ragnarok/memory/rag.py
──────────────────────
Hybrid Document & Codebase RAG Engine for Ragnarok.

Supports:
  - PDF (.pdf via pypdf)
  - Word documents (.docx via stdlib zipfile + XML parser)
  - Spreadsheets (.csv, .tsv)
  - Markdown, text, JSON, YAML, TOML, HTML (.md, .txt, .json, .yaml, .yml, .toml, .html)
  - Source code (.py, .js, .ts, .tsx, .jsx, .go, .rs, .java, .c, .cpp, .h) with line-aware chunking

Retrieval:
  - Hybrid scoring: alpha * cosine_similarity + (1 - alpha) * normalized_fts5_bm25
  - Works completely offline even when embeddings are unavailable (BM25 + token overlap fallback)
  - Returns exact file/page/line citations for every chunk
"""

from __future__ import annotations

import csv
import hashlib
import io
import logging
import re
import sqlite3
import struct
import time
import uuid
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from ragnarok import llm
from ragnarok.config import settings

logger = logging.getLogger(__name__)

_RAG_DB_NAME = "ragnarok_rag.db"

_CODE_EXTENSIONS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".c", ".cpp", ".h", ".hpp",
}
_TEXT_EXTENSIONS = {
    ".txt", ".md", ".markdown", ".json", ".yaml", ".yml", ".toml", ".html", ".htm", ".log",
}
_SUPPORTED_EXTENSIONS = _CODE_EXTENSIONS | _TEXT_EXTENSIONS | {".pdf", ".docx", ".csv", ".tsv"}

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS rag_documents (
    id          TEXT PRIMARY KEY,
    path        TEXT NOT NULL UNIQUE,
    file_name   TEXT NOT NULL,
    file_type   TEXT NOT NULL,
    sha256      TEXT NOT NULL,
    chunk_count INTEGER NOT NULL DEFAULT 0,
    indexed_at  REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS rag_chunks (
    id          TEXT PRIMARY KEY,
    doc_id      TEXT NOT NULL REFERENCES rag_documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    locator     TEXT NOT NULL DEFAULT '',
    text        TEXT NOT NULL,
    embedding   BLOB,
    created_at  REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_rag_chunks_doc ON rag_chunks(doc_id);
"""

_FTS_SQL = """
CREATE VIRTUAL TABLE IF NOT EXISTS rag_chunks_fts USING fts5(
    chunk_id UNINDEXED,
    doc_id UNINDEXED,
    text,
    tokenize='porter unicode61'
);
"""


@dataclass
class RAGHit:
    chunk_id: str
    doc_id: str
    file_name: str
    path: str
    locator: str
    text: str
    score: float
    vector_score: float = 0.0
    keyword_score: float = 0.0

    @property
    def citation(self) -> str:
        loc = f":{self.locator}" if self.locator else ""
        return f"[{self.file_name}{loc}]"


def _encode_vec(vec: list[float] | None) -> bytes | None:
    if not vec:
        return None
    return struct.pack(f"<{len(vec)}f", *vec)


def _decode_vec(blob: bytes | None) -> np.ndarray | None:
    if not blob:
        return None
    n = len(blob) // 4
    if n == 0:
        return None
    return np.array(struct.unpack(f"<{n}f", blob), dtype=np.float32)


def _try_embed(text: str) -> list[float] | None:
    try:
        return llm.embed(text)
    except Exception as exc:
        logger.debug("RAG embedding skipped (fallback to BM25): %s", exc)
        return None


def _extract_docx_text(path: Path) -> list[tuple[str, str]]:
    """Extract paragraphs from a .docx archive using stdlib zipfile + ElementTree."""
    paragraphs: list[str] = []
    with zipfile.ZipFile(path, "r") as zf:
        if "word/document.xml" not in zf.namelist():
            return []
        xml_bytes = zf.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    for p in root.findall(".//w:p", ns):
        texts = [t.text for t in p.findall(".//w:t", ns) if t.text]
        if texts:
            paragraphs.append("".join(texts))
    joined = "\n".join(paragraphs)
    return _chunk_plain_text(joined)


def _extract_pdf_pages(path: Path) -> list[tuple[str, str]]:
    """Extract text page-by-page from a PDF file."""
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("pypdf is required to index PDF files") from exc

    reader = PdfReader(str(path))
    chunks: list[tuple[str, str]] = []
    for idx, page in enumerate(reader.pages, start=1):
        txt = (page.extract_text() or "").strip()
        if not txt:
            continue
        for sub_idx, (loc_sub, body) in enumerate(_chunk_plain_text(txt)):
            locator = f"p.{idx}" if sub_idx == 0 else f"p.{idx}.{sub_idx + 1}"
            chunks.append((locator, body))
    return chunks


def _extract_csv_chunks(path: Path, rows_per_chunk: int = 25) -> list[tuple[str, str]]:
    raw = path.read_text(encoding="utf-8", errors="replace")
    delim = "\t" if path.suffix.lower() == ".tsv" else ","
    reader = csv.reader(io.StringIO(raw), delimiter=delim)
    rows = list(reader)
    if not rows:
        return []
    header = " | ".join(rows[0])
    chunks: list[tuple[str, str]] = []
    for start in range(1, len(rows), rows_per_chunk):
        batch = rows[start:start + rows_per_chunk]
        lines = [f"Columns: {header}"]
        for r in batch:
            lines.append(" | ".join(r))
        end_row = start + len(batch)
        chunks.append((f"rows {start + 1}-{end_row}", "\n".join(lines)))
    if not chunks:
        chunks.append(("row 1", header))
    return chunks


def _chunk_code_lines(text: str, chunk_size: int = 900) -> list[tuple[str, str]]:
    """Line-and-symbol-aware chunker for source code files."""
    lines = text.splitlines()
    if not lines:
        return []

    chunks: list[tuple[str, str]] = []
    buf: list[str] = []
    buf_chars = 0
    start_line = 1

    boundary_re = re.compile(r"^\s*(def |async def |class |function |export |func |fn |pub fn )")

    for i, line in enumerate(lines, start=1):
        line_len = len(line) + 1
        is_boundary = bool(boundary_re.match(line)) and buf_chars >= chunk_size // 2
        if buf and (buf_chars + line_len > chunk_size or is_boundary):
            chunks.append((f"L{start_line}-L{i - 1}", "\n".join(buf)))
            # 3-line overlap for context continuity
            overlap = buf[-3:] if len(buf) > 3 else buf[-1:]
            buf = list(overlap)
            buf_chars = sum(len(x) + 1 for x in buf)
            start_line = max(1, i - len(overlap))
        buf.append(line)
        buf_chars += line_len

    if buf:
        chunks.append((f"L{start_line}-L{len(lines)}", "\n".join(buf)))
    return chunks


def _chunk_plain_text(
    text: str,
    chunk_size: int | None = None,
    overlap: int | None = None,
) -> list[tuple[str, str]]:
    rag_cfg = settings.rag_config
    c_size = int(chunk_size or rag_cfg.get("chunk_size", 900))
    c_over = int(overlap or rag_cfg.get("chunk_overlap", 150))
    clean = text.strip()
    if not clean:
        return []
    if len(clean) <= c_size:
        return [("sec 1", clean)]

    chunks: list[tuple[str, str]] = []
    start = 0
    idx = 1
    while start < len(clean):
        end = min(len(clean), start + c_size)
        if end < len(clean):
            nl = clean.rfind("\n", start + c_size // 2, end)
            sp = clean.rfind(" ", start + c_size // 2, end)
            cut = nl if nl > start else sp
            if cut > start:
                end = cut
        piece = clean[start:end].strip()
        if piece:
            chunks.append((f"sec {idx}", piece))
            idx += 1
        if end >= len(clean):
            break
        start = max(end - c_over, start + 1)
    return chunks


class DocumentRAGStore:
    """
    Persistent SQLite + FTS5 + Vector hybrid document and codebase retriever.
    """

    def __init__(self, db_path: Path | None = None) -> None:
        self._db_path = db_path or (settings.db_dir / _RAG_DB_NAME)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self._db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.executescript(_SCHEMA_SQL)
        self._fts_enabled = False
        try:
            self._conn.executescript(_FTS_SQL)
            self._fts_enabled = True
        except sqlite3.OperationalError:
            self._fts_enabled = False
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def ingest_file(self, file_path: Path | str, *, force: bool = False) -> dict[str, Any]:
        """Parse, chunk, index (FTS5 + optional embeddings) a file into the RAG store."""
        path = Path(file_path).resolve()
        if not path.exists() or not path.is_file():
            raise FileNotFoundError(f"File not found: {path}")

        ext = path.suffix.lower()
        if ext not in _SUPPORTED_EXTENSIONS:
            raise ValueError(f"Unsupported file extension '{ext}' for {path.name}")

        raw_bytes = path.read_bytes()
        sha256 = hashlib.sha256(raw_bytes).hexdigest()

        existing = self._conn.execute(
            "SELECT id, sha256, chunk_count FROM rag_documents WHERE path = ?",
            (str(path),),
        ).fetchone()
        if existing and existing["sha256"] == sha256 and not force:
            return {
                "status": "unchanged",
                "doc_id": existing["id"],
                "file_name": path.name,
                "chunks": existing["chunk_count"],
            }

        if ext == ".pdf":
            chunks = _extract_pdf_pages(path)
        elif ext == ".docx":
            chunks = _extract_docx_text(path)
        elif ext in (".csv", ".tsv"):
            chunks = _extract_csv_chunks(path)
        elif ext in _CODE_EXTENSIONS:
            text = raw_bytes.decode("utf-8", errors="replace")
            chunks = _chunk_code_lines(text, chunk_size=int(settings.rag_config.get("chunk_size", 900)))
        else:
            text = raw_bytes.decode("utf-8", errors="replace")
            if ext in (".html", ".htm"):
                text = re.sub(r"<[^>]+>", " ", text)
            chunks = _chunk_plain_text(text)

        return self._store_chunks(
            path_str=str(path),
            file_name=path.name,
            file_type=ext.lstrip(".") or "txt",
            sha256=sha256,
            chunks=chunks,
            existing_doc_id=existing["id"] if existing else None,
        )

    def ingest_text(self, name: str, content: str, *, file_type: str = "txt") -> dict[str, Any]:
        """Index raw text (e.g. uploaded snippet or note) under a logical document name."""
        sha256 = hashlib.sha256(content.encode("utf-8")).hexdigest()
        virtual_path = f"memory://{name}"
        existing = self._conn.execute(
            "SELECT id, sha256, chunk_count FROM rag_documents WHERE path = ?",
            (virtual_path,),
        ).fetchone()
        if existing and existing["sha256"] == sha256:
            return {
                "status": "unchanged",
                "doc_id": existing["id"],
                "file_name": name,
                "chunks": existing["chunk_count"],
            }
        chunks = _chunk_plain_text(content)
        return self._store_chunks(
            path_str=virtual_path,
            file_name=name,
            file_type=file_type,
            sha256=sha256,
            chunks=chunks,
            existing_doc_id=existing["id"] if existing else None,
        )

    def ingest_directory(self, directory: Path | str, *, recursive: bool = True) -> dict[str, Any]:
        """Index all supported files in a directory."""
        root = Path(directory).resolve()
        if not root.exists() or not root.is_dir():
            raise FileNotFoundError(f"Directory not found: {root}")
        iterator = root.rglob("*") if recursive else root.glob("*")
        indexed = 0
        unchanged = 0
        errors: list[str] = []
        for p in iterator:
            if not p.is_file() or p.suffix.lower() not in _SUPPORTED_EXTENSIONS:
                continue
            if any(part.startswith(".") or part in ("node_modules", "__pycache__", ".venv") for part in p.parts):
                continue
            try:
                res = self.ingest_file(p)
                if res["status"] == "unchanged":
                    unchanged += 1
                else:
                    indexed += 1
            except Exception as exc:
                errors.append(f"{p.name}: {exc}")
        return {"indexed": indexed, "unchanged": unchanged, "errors": errors}

    def _store_chunks(
        self,
        *,
        path_str: str,
        file_name: str,
        file_type: str,
        sha256: str,
        chunks: list[tuple[str, str]],
        existing_doc_id: str | None,
    ) -> dict[str, Any]:
        if existing_doc_id:
            self.delete_document(existing_doc_id)

        doc_id = str(uuid.uuid4())
        now = time.time()
        self._conn.execute(
            """
            INSERT INTO rag_documents (id, path, file_name, file_type, sha256, chunk_count, indexed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (doc_id, path_str, file_name, file_type, sha256, len(chunks), now),
        )
        for idx, (locator, body) in enumerate(chunks):
            chunk_id = str(uuid.uuid4())
            vec = _try_embed(body)
            self._conn.execute(
                """
                INSERT INTO rag_chunks (id, doc_id, chunk_index, locator, text, embedding, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (chunk_id, doc_id, idx, locator, body, _encode_vec(vec), now),
            )
            if self._fts_enabled:
                self._conn.execute(
                    "INSERT INTO rag_chunks_fts (chunk_id, doc_id, text) VALUES (?, ?, ?)",
                    (chunk_id, doc_id, body),
                )
        self._conn.commit()
        return {"status": "indexed", "doc_id": doc_id, "file_name": file_name, "chunks": len(chunks)}

    def search(self, query: str, top_k: int | None = None, *, query_embedding: list[float] | None = None) -> list[RAGHit]:
        """Hybrid BM25 (FTS5) + Vector cosine similarity search with citations."""
        k = int(top_k or settings.rag_config.get("top_k", 6))
        alpha = float(settings.rag_config.get("hybrid_alpha", 0.65))
        if not query.strip():
            return []

        rows = self._conn.execute(
            """
            SELECT c.id, c.doc_id, c.locator, c.text, c.embedding, d.file_name, d.path
            FROM rag_chunks c
            JOIN rag_documents d ON d.id = c.doc_id
            """
        ).fetchall()
        if not rows:
            return []

        # 1. Keyword scores via FTS5 BM25 (with token-overlap fallback)
        kw_scores: dict[str, float] = {}
        tokens = [t.strip('"*\'.,?!()[]{}') for t in query.lower().split() if len(t.strip('"*\'.,?!()[]{}')) >= 2]
        if self._fts_enabled and tokens:
            fts_q = " OR ".join(f'"{t}"' for t in tokens[:12])
            try:
                fts_rows = self._conn.execute(
                    """
                    SELECT chunk_id, bm25(rag_chunks_fts) AS rank
                    FROM rag_chunks_fts
                    WHERE rag_chunks_fts MATCH ?
                    ORDER BY rank
                    LIMIT ?
                    """,
                    (fts_q, max(k * 6, 30)),
                ).fetchall()
                if fts_rows:
                    max_r = max(abs(float(r["rank"])) for r in fts_rows) or 1.0
                    for r in fts_rows:
                        kw_scores[r["chunk_id"]] = abs(float(r["rank"])) / max_r
            except sqlite3.OperationalError:
                pass

        if not kw_scores and tokens:
            for r in rows:
                low = r["text"].lower()
                hits = sum(1 for t in tokens if t in low)
                if hits:
                    kw_scores[r["id"]] = hits / len(tokens)

        # 2. Vector scores (when query embedding & chunk embeddings exist)
        q_vec: np.ndarray | None = None
        if query_embedding is not None:
            q_vec = np.array(query_embedding, dtype=np.float32)
        else:
            raw_q = _try_embed(query)
            if raw_q:
                q_vec = np.array(raw_q, dtype=np.float32)

        q_norm = float(np.linalg.norm(q_vec)) if q_vec is not None else 0.0

        hits_out: list[RAGHit] = []
        for r in rows:
            kw_s = kw_scores.get(r["id"], 0.0)
            vec_s = 0.0
            c_vec = _decode_vec(r["embedding"]) if q_vec is not None else None
            if q_vec is not None and c_vec is not None and q_norm > 0 and len(c_vec) == len(q_vec):
                c_norm = float(np.linalg.norm(c_vec))
                if c_norm > 0:
                    vec_s = max(0.0, float(np.dot(q_vec, c_vec) / (q_norm * c_norm)))

            if q_vec is not None and c_vec is not None:
                total = alpha * vec_s + (1.0 - alpha) * kw_s
            else:
                total = kw_s

            if total <= 0.0:
                continue

            hits_out.append(
                RAGHit(
                    chunk_id=r["id"],
                    doc_id=r["doc_id"],
                    file_name=r["file_name"],
                    path=r["path"],
                    locator=r["locator"],
                    text=r["text"],
                    score=round(total, 4),
                    vector_score=round(vec_s, 4),
                    keyword_score=round(kw_s, 4),
                )
            )

        hits_out.sort(key=lambda h: h.score, reverse=True)
        return hits_out[:k]

    def list_documents(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT id, path, file_name, file_type, sha256, chunk_count, indexed_at FROM rag_documents ORDER BY indexed_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]

    def delete_document(self, doc_id: str) -> bool:
        if self._fts_enabled:
            self._conn.execute("DELETE FROM rag_chunks_fts WHERE doc_id = ?", (doc_id,))
        cur = self._conn.execute("DELETE FROM rag_documents WHERE id = ?", (doc_id,))
        self._conn.commit()
        return cur.rowcount > 0


_rag_store: DocumentRAGStore | None = None


def get_rag_store() -> DocumentRAGStore:
    global _rag_store
    if _rag_store is None:
        _rag_store = DocumentRAGStore()
    return _rag_store
