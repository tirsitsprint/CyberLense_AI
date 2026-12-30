"""Source-grounded Retrieval-Augmented Generation (RAG) pipeline.

Uses deterministic TF-IDF + cosine similarity behind a clean retriever
abstraction so sentence-transformers + pgvector can be swapped in without
changing API contracts. Explicitly abstains when approved documents do not
provide sufficient supporting evidence.
"""

from __future__ import annotations

import re
from typing import Any

import numpy as np
from django.conf import settings
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .models import DocumentChunk, KnowledgeDocument


def chunk_markdown_document(text: str, max_chars: int = 550) -> list[dict[str, Any]]:
    """Split Markdown or plain text into section-aware searchable chunks."""
    lines = text.splitlines()
    sections: list[tuple[str, list[str]]] = []
    current_section = "Overview"
    buf: list[str] = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#"):
            if buf and "\n".join(buf).strip():
                sections.append((current_section, buf))
            current_section = stripped.lstrip("#").strip() or current_section
            buf = []
        else:
            buf.append(line)
    if buf and "\n".join(buf).strip():
        sections.append((current_section, buf))

    chunks: list[dict[str, Any]] = []
    idx = 0
    for section_title, sec_lines in sections:
        body = "\n".join(sec_lines).strip()
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
        current_chunk = ""
        for para in paragraphs:
            candidate = f"{current_chunk}\n\n{para}".strip() if current_chunk else para
            if len(candidate) <= max_chars:
                current_chunk = candidate
            else:
                if current_chunk:
                    chunks.append({"chunk_index": idx, "section": section_title, "content": current_chunk})
                    idx += 1
                current_chunk = para
        if current_chunk:
            chunks.append({"chunk_index": idx, "section": section_title, "content": current_chunk})
            idx += 1

    return chunks


def index_document(doc: KnowledgeDocument) -> int:
    doc.chunks.all().delete()
    chunks = chunk_markdown_document(doc.content)
    objs = [
        DocumentChunk(
            document=doc,
            chunk_index=c["chunk_index"],
            section=c["section"],
            content=c["content"],
            metadata={"doc_title": doc.title, "doc_type": doc.doc_type, "version": doc.version_label},
        )
        for c in chunks
    ]
    DocumentChunk.objects.bulk_create(objs)
    return len(objs)


def _extract_relevant_sentences(question: str, chunk_texts: list[str], max_sentences: int = 4) -> list[str]:
    q_tokens = {w for w in re.findall(r"[a-zA-Z0-9]{3,}", question.lower())}
    candidates: list[tuple[int, str]] = []
    for txt in chunk_texts:
        # Clean markdown bullets for readability
        cleaned = re.sub(r"^\s*[-*]\s+", "", txt, flags=re.MULTILINE)
        for sent in re.split(r"(?<=[.!?])\s+|\n+", cleaned):
            s = sent.strip().strip("#").strip()
            if len(s) < 25:
                continue
            s_tokens = {w for w in re.findall(r"[a-zA-Z0-9]{3,}", s.lower())}
            overlap = len(q_tokens & s_tokens)
            if overlap > 0:
                candidates.append((overlap, s))
    candidates.sort(key=lambda pair: pair[0], reverse=True)
    seen = set()
    selected = []
    for _, s in candidates:
        if s not in seen:
            seen.add(s)
            selected.append(s)
        if len(selected) >= max_sentences:
            break
    return selected


def answer_question(
    question: str,
    top_k: int = 3,
    min_similarity: float | None = None,
) -> dict[str, Any]:
    threshold = settings.RAG_SIMILARITY_THRESHOLD if min_similarity is None else float(min_similarity)
    clean_q = question.strip()
    if not clean_q:
        return {
            "question": question,
            "grounded": False,
            "answer": "Please enter a cybersecurity question to search the approved document collection.",
            "citations": [],
            "retrieval_backend": "tfidf_cosine_v1",
            "similarity_threshold": threshold,
        }

    chunks = list(
        DocumentChunk.objects.select_related("document").filter(document__is_approved=True)
    )
    if not chunks:
        return {
            "question": clean_q,
            "grounded": False,
            "answer": (
                "Insufficient evidence: there are currently no approved documents indexed in CyberLens AI. "
                "Upload approved policies or guides before querying."
            ),
            "citations": [],
            "retrieval_backend": "tfidf_cosine_v1",
            "similarity_threshold": threshold,
        }

    corpus = [f"{c.document.title} {c.section} {c.content}" for c in chunks]
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True)
    matrix = vectorizer.fit_transform(corpus)
    q_vec = vectorizer.transform([clean_q])
    sims = cosine_similarity(q_vec, matrix).flatten()

    top_indices = np.argsort(sims)[::-1][:top_k]
    hits = [(int(i), float(sims[i])) for i in top_indices if sims[i] >= threshold]

    if not hits:
        best_sim = float(sims.max()) if len(sims) else 0.0
        return {
            "question": clean_q,
            "grounded": False,
            "answer": (
                "The approved security documents do not contain enough supporting evidence to answer this question "
                f"(highest retrieval similarity {best_sim:.3f} is below threshold {threshold:.2f}). "
                "CyberLens AI will not invent policy requirements or assume an asset is affected."
            ),
            "citations": [],
            "retrieval_backend": "tfidf_cosine_v1",
            "similarity_threshold": threshold,
            "max_similarity": round(best_sim, 4),
        }

    citations = []
    hit_texts = []
    for i, score in hits:
        c = chunks[i]
        excerpt = c.content if len(c.content) <= 320 else c.content[:317].rstrip() + "..."
        citations.append(
            {
                "document_id": str(c.document_id),
                "document_title": c.document.title,
                "doc_type": c.document.doc_type,
                "version_label": c.document.version_label,
                "chunk_index": c.chunk_index,
                "section": c.section,
                "similarity": round(score, 4),
                "excerpt": excerpt,
            }
        )
        hit_texts.append(c.content)

    key_sentences = _extract_relevant_sentences(clean_q, hit_texts)
    if key_sentences:
        synthesized = "Based on the retrieved approved documents:\n- " + "\n- ".join(key_sentences)
    else:
        synthesized = "See the cited passages below from the approved document collection."

    return {
        "question": clean_q,
        "grounded": True,
        "answer": (
            f"{synthesized}\n\n"
            "Note: Verify against the cited source passages below; AI-assisted summaries do not replace professional security judgment."
        ),
        "citations": citations,
        "retrieval_backend": "tfidf_cosine_v1",
        "similarity_threshold": threshold,
        "max_similarity": round(hits[0][1], 4),
    }
