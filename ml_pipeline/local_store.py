"""
Local Offline Persistence Store for CarePath CDSS Research Prototype.
Stores:
  1. Clinician accounts (data/interim/clinicians_store.json) using salted stdlib scrypt hashes.
  2. Patient registry (data/interim/patients_store.json) seeded with 3 illustrative simulation presets.

NOTE: Local offline research prototype persistence only — NOT a production hospital IAM or EHR database.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


def _get_store_dir() -> Path:
    # Hosted deployments point CDSS_DATA_DIR at a persistent volume
    # (e.g. /data on Railway/Render); local runs keep data/interim.
    env_dir = os.environ.get("CDSS_DATA_DIR", "").strip()
    if env_dir:
        store_dir = Path(env_dir)
    elif getattr(sys, "frozen", False):
        root = Path(os.path.dirname(os.path.abspath(sys.executable)))
        store_dir = root / "data" / "interim"
    else:
        root = Path(__file__).resolve().parents[1]
        store_dir = root / "data" / "interim"
    store_dir.mkdir(parents=True, exist_ok=True)
    return store_dir


CLINICIANS_FILE = _get_store_dir() / "clinicians_store.json"
PATIENTS_FILE = _get_store_dir() / "patients_store.json"

DEFAULT_SEED_PATIENTS: List[Dict[str, Any]] = [
    {
        "id": "SIM-BHU-001",
        "name": "Preset A: Cardiometabolic Profile",
        "nameUrdu": "نمونہ مریض الف",
        "sex": "Male",
        "age": 58,
        "dob": "1968-01-01",
        "cnic": "00000-0000001-0",
        "tehsil": "Primary Care Simulation Unit A",
        "phone": "N/A (Simulation)",
        "kinPhone": "N/A",
        "category": "cardiac",
        "statusBadge": "Simulation Intake Pending",
        "statusType": "error",
        "arrived": "Queue #1",
        "tags": ["ILLUSTRATIVE SIMULATION", "LVEF: 35%", "HbA1c: 8.4%"],
        "weight": 74,
        "height": 170,
        "sys": 142,
        "dia": 88,
        "hr": 84,
        "spo2": 97,
        "rr": 18,
        "temp": 98.4,
        "creatinine": 1.8,
        "lvef": 35,
        "fbg": 154,
        "hba1c": 8.4,
        "uacr": 180,
        "na": 136,
        "k": 4.4,
        "platelets": 240,
        "dyspnea": True,
        "edema": True,
        "fatigue": True,
        "polyuria": True,
        "chestTightness": False,
    },
    {
        "id": "SIM-BHU-002",
        "name": "Preset B: Glycemic & Renal Profile",
        "nameUrdu": "نمونہ مریض ب",
        "sex": "Female",
        "age": 52,
        "dob": "1974-01-01",
        "cnic": "00000-0000002-0",
        "tehsil": "Primary Care Simulation Unit B",
        "phone": "N/A (Simulation)",
        "kinPhone": "N/A",
        "category": "recent",
        "statusBadge": "Evaluation Ready",
        "statusType": "success",
        "arrived": "Queue #2",
        "tags": ["ILLUSTRATIVE SIMULATION", "Creatinine: 2.1", "HbA1c: 9.1%"],
        "weight": 68,
        "height": 158,
        "sys": 138,
        "dia": 86,
        "hr": 78,
        "spo2": 98,
        "rr": 16,
        "temp": 98.2,
        "creatinine": 2.1,
        "lvef": 55,
        "fbg": 168,
        "hba1c": 9.1,
        "uacr": 320,
        "na": 138,
        "k": 4.7,
        "platelets": 210,
        "dyspnea": False,
        "edema": False,
        "fatigue": True,
        "polyuria": True,
        "chestTightness": False,
    },
    {
        "id": "SIM-BHU-003",
        "name": "Preset C: Acute Triage Chest Complaint",
        "nameUrdu": "نمونہ مریض ج",
        "sex": "Male",
        "age": 39,
        "dob": "1987-01-01",
        "cnic": "00000-0000003-0",
        "tehsil": "Primary Care Simulation Unit C",
        "phone": "N/A (Simulation)",
        "kinPhone": "N/A",
        "category": "cardiac",
        "statusBadge": "Simulation Intake Pending",
        "statusType": "error",
        "arrived": "Queue #3",
        "tags": ["ILLUSTRATIVE SIMULATION", "BP 152/94", "Chest Discomfort"],
        "weight": 82,
        "height": 176,
        "sys": 152,
        "dia": 94,
        "hr": 108,
        "spo2": 93,
        "rr": 24,
        "temp": 99.1,
        "creatinine": 1.1,
        "lvef": 52,
        "fbg": 118,
        "hba1c": 5.8,
        "uacr": 22,
        "na": 139,
        "k": 4.2,
        "platelets": 255,
        "dyspnea": True,
        "edema": False,
        "fatigue": False,
        "polyuria": False,
        "chestTightness": True,
    },
]


def _hash_password(password: str, salt_hex: Optional[str] = None) -> tuple[str, str]:
    salt = bytes.fromhex(salt_hex) if salt_hex else os.urandom(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return salt.hex(), dk.hex()


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _atomic_write_json(path: Path, data: Any) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


MIN_PASSWORD_LENGTH = 10
VALID_ROLES = {"clinician", "admin"}


def _public_clinician(rec: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": rec["id"],
        "name": rec["name"],
        "unit": rec.get("unit", "Primary Care Unit"),
        "role": rec.get("role", "clinician"),
        "created_at": rec.get("created_at", ""),
        "active": bool(rec.get("active", True)),
    }


def _seed_accounts_from_env() -> List[Dict[str, Any]]:
    """Seed first-run accounts ONLY from environment variables.

    No default/hardcoded credentials exist. Set CDSS_ADMIN_PASSWORD (and
    optionally CDSS_CLINICIAN_PASSWORD) before first launch; IDs default to
    admin@carepath.local / clinician@carepath.local and can be overridden
    with CDSS_ADMIN_ID / CDSS_CLINICIAN_ID.
    """
    seeded: List[Dict[str, Any]] = []
    specs = [
        ("CDSS_ADMIN_ID", "admin@carepath.local", "System Administrator", "CDSS_ADMIN_PASSWORD", "admin"),
        ("CDSS_CLINICIAN_ID", "clinician@carepath.local", "Clinician", "CDSS_CLINICIAN_PASSWORD", "clinician"),
    ]
    for id_env, default_id, name, pw_env, role in specs:
        password = os.environ.get(pw_env, "")
        if not password:
            continue
        if len(password) < MIN_PASSWORD_LENGTH:
            raise ValueError(f"{pw_env} must be at least {MIN_PASSWORD_LENGTH} characters")
        salt_hex, pw_hash = _hash_password(password)
        seeded.append({
            "id": os.environ.get(id_env, default_id).strip().lower(),
            "name": name,
            "unit": "Primary Care Unit",
            "role": role,
            "salt": salt_hex,
            "password_hash": pw_hash,
            "created_at": _utc_now(),
            "active": True,
        })
    return seeded


_SEED_SYNC_DONE = False


def _sync_seed_passwords_from_env(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Keep seeded admin/clinician passwords in sync with env vars.

    Hosted deploys (Railway/Render) manage CDSS_ADMIN_PASSWORD /
    CDSS_CLINICIAN_PASSWORD as platform variables; rotating them there must
    rotate the seeded accounts too, otherwise a persistent volume keeps the
    first-seeded password forever with no reset path. Only the two seeded
    IDs are touched; admin-created clinicians are preserved. Env values
    shorter than MIN_PASSWORD_LENGTH are ignored here (seeding still raises
    on first run) so a misconfigured variable cannot lock out or weaken
    existing accounts.
    """
    specs = [
        ("CDSS_ADMIN_ID", "admin@carepath.local", "System Administrator", "CDSS_ADMIN_PASSWORD", "admin"),
        ("CDSS_CLINICIAN_ID", "clinician@carepath.local", "Clinician", "CDSS_CLINICIAN_PASSWORD", "clinician"),
    ]
    global _SEED_SYNC_DONE
    if _SEED_SYNC_DONE:
        return records
    _SEED_SYNC_DONE = True
    changed = False
    for id_env, default_id, name, pw_env, role in specs:
        password = os.environ.get(pw_env, "")
        if len(password) < MIN_PASSWORD_LENGTH:
            continue
        cid = os.environ.get(id_env, default_id).strip().lower()
        rec = next((r for r in records if r.get("id", "").lower() == cid), None)
        if rec is None:
            salt_hex, pw_hash = _hash_password(password)
            records.append({
                "id": cid,
                "name": name,
                "unit": "Primary Care Unit",
                "role": role,
                "salt": salt_hex,
                "password_hash": pw_hash,
                "created_at": _utc_now(),
                "active": True,
            })
            changed = True
            continue
        _, check_hash = _hash_password(password, salt_hex=rec["salt"])
        if not hmac.compare_digest(check_hash, rec["password_hash"]):
            rec["salt"], rec["password_hash"] = _hash_password(password)
            rec["role"] = role
            rec["active"] = True
            changed = True
    if changed:
        _atomic_write_json(CLINICIANS_FILE, records)
    return records


def _load_clinicians_raw() -> List[Dict[str, Any]]:
    if not CLINICIANS_FILE.exists():
        seeded = _seed_accounts_from_env()
        _atomic_write_json(CLINICIANS_FILE, seeded)
        return seeded
    try:
        data = json.loads(CLINICIANS_FILE.read_text(encoding="utf-8"))
        records = data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []
    return _sync_seed_passwords_from_env(records)


def list_clinicians() -> List[Dict[str, Any]]:
    return [_public_clinician(c) for c in _load_clinicians_raw()]


def add_clinician(clinician_id: str, name: str, unit: str, password: str, role: str = "clinician") -> Dict[str, Any]:
    cid = clinician_id.strip().lower()
    if not cid:
        raise ValueError("Clinician ID / email is required.")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
    if role not in VALID_ROLES:
        raise ValueError(f"Role must be one of {sorted(VALID_ROLES)}.")
    records = _load_clinicians_raw()
    if any(r["id"].lower() == cid for r in records):
        raise ValueError(f"Clinician ID '{cid}' already exists.")
    salt_hex, pw_hash = _hash_password(password)
    new_rec = {
        "id": cid,
        "name": name.strip() or cid,
        "unit": unit.strip() or "Primary Care Unit",
        "role": role,
        "salt": salt_hex,
        "password_hash": pw_hash,
        "created_at": _utc_now(),
        "active": True,
    }
    records.append(new_rec)
    _atomic_write_json(CLINICIANS_FILE, records)
    return _public_clinician(new_rec)


def remove_clinician(clinician_id: str) -> Dict[str, Any]:
    cid = clinician_id.strip().lower()
    records = _load_clinicians_raw()
    remaining = [r for r in records if r["id"].lower() != cid]
    if len(remaining) == len(records):
        raise KeyError(f"Clinician '{clinician_id}' not found.")
    _atomic_write_json(CLINICIANS_FILE, remaining)
    return {"removed": cid, "remaining_count": len(remaining)}


def authenticate_clinician(clinician_id: str, password: str) -> Optional[Dict[str, Any]]:
    cid = clinician_id.strip().lower()
    if not cid or not password:
        return None
    for rec in _load_clinicians_raw():
        if rec["id"].lower() == cid and rec.get("active", True):
            _, check_hash = _hash_password(password, salt_hex=rec["salt"])
            if hmac.compare_digest(check_hash, rec["password_hash"]):
                return _public_clinician(rec)
            return None
    # Spend comparable scrypt time for unknown IDs to blunt user enumeration.
    _hash_password(password, salt_hex="00" * 16)
    return None


def _load_patients_raw() -> List[Dict[str, Any]]:
    if not PATIENTS_FILE.exists():
        _atomic_write_json(PATIENTS_FILE, DEFAULT_SEED_PATIENTS)
        return list(DEFAULT_SEED_PATIENTS)
    try:
        data = json.loads(PATIENTS_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def list_patients() -> List[Dict[str, Any]]:
    return _load_patients_raw()


def upsert_patient(patient: Dict[str, Any]) -> Dict[str, Any]:
    pid = str(patient.get("id") or "").strip()
    if not pid:
        raise ValueError("Patient ID is required.")
    records = _load_patients_raw()
    updated = False
    for idx, rec in enumerate(records):
        if rec.get("id") == pid:
            merged = dict(rec)
            merged.update(patient)
            records[idx] = merged
            updated = True
            saved = merged
            break
    if not updated:
        saved = dict(patient)
        records.insert(0, saved)
    _atomic_write_json(PATIENTS_FILE, records)
    return saved


def delete_patient(patient_id: str) -> Dict[str, Any]:
    records = _load_patients_raw()
    remaining = [r for r in records if r.get("id") != patient_id]
    if len(remaining) == len(records):
        raise KeyError(f"Patient '{patient_id}' not found.")
    _atomic_write_json(PATIENTS_FILE, remaining)
    return {"removed": patient_id, "remaining_count": len(remaining)}


def _num_stats(vals: List[float]) -> Dict[str, Optional[float]]:
    if not vals:
        return {"mean": None, "min": None, "max": None, "count": 0}
    return {
        "mean": round(sum(vals) / len(vals), 2),
        "min": round(min(vals), 2),
        "max": round(max(vals), 2),
        "count": len(vals),
    }


def _extract_nums(patients: List[Dict[str, Any]], key: str) -> List[float]:
    out = []
    for p in patients:
        v = p.get(key)
        if v is None or v == "":
            continue
        try:
            out.append(float(v))
        except (TypeError, ValueError):
            continue
    return out


def _float_val(val: Any) -> Optional[float]:
    if val is None or val == "":
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def compute_patient_analytics(patients: List[Dict[str, Any]]) -> Dict[str, Any]:
    n = len(patients)
    sex_counts: Dict[str, int] = {}
    unit_counts: Dict[str, int] = {}
    status_counts: Dict[str, int] = {}
    for p in patients:
        sx = str(p.get("sex") or "Unspecified")
        sex_counts[sx] = sex_counts.get(sx, 0) + 1
        unit = str(p.get("tehsil") or "Unspecified Unit")
        unit_counts[unit] = unit_counts.get(unit, 0) + 1
        st = str(p.get("statusBadge") or "Unknown")
        status_counts[st] = status_counts.get(st, 0) + 1

    numeric_keys = [
        "age", "weight", "height", "sys", "dia", "hr", "spo2", "rr", "temp",
        "creatinine", "lvef", "fbg", "hba1c", "uacr", "na", "k", "platelets",
    ]
    feature_stats = {k: _num_stats(_extract_nums(patients, k)) for k in numeric_keys}

    symptom_keys = ["dyspnea", "edema", "fatigue", "polyuria", "chestTightness"]
    symptom_counts = {
        k: sum(1 for p in patients if bool(p.get(k))) for k in symptom_keys
    }

    clinical_flags = {
        "hypertension_bp_ge_140_90": sum(
            1
            for p in patients
            if (_float_val(p.get("sys")) or 0) >= 140 or (_float_val(p.get("dia")) or 0) >= 90
        ),
        "hypoxia_spo2_lt_94": sum(
            1 for p in patients if (v := _float_val(p.get("spo2"))) is not None and v < 94
        ),
        "tachycardia_hr_gt_100": sum(
            1 for p in patients if (_float_val(p.get("hr")) or 0) > 100
        ),
        "fever_temp_ge_100_4f": sum(
            1 for p in patients if (_float_val(p.get("temp")) or 0) >= 100.4
        ),
        "elevated_creatinine_gt_1_3": sum(
            1 for p in patients if (_float_val(p.get("creatinine")) or 0) > 1.3
        ),
        "reduced_lvef_lt_40": sum(
            1 for p in patients if (v := _float_val(p.get("lvef"))) is not None and v < 40
        ),
        "elevated_hba1c_ge_6_5": sum(
            1 for p in patients if (_float_val(p.get("hba1c")) or 0) >= 6.5
        ),
        "elevated_fbg_ge_126": sum(
            1 for p in patients if (_float_val(p.get("fbg")) or 0) >= 126
        ),
        "albuminuria_uacr_ge_30": sum(
            1 for p in patients if (_float_val(p.get("uacr")) or 0) >= 30
        ),
    }

    return {
        "total_patients": n,
        "sex_counts": sex_counts,
        "unit_counts": unit_counts,
        "status_counts": status_counts,
        "feature_stats": feature_stats,
        "symptom_counts": symptom_counts,
        "clinical_flags": clinical_flags,
        "generated_at_utc": _utc_now(),
    }
