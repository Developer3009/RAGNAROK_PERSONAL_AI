"""
ragnarok/skills/rag_search.py
─────────────────────────────
Skill: rag_search
Hybrid document and codebase RAG search + indexing across PDF, DOCX, CSV,
Markdown, and source code files inside allowed directories.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from ragnarok.config import settings
from ragnarok.memory.rag import get_rag_store
from ragnarok.safety.sandbox import PathSandbox, SandboxViolation
from ragnarok.skills.registry import SkillManifest

logger = logging.getLogger(__name__)

MANIFEST = SkillManifest(
    name="rag_search",
    description=(
        "Search or index local documents and codebases (PDF, DOCX, CSV, Markdown, Python/JS) "
        "using hybrid FTS5 keyword + vector similarity retrieval with exact file/page/line citations."
    ),
    risk_level="low",
    required_permissions=[],
    parameters={
        "action": {
            "type": "string",
            "description": "'search' (default), 'index_file', 'index_dir', or 'list_docs'.",
            "enum": ["search", "index_file", "index_dir", "list_docs"],
        },
        "query": {
            "type": "string",
            "description": "Search query for action='search'.",
        },
        "path": {
            "type": "string",
            "description": "File or directory path inside allowed folders for index_file / index_dir.",
        },
        "top_k": {
            "type": "integer",
            "description": "Maximum number of cited chunks to return (default 5).",
        },
    },
    required=[],
)


def run(args: dict[str, Any]) -> str:
    action = str(args.get("action") or "search").lower().strip()
    store = get_rag_store()

    if action == "list_docs":
        docs = store.list_documents()
        if not docs:
            return "No documents indexed in RAG store yet."
        lines = [f"- {d['file_name']} ({d['file_type']}, {d['chunk_count']} chunks) — {d['path']}" for d in docs]
        return "Indexed documents:\n" + "\n".join(lines)

    if action in ("index_file", "index_dir"):
        raw_path = str(args.get("path") or "").strip().strip("'\"")
        if not raw_path:
            return "Error: 'path' is required for indexing."
        sandbox = PathSandbox(allowed_dirs=settings.allowed_folders)
        try:
            safe_path = sandbox.validate(raw_path, must_exist=True)
        except SandboxViolation as exc:
            return f"Error: {exc}"
        if action == "index_file":
            res = store.ingest_file(safe_path)
            return f"RAG index_file: {res['file_name']} -> {res['status']} ({res['chunks']} chunks)"
        res = store.ingest_directory(safe_path)
        return (
            f"RAG index_dir '{safe_path}': indexed={res['indexed']}, "
            f"unchanged={res['unchanged']}, errors={len(res['errors'])}"
        )

    # Default: search
    query = str(args.get("query") or "").strip()
    if not query:
        return "Error: 'query' is required for rag_search."
    top_k = min(max(int(args.get("top_k", 5)), 1), 15)
    hits = store.search(query, top_k=top_k)
    if not hits:
        return f"No relevant document chunks found for: {query!r}"

    blocks: list[str] = []
    for i, hit in enumerate(hits, start=1):
        blocks.append(
            f"[{i}] {hit.citation} (score={hit.score:.3f})\n{hit.text[:700]}"
        )
    return "\n\n---\n\n".join(blocks)
