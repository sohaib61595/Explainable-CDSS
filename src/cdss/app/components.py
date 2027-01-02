"""Schema-driven UI metadata, accessibility helpers, colour-blind bands & i18n loader (`cdss.app.components`).

Purpose:
    Provides bilingual EN/Urdu (with RTL notice) localization loading, colour-blind-safe Okabe-Ito
    risk band formatting (paired with non-colour symbols/text), cohort training population strings,
    and canonical schema-derived intake definitions shared across Streamlit & FastAPI UIs.
Why:
    Keeps UI controls schema-driven (§2.2), accessible without relying on colour alone (P11), and
    discloses training cohorts honestly (`D-004`, `§3`).
"""

from pathlib import Path
from typing import Any, Dict, List

from cdss.config import get_canonical_schema, load_yaml_config

I18N_DIR: Path = Path(__file__).resolve().parent / "i18n"

# Okabe-Ito colour-blind-safe palette + explicit shape/text markers (never colour alone)
COLORBLIND_BAND_STYLES: Dict[str, Dict[str, str]] = {
    "low": {
        "hex": "#009E73",
        "symbol": "[OK / LOW]",
        "badge": "LOW RISK (<25%)",
    },
    "moderate": {
        "hex": "#E69F00",
        "symbol": "[MOD / WATCH]",
        "badge": "MODERATE RISK (25–49%)",
    },
    "high": {
        "hex": "#D55E00",
        "symbol": "[HIGH / REVIEW]",
        "badge": "HIGH RISK (50–69%)",
    },
    "critical": {
        "hex": "#CC79A7",
        "symbol": "[CRIT / URGENT]",
        "badge": "CRITICAL RISK (>=70%)",
    },
}

COHORT_TRAINING_POPULATIONS: Dict[str, str] = {
    "pakistan_heart_failure": "Trained on 299 patients, Faisalabad, Pakistan (2015)",
    "heart_failure": "Trained on 299 patients, Faisalabad, Pakistan (2015)",
    "early_stage_diabetes": "Trained on 520 patients, Sylhet, Bangladesh (Regional proxy; 61.5% hospital sample)",
    "diabetes_early": "Trained on 520 patients, Sylhet, Bangladesh (Regional proxy; 61.5% hospital sample)",
    "chronic_kidney_disease": "Trained on 400 patients, Apollo Hospitals, Tamil Nadu, India (2015)",
    "ckd": "Trained on 400 patients, Apollo Hospitals, Tamil Nadu, India (2015)",
    "triage_acuity": "Trained on 270,814 complete-vitals adult ED visits, Yale-New Haven Health System, USA (Hong et al., 2018, CC BY 4.0)",
    "ed_triage": "Trained on 270,814 complete-vitals adult ED visits, Yale-New Haven Health System, USA (Hong et al., 2018, CC BY 4.0)",
}


def load_i18n_bundle(lang: str = "en") -> Dict[str, Any]:
    """Load localization YAML dictionary (`en` or `ur`) safely."""
    code = lang.strip().lower()
    if code not in {"en", "ur"}:
        raise ValueError(f"Unsupported i18n language code: {lang}")
    return load_yaml_config(I18N_DIR / f"{code}.yaml")


def get_accessible_band_info(prob_pct: float) -> Dict[str, str]:
    """Return colour-blind-safe hex, non-colour text symbol, and band key for a 0–100 probability."""
    p = float(prob_pct) / 100.0 if float(prob_pct) > 1.0 else float(prob_pct)
    if p >= 0.70:
        key = "critical"
    elif p >= 0.50:
        key = "high"
    elif p >= 0.25:
        key = "moderate"
    else:
        key = "low"
    info = dict(COLORBLIND_BAND_STYLES[key])
    info["key"] = key
    return info


def get_schema_driven_intake_fields() -> List[Dict[str, Any]]:
    """Build ordered shared patient-context input specifications backed by `canonical_schema.yaml`."""
    schema_concepts = get_canonical_schema().get("concepts", {})

    def _rng(concept_key: str, default_lo: float, default_hi: float) -> tuple[float, float]:
        c = schema_concepts.get(concept_key, {})
        vr = c.get("valid_range", [default_lo, default_hi])
        return float(vr[0]), float(vr[1])

    specs: List[Dict[str, Any]] = [
        {
            "key": "age",
            "label_en": "Age",
            "label_ur": "عمر",
            "unit": "years",
            "dtype": "float",
            "range": _rng("age", 1.0, 120.0),
            "default": 58.0,
            "group": "Demographics & Vitals",
        },
        {
            "key": "sex",
            "label_en": "Biological Sex",
            "label_ur": "جنس",
            "unit": "class",
            "dtype": "select",
            "options": ["Male", "Female"],
            "default": "Male",
            "group": "Demographics & Vitals",
        },
        {
            "key": "sys",
            "label_en": "Systolic BP",
            "label_ur": "اوپری بلڈ پریشر",
            "unit": "mmHg",
            "dtype": "float",
            "range": _rng("systolic_bp", 40.0, 260.0),
            "default": 142.0,
            "group": "Demographics & Vitals",
        },
        {
            "key": "dia",
            "label_en": "Diastolic BP",
            "label_ur": "نچلا بلڈ پریشر",
            "unit": "mmHg",
            "dtype": "float",
            "range": _rng("diastolic_bp", 20.0, 160.0),
            "default": 88.0,
            "group": "Demographics & Vitals",
        },
        {
            "key": "hr",
            "label_en": "Heart Rate",
            "label_ur": "دل کی دھڑکن",
            "unit": "bpm",
            "dtype": "float",
            "range": _rng("heart_rate", 20.0, 240.0),
            "default": 84.0,
            "group": "Demographics & Vitals",
        },
        {
            "key": "spo2",
            "label_en": "Oxygen Saturation (SpO2)",
            "label_ur": "آکسیجن کی سطح",
            "unit": "%",
            "dtype": "float",
            "range": _rng("o2_saturation", 40.0, 100.0),
            "default": 97.0,
            "group": "Demographics & Vitals",
        },
        {
            "key": "rr",
            "label_en": "Respiratory Rate",
            "label_ur": "سانس کی رفتار",
            "unit": "breaths/min",
            "dtype": "float",
            "range": _rng("respiratory_rate", 4.0, 60.0),
            "default": 18.0,
            "group": "Demographics & Vitals",
        },
        {
            "key": "temp",
            "label_en": "Body Temperature",
            "label_ur": "جسمانی درجہ حرارت",
            "unit": "°F",
            "dtype": "float",
            "range": (85.0, 112.0),
            "default": 98.4,
            "group": "Demographics & Vitals",
        },
        {
            "key": "creatinine",
            "label_en": "Serum Creatinine",
            "label_ur": "سیرم کریٹینائن",
            "unit": "mg/dL",
            "dtype": "float",
            "range": (0.1, 45.0),
            "default": 1.8,
            "group": "Laboratory & Echo",
        },
        {
            "key": "lvef",
            "label_en": "Echo LVEF",
            "label_ur": "ایل وی ای ایف",
            "unit": "%",
            "dtype": "float",
            "range": (5.0, 85.0),
            "default": 35.0,
            "group": "Laboratory & Echo",
        },
        {
            "key": "fbg",
            "label_en": "Fasting Blood Glucose",
            "label_ur": "نہار منہ شوگر",
            "unit": "mg/dL",
            "dtype": "float",
            "range": (20.0, 900.0),
            "default": 154.0,
            "group": "Laboratory & Echo",
        },
        {
            "key": "hba1c",
            "label_en": "HbA1c",
            "label_ur": "ایچ بی اے ون سی",
            "unit": "%",
            "dtype": "float",
            "range": (3.0, 20.0),
            "default": 8.4,
            "group": "Laboratory & Echo",
        },
        {
            "key": "uacr",
            "label_en": "Urine Albumin/Creatinine (uACR)",
            "label_ur": "پیشاب میں پروٹین",
            "unit": "mg/g",
            "dtype": "float",
            "range": (0.0, 5000.0),
            "default": 180.0,
            "group": "Laboratory & Echo",
        },
        {
            "key": "na",
            "label_en": "Serum Sodium",
            "label_ur": "سوڈیم",
            "unit": "mEq/L",
            "dtype": "float",
            "range": (90.0, 180.0),
            "default": 136.0,
            "group": "Laboratory & Echo",
        },
        {
            "key": "k",
            "label_en": "Serum Potassium",
            "label_ur": "پوٹاشیم",
            "unit": "mEq/L",
            "dtype": "float",
            "range": (1.5, 10.0),
            "default": 4.4,
            "group": "Laboratory & Echo",
        },
        {
            "key": "platelets",
            "label_en": "Platelets",
            "label_ur": "پلیٹ لیٹس",
            "unit": "k/uL",
            "dtype": "float",
            "range": (5.0, 1500.0),
            "default": 240.0,
            "group": "Laboratory & Echo",
        },
        {
            "key": "dyspnea",
            "label_en": "Dyspnea (Shortness of Breath)",
            "label_ur": "سانس پھولنا",
            "unit": "bool",
            "dtype": "bool",
            "default": True,
            "group": "Symptoms",
        },
        {
            "key": "edema",
            "label_en": "Pedal Edema",
            "label_ur": "سوجن",
            "unit": "bool",
            "dtype": "bool",
            "default": True,
            "group": "Symptoms",
        },
        {
            "key": "fatigue",
            "label_en": "Persistent Fatigue",
            "label_ur": "تھکاوٹ",
            "unit": "bool",
            "dtype": "bool",
            "default": True,
            "group": "Symptoms",
        },
        {
            "key": "polyuria",
            "label_en": "Polyuria (Frequent Urination)",
            "label_ur": "بار بار پیشاب آنا",
            "unit": "bool",
            "dtype": "bool",
            "default": True,
            "group": "Symptoms",
        },
        {
            "key": "chestTightness",
            "label_en": "Chest Discomfort / Tightness",
            "label_ur": "سینے میں دباؤ",
            "unit": "bool",
            "dtype": "bool",
            "default": False,
            "group": "Symptoms",
        },
        {
            "key": "smoking",
            "label_en": "Active Smoking",
            "label_ur": "تمباکو نوشی",
            "unit": "bool",
            "dtype": "bool",
            "default": False,
            "group": "Symptoms",
        },
    ]
    return specs


__all__ = [
    "COHORT_TRAINING_POPULATIONS",
    "COLORBLIND_BAND_STYLES",
    "I18N_DIR",
    "get_accessible_band_info",
    "get_schema_driven_intake_fields",
    "load_i18n_bundle",
]
