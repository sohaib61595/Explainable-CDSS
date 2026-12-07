"""
§3.5 MIMIC-IV Clinical Database Demo (100 patients, ODbL 1.0) Relational-Data Adapter.
Provides:
  - Relational loading (patients, admissions, diagnoses_icd, labevents, d_labitems, optional icustays)
  - lab itemid -> {label, fluid, category, unit} dictionary
  - ICD-10 diagnosis trajectory lookup for optional multimorbidity views (Aiosa 2023)
  - Linkage helper with ED triage / edstays via subject_id / hadm_id / stay_id
  - Realistic FHIR R4 Bundle generation for interoperability tests
NOTE (§3.5): Never trains a headline predictive model (too small, 100 patients); respects ODbL non-redistribution.
"""

import os
from typing import Any, Dict, List, Optional
import pandas as pd


class MimicDemoRelationalAdapter:
    REQUIRED_TABLES = ("patients", "admissions", "diagnoses_icd", "labevents", "d_labitems")
    OPTIONAL_TABLES = ("icustays",)
    LICENSE_NOTICE = (
        "MIMIC-IV Clinical Database Demo (v2.2 / ODbL 1.0). Non-redistributable raw clinical data; "
        "used strictly for relational adapter validation, ICD-10/lab dictionary lookup, and FHIR R4 schema testing (§3.5)."
    )

    def __init__(self, mimic_dir: Optional[str] = None):
        if mimic_dir is None:
            base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
            mimic_dir = os.path.join(base_dir, "data", "raw", "mimic_demo")
        self.mimic_dir = mimic_dir
        self.tables: Dict[str, pd.DataFrame] = {}

    def _resolve_table_path(self, table_name: str) -> Optional[str]:
        for ext in (".csv", ".csv.gz"):
            candidate = os.path.join(self.mimic_dir, f"{table_name}{ext}")
            if os.path.exists(candidate):
                return candidate
        return None

    def load_tables(self) -> Dict[str, pd.DataFrame]:
        missing: List[str] = []
        resolved: Dict[str, str] = {}
        for tbl in self.REQUIRED_TABLES:
            p = self._resolve_table_path(tbl)
            if p is None:
                missing.append(f"{tbl}.csv[.gz]")
            else:
                resolved[tbl] = p
        if missing:
            raise FileNotFoundError(
                f"MIMIC-IV Demo tables missing in '{self.mimic_dir}': {missing}. "
                "Place the 100-patient ODbL demo CSVs in data/raw/mimic_demo/ to execute live linkage."
            )

        for tbl, p in resolved.items():
            self.tables[tbl] = pd.read_csv(p)
        for opt in self.OPTIONAL_TABLES:
            p = self._resolve_table_path(opt)
            if p is not None:
                self.tables[opt] = pd.read_csv(p)
        return self.tables

    def build_labitem_dictionary(self) -> Dict[int, Dict[str, Any]]:
        if "d_labitems" not in self.tables:
            self.load_tables()
        d_lab = self.tables["d_labitems"]
        labs = self.tables.get("labevents", pd.DataFrame())
        uom_map: Dict[int, str] = {}
        if not labs.empty and "itemid" in labs.columns and "valueuom" in labs.columns:
            valid_uom = labs[["itemid", "valueuom"]].dropna()
            for itemid, grp in valid_uom.groupby("itemid"):
                mode_series = grp["valueuom"].mode()
                if not mode_series.empty:
                    uom_map[int(itemid)] = str(mode_series.iloc[0])

        dictionary: Dict[int, Dict[str, Any]] = {}
        for _, row in d_lab.iterrows():
            iid = int(row["itemid"])
            dictionary[iid] = {
                "itemid": iid,
                "label": str(row.get("label", "")),
                "fluid": str(row.get("fluid", "")),
                "category": str(row.get("category", "")),
                "unit": uom_map.get(iid),
            }
        return dictionary

    def get_patient_icd10_trajectory(self, subject_id: int) -> List[Dict[str, Any]]:
        if "diagnoses_icd" not in self.tables:
            self.load_tables()
        diag = self.tables["diagnoses_icd"]
        sub = diag[diag["subject_id"] == subject_id].copy()
        if "icd_version" in sub.columns:
            sub = sub[sub["icd_version"] == 10]
        if "seq_num" in sub.columns:
            sub = sub.sort_values(["hadm_id", "seq_num"])
        return [
            {
                "hadm_id": int(r["hadm_id"]) if pd.notna(r.get("hadm_id")) else None,
                "icd_code": str(r["icd_code"]),
                "icd_version": int(r.get("icd_version", 10)),
                "seq_num": int(r.get("seq_num", 0)),
            }
            for _, r in sub.iterrows()
        ]

    def link_ed_triage(self, ed_df: pd.DataFrame) -> Dict[str, Any]:
        if "patients" not in self.tables or "admissions" not in self.tables:
            self.load_tables()
        pats = self.tables["patients"]
        adms = self.tables["admissions"]
        ed_subjects = set(pd.to_numeric(ed_df["subject_id"], errors="coerce").dropna().astype(int).tolist())
        mimic_subjects = set(pd.to_numeric(pats["subject_id"], errors="coerce").dropna().astype(int).tolist())
        matched = sorted(ed_subjects.intersection(mimic_subjects))
        return {
            "ed_unique_subjects": len(ed_subjects),
            "mimic_demo_subjects": len(mimic_subjects),
            "matched_subjects_count": len(matched),
            "admissions_linked_rows": int(adms["subject_id"].isin(matched).sum()),
        }

    def export_patient_fhir_r4_bundle(self, subject_id: int, max_labs: int = 10) -> Dict[str, Any]:
        if "patients" not in self.tables:
            self.load_tables()
        pats = self.tables["patients"]
        row = pats[pats["subject_id"] == subject_id]
        if row.empty:
            raise ValueError(f"subject_id {subject_id} not found in MIMIC demo patients table.")
        p_rec = row.iloc[0]
        lab_dict = self.build_labitem_dictionary()
        dx_list = self.get_patient_icd10_trajectory(subject_id)

        entries: List[Dict[str, Any]] = [
            {
                "resource": {
                    "resourceType": "Patient",
                    "id": str(subject_id),
                    "gender": "female" if str(p_rec.get("gender", "")).upper() == "F" else "male",
                    "extension": [
                        {
                            "url": "urn:cdss:anchor-age",
                            "valueInteger": int(p_rec["anchor_age"]) if pd.notna(p_rec.get("anchor_age")) else None,
                        }
                    ],
                }
            }
        ]

        for idx, dx in enumerate(dx_list):
            entries.append({
                "resource": {
                    "resourceType": "Condition",
                    "id": f"cond-{subject_id}-{idx}",
                    "subject": {"reference": f"Patient/{subject_id}"},
                    "code": {
                        "coding": [
                            {
                                "system": "http://hl7.org/fhir/sid/icd-10-cm",
                                "code": dx["icd_code"],
                            }
                        ]
                    },
                }
            })

        labs = self.tables["labevents"]
        sub_labs = labs[labs["subject_id"] == subject_id].head(max_labs)
        for idx, (_, lrow) in enumerate(sub_labs.iterrows()):
            iid = int(lrow["itemid"])
            lmeta = lab_dict.get(iid, {"label": f"itemid-{iid}", "unit": None})
            entries.append({
                "resource": {
                    "resourceType": "Observation",
                    "id": f"obs-{subject_id}-{idx}",
                    "status": "final",
                    "subject": {"reference": f"Patient/{subject_id}"},
                    "code": {"text": lmeta["label"], "coding": [{"code": str(iid), "display": lmeta["label"]}]},
                    "valueQuantity": {
                        "value": float(lrow["valuenum"]) if pd.notna(lrow.get("valuenum")) else None,
                        "unit": str(lrow["valueuom"]) if pd.notna(lrow.get("valueuom")) else lmeta.get("unit"),
                    },
                }
            })

        return {
            "resourceType": "Bundle",
            "type": "collection",
            "meta": {"tag": [{"system": "urn:cdss:research", "code": "NOT-A-MEDICAL-DEVICE"}]},
            "entry": entries,
        }
