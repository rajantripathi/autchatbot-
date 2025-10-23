#!/usr/bin/env python3
"""Utility script to inspect hybrid retrieval results."""
from __future__ import annotations

import argparse
import json
import os
import sys
import textwrap
from typing import Any, Dict, Sequence

import httpx
from dotenv import load_dotenv

# Load environment variables early so store/retriever pick them up.
load_dotenv()

try:
    from rag.retriever import get_retriever
except ModuleNotFoundError:  # pragma: no cover - defensive import for editable installs
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if repo_root not in sys.path:
        sys.path.append(repo_root)
    from rag.retriever import get_retriever  # type: ignore
from rag.retriever import HybridRetriever


def _shorten(text: str, width: int, max_lines: int) -> str:
    normalized = " ".join(text.split())
    wrapped = textwrap.wrap(normalized, width=width)
    if not wrapped:
        return ""
    snippet = wrapped[:max_lines]
    if len(wrapped) > max_lines:
        snippet[-1] += " …"
    return "\n      ".join(snippet)


def _format_metadata(metadata: Dict[str, Any]) -> str:
    if not metadata:
        return "{}"
    important = {k: metadata[k] for k in ("source", "type", "title", "row_index") if k in metadata}
    extras = {k: v for k, v in metadata.items() if k not in important}
    if extras:
        important.update(extras)
    return json.dumps(important, ensure_ascii=False)


def debug_retrieval(query: str, top_k_dense: int, top_k_final: int, as_json: bool, width: int) -> int:
    retriever: HybridRetriever = get_retriever()

    try:
        payload = retriever.diagnostics(query=query, top_k_dense=top_k_dense, top_k_final=top_k_final)
    except httpx.HTTPError as exc:
        base_url = getattr(retriever.store.embeddings, "base_url", "the configured Ollama endpoint")
        message = (
            "Failed to fetch embeddings from Ollama. "
            f"Ensure the service is running at {base_url}."
        )
        if as_json:
            response = {"query": query, "error": str(exc), "message": message}
            print(json.dumps(response, indent=2, ensure_ascii=False))
        else:
            print(message)
            print(f"Details: {exc}")
        return 1

    results = payload.get("results", [])

    if as_json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    print(
        f"Query: {payload['query']}\n"
        f"Dense top-k={payload['top_k_dense']} • Final top-k={payload['top_k_final']}\n"
    )

    if not results:
        print("No documents found for the supplied query.")
        return 0

    for result in results:
        snippet = _shorten(result["text"], width=width, max_lines=3)
        metadata_json = _format_metadata(result.get("metadata", {}))
        scores = result.get("scores", {})
        print(
            f"#{result['rank']} hybrid={scores.get('hybrid_norm', 0.0):.3f} "
            f"(bm25={scores.get('bm25_norm', 0.0):.3f}, "
            f"dense={scores.get('dense_similarity_norm', 0.0):.3f}, "
            f"dist={scores.get('dense_distance', 0.0):.3f})"
        )
        if result.get("id"):
            print(f"   id: {result['id']}")
        print(f"   metadata: {metadata_json}")
        if snippet:
            print(f"   text: {snippet}")
        print("")

    print("Tip: pass --json for machine-readable output.")
    return 0


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Inspect dense + lexical retrieval scores for a query.")
    parser.add_argument("query", nargs="?", help="Natural-language question to search for.")
    parser.add_argument("--top-k-dense", type=int, default=int(os.getenv("TOP_K_DENSE", "24")), dest="top_k_dense")
    parser.add_argument("--top-k-final", type=int, default=int(os.getenv("TOP_K_FINAL", "8")), dest="top_k_final")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON instead of text output.")
    parser.add_argument("--width", type=int, default=88, help="Wrap preview text to this column width.")
    args = parser.parse_args(argv)

    if not args.query:
        parser.error("you must provide a query, e.g. `python scripts/debug_retrieval.py \"When do classes start?\"`")

    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    return debug_retrieval(
        query=args.query,
        top_k_dense=args.top_k_dense,
        top_k_final=args.top_k_final,
        as_json=args.json,
        width=args.width,
    )


if __name__ == "__main__":
    raise SystemExit(main())
