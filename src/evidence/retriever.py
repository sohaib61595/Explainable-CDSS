"""
Offline Evidence Retriever Module (L5 & §2.3).
Literature trace: Gencer 2026 (RAG over KDIGO/PubMed adapted strictly offline).
Combines BM25Okapi lexical ranking (rank_bm25) + TF-IDF cosine similarity + exact SHAP driver tag
overlap over configs/evidence_cards.json with zero network downloads.
Optional dense embeddings / FAISS kept disabled behind an explicit flag (default offline CPU-only).
"""

import os
import json
from typing import Any, Dict, List, Optional
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

try:
    from rank_bm25 import BM25Okapi
    HAS_BM25 = True
except ImportError:
    HAS_BM25 = False

from src.config import CONFIG


class OfflineEvidenceRetriever:
    def __init__(self, cards_path: Optional[str] = None, use_dense_embeddings: bool = False):
        if use_dense_embeddings:
            raise NotImplementedError(
                "Optional dense embeddings / FAISS disabled in offline CPU-only default mode (§2.3)."
            )
        if cards_path is None:
            rel_path = CONFIG["paths"].get("evidence_cards_path", "configs/evidence_cards.json")
            base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
            cards_path = os.path.join(base_dir, rel_path)
            if not os.path.exists(cards_path):
                cards_path = os.path.join(os.getcwd(), "configs", "evidence_cards.json")

        self.cards_path = cards_path
        with open(self.cards_path, "r", encoding="utf-8") as f:
            self.cards: List[Dict[str, Any]] = json.load(f)

        self.corpus_texts = [
            " ".join([
                c.get("condition", ""),
                c.get("title", ""),
                " ".join(c.get("feature_tags", [])),
                " ".join(c.get("driver_keywords", [])),
                c.get("evidence_pointer", ""),
            ]).lower()
            for c in self.cards
        ]
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        self.card_matrix = self.vectorizer.fit_transform(self.corpus_texts)

        self.bm25 = None
        if HAS_BM25:
            tokenized_corpus = [txt.split() for txt in self.corpus_texts]
            self.bm25 = BM25Okapi(tokenized_corpus)

    def retrieve_for_drivers(
        self, top_drivers: Optional[List[Any]], condition_hint: str = "", top_k: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Deterministically retrieves ranked non-prescriptive guideline evidence cards
        matching the patient's top SHAP drivers using BM25 + TF-IDF + driver-tag overlap.
        """
        driver_feats: List[str] = []
        query_terms = [str(condition_hint).lower()]
        for d in top_drivers or []:
            if isinstance(d, dict):
                feat = str(d.get("feature", "")).lower()
                raw_feat = str(d.get("raw_feature", feat)).lower()
                driver_feats.extend([feat, raw_feat])
                query_terms.append(feat.replace("_", " "))
                query_terms.append(raw_feat.replace("_", " "))
            else:
                s = str(d).lower()
                driver_feats.append(s)
                query_terms.append(s.replace("_", " "))

        query_str = " ".join(query_terms).strip() or "chronic kidney disease diabetes heart failure"
        q_vec = self.vectorizer.transform([query_str])
        tfidf_scores = cosine_similarity(q_vec, self.card_matrix).flatten()

        bm25_norm = [0.0] * len(self.cards)
        if self.bm25 is not None:
            raw_bm25 = np.asarray(self.bm25.get_scores(query_str.split()), dtype=float)
            max_b = float(np.max(raw_bm25)) if np.max(raw_bm25) > 0 else 1.0
            bm25_norm = (raw_bm25 / max_b).tolist()

        scored: List[Dict[str, Any]] = []
        driver_set = {f.strip() for f in driver_feats if f}
        for idx, card in enumerate(self.cards):
            card_tags = {t.lower() for t in card.get("feature_tags", [])}
            tag_overlap = sorted(driver_set.intersection(card_tags))
            if not tag_overlap:
                for df_name in driver_set:
                    for tag in card_tags:
                        if tag in df_name or df_name in tag:
                            tag_overlap.append(tag)
            tag_overlap = sorted(set(tag_overlap))

            cond_bonus = 0.25 if condition_hint and condition_hint.lower() in card.get("condition", "").lower() else 0.0
            tag_bonus = 0.35 * min(len(tag_overlap), 3)
            lexical_score = 0.5 * float(tfidf_scores[idx]) + 0.5 * float(bm25_norm[idx])
            total_score = lexical_score + cond_bonus + tag_bonus

            if total_score > 0.05:
                card_copy = dict(card)
                card_copy["retrieval_score"] = round(total_score, 4)
                card_copy["matched_drivers"] = tag_overlap
                card_copy["retrieval_engine"] = "BM25+TF-IDF (Offline)" if self.bm25 is not None else "TF-IDF (Offline)"
                scored.append(card_copy)

        scored.sort(key=lambda c: c["retrieval_score"], reverse=True)
        return scored[:top_k] if scored else [dict(self.cards[0], retrieval_score=0.0, matched_drivers=[])]
