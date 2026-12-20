"""
ragnarok/memory/rag.py
──────────────────────
Hybrid Document & Codebase RAG Engine for Ragnarok.

Upgraded with OpenUltron parity:
  - Reciprocal Rank Fusion (RRF, k=60, fetch_k=top_k*3) replacing naive linear blending.
  - Vectorized L2-normalized NumPy matrix matmul + np.argpartition top-k (no struct.unpack loops).
  - Fence-aware Markdown header breadcrumb chunking.
  - DOCX 64 MiB zip-bomb protection, binary NUL-byte sniffing, and sensitive-file skipping.
  - `embedding_model_version` column on `rag_chunks` (auto-migrated).
  - Thread-safe `threading.RLock` around SQLite WAL connection.
"""

from __future__ import annotations

import csv
import hashlib
import io
import logging
import re
import sqlite3
import struct
import threading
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
from ragnarok.safety.sandbox import is_sensitive_file

logger = logging.getLogger(__name__)

_RAG_DB_NAME = "ragnarok_rag.db"
_DOCX_MAX_XML_BYTES = 64 * 1024 * 1024   # 64 MiB zip-bomb cap
_RRF_K = 60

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
    id                      TEXT PRIMARY KEY,
    doc_id                  TEXT NOT NULL REFERENCES rag_documents(id) ON DELETE CASCADE,
    chunk_index             INTEGER NOT NULL,
    locator                 TEXT NOT NULL DEFAULT '',
    text                    TEXT NOT NULL,
    embedding               BLOB,
    embedding_model_version TEXT NOT NULL DEFAULT '',
    created_at              REAL NOT NULL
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


def reciprocal_rank_fusion(
    ranked_lists: list[tuple[list[str], float]],
    *,
    k: int = _RRF_K,
) -> dict[str, float]:
    """Scale-invariant weighted Reciprocal Rank Fusion across multiple retrievers."""
    scores: dict[str, float] = {}
    for ids, weight in ranked_lists:
        for rank, doc_id in enumerate(ids, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + weight / (k + rank)
    return scores


def _looks_binary(sample: bytes) -> bool:
    return b"\x00" in sample[:4096]


def _encode_vec(vec: list[float] | None) -> bytes | None:
    if not vec:
        return None
    return np.asarray(vec, dtype=np.float32).tobytes()


def _try_embed(text: str) -> list[float] | None:
    try:
        return llm.embed(text)
    except Exception as exc:
        logger.debug("RAG embedding skipped (fallback to BM25): %s", exc)
        return None


def _current_embed_model() -> str:
    try:
        return str(llm.get_provider_status()["models"]["embed"])
    except Exception:
        return settings.model_embed


def _extract_docx_text(path: Path) -> list[tuple[str, str]]:
    """Extract paragraphs from .docx with zip-bomb uncompressed-size guard."""
    paragraphs: list[str] = []
    with zipfile.ZipFile(path, "r") as zf:
        if "word/document.xml" not in zf.namelist():
            return []
        info = zf.getinfo("word/document.xml")
        if info.file_size > _DOCX_MAX_XML_BYTES:
            raise ValueError(
                f"DOCX XML size ({info.file_size:,} bytes) exceeds 64 MiB safety cap."
            )
        xml_bytes = zf.read("word/document.xml")
    if len(xml_bytes) > _DOCX_MAX_XML_BYTES:
        raise ValueError("DOCX expanded XML exceeded 64 MiB safety cap.")
    root = ET.fromstring(xml_bytes)
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    for p in root.findall(".//w:p", ns):
        texts = [t.text for t in p.findall(".//w:t", ns) if t.text]
        if texts:
            paragraphs.append("".join(texts))
    joined = "\n".join(paragraphs)
    return _chunk_plain_text(joined)


def _extract_pdf_pages(path: Path) -> list[tuple[str, str]]:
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
        for sub_idx, (_, body) in enumerate(_chunk_plain_text(txt)):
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
        batch = rows[start : start + rows_per_chunk]
        lines = [f"Columns: {header}"] + [" | ".join(r) for r in batch]
        end_row = start + len(batch)
        chunks.append((f"rows {start + 1}-{end_row}", "\n".join(lines)))
    if not chunks:
        chunks.append(("row 1", header))
    return chunks


def _chunk_markdown_breadcrumbs(text: str, chunk_size: int | None = None) -> list[tuple[str, str]]:
    """Fence-aware Markdown chunker preserving active heading breadcrumbs."""
    c_size = int(chunk_size or settings.rag_config.get("chunk_size", 900))
    lines = text.splitlines()
    if not lines:
        return []

    heading_stack: list[tuple[int, str]] = []
    buf: list[str] = []
    buf_chars = 0
    in_fence = False
    chunks: list[tuple[str, str]] = []
    sec_idx = 1

    def _breadcrumb() -> str:
        return " > ".join(h for _, h in heading_stack) or f"sec {sec_idx}"

    def _flush() -> None:
        nonlocal sec_idx, buf, buf_chars
        body = "\n".join(buf).strip()
        if body:
            crumb = _breadcrumb()
            prefixed = f"[{crumb}]\n{body}" if heading_stack else body
            chunks.append((crumb[:80], prefixed))
            sec_idx += 1
        buf = []
        buf_chars = 0

    for line in lines:
        stripped = line.strip()
        if stripped.startswith(("```", "~~~")):
            in_fence = not in_fence
        m_h = None if in_fence else re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
        if m_h:
            if buf:
                _flush()
            lvl = len(m_h.group(1))
            title = m_h.group(2).strip()
            heading_stack = [(l, h) for l, h in heading_stack if l < lvl]
            heading_stack.append((lvl, title))
            continue
        if buf and buf_chars + len(line) + 1 > c_size:
            _flush()
        buf.append(line)
        buf_chars += len(line) + 1

    if buf:
        _flush()
    return chunks


def _chunk_code_lines(text: str, chunk_size: int = 900) -> list[tuple[str, str]]:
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
    """Thread-safe SQLite + FTS5 + Vectorized RRF hybrid retriever."""

    def __init__(self, db_path: Path | None = None) -> None:
        self._db_path = db_path or (settings.db_dir / _RAG_DB_NAME)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self._db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA foreign_keys=ON")
            self._conn.executescript(_SCHEMA_SQL)
            # Schema migration for existing DBs missing embedding_model_version
            cols = {r["name"] for r in self._conn.execute("PRAGMA table_info(rag_chunks)").fetchall()}
            if "embedding_model_version" not in cols:
                self._conn.execute("ALTER TABLE rag_chunks ADD COLUMN embedding_model_version TEXT NOT NULL DEFAULT ''")
            self._fts_enabled = False
            try:
                self._conn.executescript(_FTS_SQL)
                self._fts_enabled = True
            except sqlite3.OperationalError:
                self._fts_enabled = False
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def ingest_file(self, file_path: Path | str, *, force: bool = False) -> dict[str, Any]:
        path = Path(file_path).resolve()
        if not path.exists() or not path.is_file():
            raise FileNotFoundError(f"File not found: {path}")
        if is_sensitive_file(path):
            raise ValueError(f"Skipped sensitive/credential file: {path.name}")

        ext = path.suffix.lower()
        if ext not in _SUPPORTED_EXTENSIONS:
            raise ValueError(f"Unsupported file extension '{ext}' for {path.name}")

        raw_bytes = path.read_bytes()
        if ext not in (".pdf", ".docx") and _looks_binary(raw_bytes):
            raise ValueError(f"Skipped binary file containing NUL bytes: {path.name}")

        sha256 = hashlib.sha256(raw_bytes).hexdigest()

        with self._lock:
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
        elif ext in (".md", ".markdown"):
            text = raw_bytes.decode("utf-8", errors="replace")
            chunks = _chunk_markdown_breadcrumbs(text)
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
        sha256 = hashlib.sha256(content.encode("utf-8")).hexdigest()
        virtual_path = f"memory://{name}"
        with self._lock:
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
        chunks = _chunk_markdown_breadcrumbs(content) if file_type in ("md", "markdown") else _chunk_plain_text(content)
        return self._store_chunks(
            path_str=virtual_path,
            file_name=name,
            file_type=file_type,
            sha256=sha256,
            chunks=chunks,
            existing_doc_id=existing["id"] if existing else None,
        )

    def ingest_directory(self, directory: Path | str, *, recursive: bool = True) -> dict[str, Any]:
        root = Path(directory).resolve()
        if not root.exists() or not root.is_dir():
            raise FileNotFoundError(f"Directory not found: {root}")
        iterator = root.rglob("*") if recursive else root.glob("*")
        indexed = 0
        unchanged = 0
        skipped_sensitive = 0
        errors: list[str] = []
        for p in iterator:
            if not p.is_file() or p.suffix.lower() not in _SUPPORTED_EXTENSIONS:
                continue
            if any(part.startswith(".") or part in ("node_modules", "__pycache__", ".venv") for part in p.parts):
                continue
            if is_sensitive_file(p):
                skipped_sensitive += 1
                continue
            try:
                res = self.ingest_file(p)
                if res["status"] == "unchanged":
                    unchanged += 1
                else:
                    indexed += 1
            except Exception as exc:
                errors.append(f"{p.name}: {exc}")
        return {"indexed": indexed, "unchanged": unchanged, "skipped_sensitive": skipped_sensitive, "errors": errors}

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
        embed_ver = _current_embed_model()
        with self._lock:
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
                    INSERT INTO rag_chunks (id, doc_id, chunk_index, locator, text, embedding, embedding_model_version, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (chunk_id, doc_id, idx, locator, body, _encode_vec(vec), embed_ver if vec else "", now),
                )
                if self._fts_enabled:
                    self._conn.execute(
                        "INSERT INTO rag_chunks_fts (chunk_id, doc_id, text) VALUES (?, ?, ?)",
                        (chunk_id, doc_id, body),
                    )
            self._conn.commit()
        return {"status": "indexed", "doc_id": doc_id, "file_name": file_name, "chunks": len(chunks)}

    def search(self, query: str, top_k: int | None = None, *, query_embedding: list[float] | None = None) -> list[RAGHit]:
        """Hybrid BM25 (FTS5) + Vectorized NumPy cosine search fused with RRF (k=60)."""
        k = int(top_k or settings.rag_config.get("top_k", 6))
        alpha = float(settings.rag_config.get("hybrid_alpha", 0.65))
        fetch_k = max(k * 3, 24)
        if not query.strip():
            return []

        with self._lock:
            rows = self._conn.execute(
                """
                SELECT c.id, c.doc_id, c.locator, c.text, c.embedding, d.file_name, d.path
                FROM rag_chunks c
                JOIN rag_documents d ON d.id = c.doc_id
                """
            ).fetchall()
        if not rows:
            return []

        row_map = {r["id"]: r for r in rows}

        # 1. Keyword ranked list via FTS5 BM25 (or token-overlap fallback)
        kw_ranked: list[str] = []
        kw_scores: dict[str, float] = {}
        tokens = [t.strip('"*\'.,?!()[]{}') for t in query.lower().split() if len(t.strip('"*\'.,?!()[]{}')) >= 2]
        if self._fts_enabled and tokens:
            fts_q = " OR ".join(f'"{t}"' for t in tokens[:12])
            try:
                with self._lock:
                    fts_rows = self._conn.execute(
                        """
                        SELECT chunk_id, bm25(rag_chunks_fts) AS rank
                        FROM rag_chunks_fts
                        WHERE rag_chunks_fts MATCH ?
                        ORDER BY rank
                        LIMIT ?
                        """,
                        (fts_q, fetch_k),
                    ).fetchall()
                for r in fts_rows:
                    cid = r["chunk_id"]
                    kw_ranked.append(cid)
                    kw_scores[cid] = abs(float(r["rank"]))
            except sqlite3.OperationalError:
                pass

        if not kw_ranked and tokens:
            overlap_pairs: list[tuple[float, str]] = []
            for r in rows:
                low = r["text"].lower()
                hits = sum(1 for t in tokens if t in low)
                if hits:
                    overlap_pairs.append((hits / len(tokens), r["id"]))
            overlap_pairs.sort(key=lambda x: x[0], reverse=True)
            for sc, cid in overlap_pairs[:fetch_k]:
                kw_ranked.append(cid)
                kw_scores[cid] = sc

        # 2. Vectorized L2-normalized NumPy matmul + argpartition top-k
        vec_ranked: list[str] = []
        vec_scores: dict[str, float] = {}
        q_vec: np.ndarray | None = None
        if query_embedding is not None:
            q_vec = np.asarray(query_embedding, dtype=np.float32)
        else:
            raw_q = _try_embed(query)
            if raw_q:
                q_vec = np.asarray(raw_q, dtype=np.float32)

        if q_vec is not None and q_vec.size > 0:
            q_norm = float(np.linalg.norm(q_vec))
            if q_norm > 0:
                q_unit = q_vec / q_norm
                dim = q_unit.size
                vec_ids: list[str] = []
                vec_list: list[np.ndarray] = []
                for r in rows:
                    blob = r["embedding"]
                    if blob and len(blob) == dim * 4:
                        vec_ids.append(r["id"])
                        vec_list.append(np.frombuffer(blob, dtype=np.float32))
                if vec_list:
                    mat = np.vstack(vec_list)
                    norms = np.linalg.norm(mat, axis=1, keepdims=True)
                    norms[norms == 0] = 1.0
                    sims = (mat / norms) @ q_unit
                    take = min(fetch_k, len(sims))
                    top_idx = np.argpartition(sims, -take)[-take:]
                    top_idx = top_idx[np.argsort(sims[top_idx])[::-1]]
                    for i in top_idx:
                        sim_val = float(sims[i])
                        if sim_val > 0.0:
                            cid = vec_ids[int(i)]
                            vec_ranked.append(cid)
                            vec_scores[cid] = sim_val

        # 3. Scale-invariant RRF fusion
        ranked_lists: list[tuple[list[str], float]] = []
        if vec_ranked:
            ranked_lists.append((vec_ranked, alpha))
        if kw_ranked:
            ranked_lists.append((kw_ranked, 1.0 - alpha if vec_ranked else 1.0))

        fused = reciprocal_rank_fusion(ranked_lists, k=_RRF_K)
        if not fused:
            return []

        top_ids = sorted(fused.keys(), key=lambda cid: fused[cid], reverse=True)[:k]
        hits_out: list[RAGHit] = []
        for cid in top_ids:
            r = row_map.get(cid)
            if not r:
                continue
            hits_out.append(
                RAGHit(
                    chunk_id=r["id"],
                    doc_id=r["doc_id"],
                    file_name=r["file_name"],
                    path=r["path"],
                    locator=r["locator"],
                    text=r["text"],
                    score=round(fused[cid], 5),
                    vector_score=round(vec_scores.get(cid, 0.0), 4),
                    keyword_score=round(kw_scores.get(cid, 0.0), 4),
                )
            )
        return hits_out

    def list_documents(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, path, file_name, file_type, sha256, chunk_count, indexed_at FROM rag_documents ORDER BY indexed_at DESC"
            ).fetchall()
        return [dict(r) for r in rows]

    def delete_document(self, doc_id: str) -> bool:
        with self._lock:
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
