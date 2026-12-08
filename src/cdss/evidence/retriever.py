"""Offline hybrid BM25 + TF-IDF + exact-match KB evidence retriever (`cdss.evidence.retriever`, L5, P8).

Purpose:
    Deterministically retrieves top-`k` curated guideline evidence cards from `evidence/kb/*.yaml`
    given up to top-8 SHAP driver features expanded via clinical synonyms, falling back cleanly
    to exact `linked_features` matching. Every returned claim attaches its citation source and
    `"pending clinician review"` status until verified by a human clinician.
Why:
    Satisfies L5 / P8 zero-network offline guideline grounding (`D-007`) cleanly.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from cdss.evidence.cards import EvidenceCardSpec, load_kb_evidence_cards
from src.evidence.retriever import OfflineEvidenceRetriever

FEATURE_CLINICAL_SYNONYMS: Dict[str, str] = {
    "sc": "serum creatinine egfr renal filtration kidney injury",
    "serum_creatinine": "serum creatinine egfr renal kidney cardiorenal",
    "bu": "blood urea renal azotemia filtration",
    "al": "urine albuminuria uacr glomerular kidney damage",
    "sg": "urine specific gravity concentrating kidney",
    "hemo": "hemoglobin anemia renal anemia",
    "pcv": "packed cell volume hematocrit anemia",
    "rbcc": "red blood cell count anemia",
    "ane": "anemia hemoglobin",
    "anaemia": "anemia hemoglobin",
    "sod": "serum sodium hyponatremia electrolyte",
    "pot": "serum potassium hyperkalemia electrolyte",
    "serum_sodium": "serum sodium hyponatremia heart failure",
    "ejection_fraction": "left ventricular ejection fraction lvef systolic heart failure hfref",
    "creatinine_phosphokinase": "creatinine phosphokinase cpk myocardial stress",
    "high_blood_pressure": "hypertension blood pressure systemic vascular",
    "bp": "blood pressure hypertension",
    "sbp": "systolic blood pressure hypotension acute acuity",
    "dbp": "diastolic blood pressure",
    "polyuria": "polyuria excessive urination osmotic diuresis hyperglycemia",
    "polydipsia": "polydipsia excessive thirst hyperglycemia diabetes",
    "polyphagia": "polyphagia excessive hunger hyperglycemia",
    "sudden_weight_loss": "unexplained weight loss diabetes hyperglycemia",
    "visual_blurring": "visual blurring retinopathy hyperglycemia",
    "delayed_healing": "slow wound healing primary care diabetes",
    "obesity": "obesity bmi cardiometabolic diabetes",
    "o2sat": "oxygen saturation spo2 hypoxemia respiratory acuity",
    "heartrate": "heart rate tachycardia hemodynamic acuity",
    "resprate": "respiratory rate tachypnea danger zone",
    "temperature": "temperature fever sepsis triage",
    "pain_score": "severe pain chest pain triage acuity",
    "cc_chest_pain": "chest pain acute coronary triage immediate physician",
    "cc_dyspnea": "dyspnea shortness of breath respiratory distress triage",
    "cc_altered_mental": "altered mental status confusion lethargy esi level",
    "cc_trauma": "trauma injury acute triage",
    "resprate_missing_ind": "unrecorded respiratory vital signs immediate bedside evaluation",
    "sbp_missing_ind": "unrecorded blood pressure vital signs immediate bedside evaluation",
    "o2sat_missing_ind": "unrecorded oxygen saturation vital signs immediate evaluation",
    "egfr_ckd_epi_2021": "estimated glomerular filtration rate egfr ckd cardiorenal",
    "shock_index": "shock index hemodynamic instability hypotension tachycardia",
}


class KBEvidenceRetriever:
    """Deterministic BM25 + TF-IDF + exact-linked-feature retriever over YAML KB cards."""

    def __init__(self, kb_dir: Optional[Path] = None, include_stubs: bool = False) -> None:
        self.cards: List[EvidenceCardSpec] = load_kb_evidence_cards(
            kb_dir=kb_dir, include_stubs=include_stubs
        )
        self.all_cards_with_stubs: List[EvidenceCardSpec] = load_kb_evidence_cards(
            kb_dir=kb_dir, include_stubs=True
        )
        self.corpus_texts: List[str] = [
            " ".join(
                [
                    c.topic,
                    " ".join(c.linked_features),
                    " ".join(c.clinical_synonyms),
                    c.claim_paraphrase,
                    c.source_org,
                ]
            ).lower()
            for c in self.cards
        ]
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        self.tfidf_matrix = self.vectorizer.fit_transform(self.corpus_texts) if self.corpus_texts else None
        self.bm25 = BM25Okapi([txt.split() for txt in self.corpus_texts]) if self.corpus_texts else None

    @staticmethod
    def expand_driver_names(top_drivers: Sequence[Any], max_drivers: int = 8) -> List[str]:
        """Extract normalized driver names up to top-8 from strings or SHAP driver dicts."""
        extracted: List[str] = []
        for drv in list(top_drivers)[:max_drivers]:
            if isinstance(drv, dict):
                raw_name = drv.get("feature") or drv.get("raw_feature") or ""
            else:
                raw_name = str(drv)
            clean = str(raw_name).strip().lower()
            if clean and clean not in extracted:
                extracted.append(clean)
        return extracted

    @classmethod
    def build_query(cls, top_drivers: Sequence[Any], condition_hint: str = "", max_drivers: int = 8) -> str:
        """Expand top-k SHAP driver feature names into synonym-enriched clinical query string."""
        drivers = cls.expand_driver_names(top_drivers, max_drivers=max_drivers)
        terms: List[str] = []
        if condition_hint:
            terms.append(str(condition_hint).strip().lower())
        for feat in drivers:
            terms.append(feat.replace("_", " "))
            syn = FEATURE_CLINICAL_SYNONYMS.get(feat)
            if syn:
                terms.append(syn)
        return " ".join(terms).strip()

    def retrieve_for_top_drivers(
        self,
        top_drivers: Sequence[Any],
        condition_hint: str = "",
        top_k: int = 3,
        max_drivers: int = 8,
    ) -> List[Dict[str, Any]]:
        """Deterministically retrieve top-`k` evidence cards with fallback to `linked_features`."""
        if not self.cards:
            return []

        drivers = self.expand_driver_names(top_drivers, max_drivers=max_drivers)
        query = self.build_query(drivers, condition_hint=condition_hint, max_drivers=max_drivers)

        if self.tfidf_matrix is not None and self.bm25 is not None and query:
            tfidf_scores = cosine_similarity(self.vectorizer.transform([query]), self.tfidf_matrix).flatten()
            raw_bm25 = np.asarray(self.bm25.get_scores(query.split()), dtype=float)
            max_b = float(np.max(raw_bm25)) if float(np.max(raw_bm25)) > 0.0 else 1.0
            bm25_scores = raw_bm25 / max_b
        else:
            tfidf_scores = np.zeros(len(self.cards), dtype=float)
            bm25_scores = np.zeros(len(self.cards), dtype=float)

        driver_set = set(drivers)
        candidates: List[Dict[str, Any]] = []
        for idx, card in enumerate(self.cards):
            card_feats = {f.lower() for f in card.linked_features}
            exact_hits = sorted(driver_set.intersection(card_feats))
            lex_score = 0.5 * float(tfidf_scores[idx]) + 0.5 * float(bm25_scores[idx])
            feat_bonus = 0.30 * min(len(exact_hits), 3)
            cond_bonus = 0.20 if condition_hint and condition_hint.lower() in card.topic.lower() else 0.0
            combined = lex_score + feat_bonus + cond_bonus

            retrieval_mode = "hybrid_bm25_tfidf"
            if lex_score <= 1e-6 and exact_hits:
                combined = feat_bonus
                retrieval_mode = "linked_features_exact_fallback"

            if combined > 0.0:
                candidates.append(
                    {
                        "id": card.id,
                        "topic": card.topic,
                        "claim_paraphrase": card.claim_paraphrase,
                        "source_title": card.source_title,
                        "source_org": card.source_org,
                        "year": card.year,
                        "url_or_doi": card.url_or_doi,
                        "citation": f"{card.source_org} ({card.year}). {card.source_title}. [{card.url_or_doi}]",
                        "evidence_level": card.evidence_level,
                        "last_checked": card.last_checked,
                        "verified_by": card.verified_by,
                        "review_status": card.review_status_label,
                        "matched_features": exact_hits,
                        "linked_features": list(card.linked_features),
                        "clinical_synonyms": list(card.clinical_synonyms),
                        "retrieval_score": round(float(combined), 4),
                        "retrieval_mode": retrieval_mode,
                    }
                )

        # Deterministic exact fallback when lexical match fails completely
        if not candidates and drivers:
            for card in self.cards:
                card_feats = {f.lower() for f in card.linked_features}
                exact_hits = sorted(driver_set.intersection(card_feats))
                if exact_hits:
                    candidates.append(
                        {
                            "id": card.id,
                            "topic": card.topic,
                            "claim_paraphrase": card.claim_paraphrase,
                            "source_title": card.source_title,
                            "source_org": card.source_org,
                            "year": card.year,
                            "url_or_doi": card.url_or_doi,
                            "citation": f"{card.source_org} ({card.year}). {card.source_title}. [{card.url_or_doi}]",
                            "evidence_level": card.evidence_level,
                            "last_checked": card.last_checked,
                            "verified_by": card.verified_by,
                            "review_status": card.review_status_label,
                            "matched_features": exact_hits,
                            "linked_features": list(card.linked_features),
                            "clinical_synonyms": list(card.clinical_synonyms),
                            "retrieval_score": round(0.30 * len(exact_hits), 4),
                            "retrieval_mode": "linked_features_exact_fallback",
                        }
                    )

        # Deterministic sort: score desc, then matched_features desc, then card id asc
        candidates.sort(
            key=lambda item: (-float(item["retrieval_score"]), -len(item["matched_features"]), item["id"])
        )
        return candidates[:top_k]


__all__ = ["FEATURE_CLINICAL_SYNONYMS", "KBEvidenceRetriever", "OfflineEvidenceRetriever"]
