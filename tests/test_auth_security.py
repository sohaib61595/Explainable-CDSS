"""Security regression tests: no default credentials, roles, password policy."""

import pytest

import ml_pipeline.local_store as store


@pytest.fixture()
def isolated_store(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "CLINICIANS_FILE", tmp_path / "clinicians_store.json")
    monkeypatch.delenv("CDSS_ADMIN_PASSWORD", raising=False)
    monkeypatch.delenv("CDSS_CLINICIAN_PASSWORD", raising=False)
    return tmp_path


def test_no_default_account_is_seeded(isolated_store):
    assert store.list_clinicians() == []
    assert store.authenticate_clinician("clinician@carepath.local", "anything-long-enough") is None


def test_first_run_accounts_come_from_env(isolated_store, monkeypatch):
    monkeypatch.setenv("CDSS_ADMIN_PASSWORD", "admin-pass-12345")
    monkeypatch.setenv("CDSS_CLINICIAN_PASSWORD", "clinician-pass-123")
    accounts = {a["id"]: a for a in store.list_clinicians()}
    assert accounts["admin@carepath.local"]["role"] == "admin"
    assert accounts["clinician@carepath.local"]["role"] == "clinician"
    user = store.authenticate_clinician("admin@carepath.local", "admin-pass-12345")
    assert user["role"] == "admin"
    assert "password_hash" not in user and "salt" not in user


def test_weak_env_password_is_rejected(isolated_store, monkeypatch):
    monkeypatch.setenv("CDSS_ADMIN_PASSWORD", "short")
    with pytest.raises(ValueError):
        store.list_clinicians()


def test_password_policy_and_role_validation(isolated_store):
    with pytest.raises(ValueError):
        store.add_clinician("a@b.local", "A", "Unit", "short")
    with pytest.raises(ValueError):
        store.add_clinician("a@b.local", "A", "Unit", "long-enough-password", role="superuser")
    created = store.add_clinician("a@b.local", "A", "Unit", "long-enough-password", role="admin")
    assert created["role"] == "admin"
    assert store.authenticate_clinician("a@b.local", "wrong-password-123") is None
