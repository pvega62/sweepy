"""Tests for the encrypted search-key store."""

import sys

import pytest

import engine.secrets as secrets


@pytest.fixture(autouse=True)
def _isolated_store(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setenv("HOME", str(tmp_path))
    for name in secrets.ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    yield tmp_path


@pytest.mark.skipif(not sys.platform.startswith("win"), reason="DPAPI is Windows-only")
def test_dpapi_ciphertext_contains_no_plaintext(tmp_path):
    key = "BSA_test_key_123456789a91f"

    backend = secrets.store_secret(key)

    assert backend == "Windows DPAPI"
    blob = secrets.ciphertext_path().read_bytes()
    assert key.encode() not in blob
    assert len(blob) > len(key)


@pytest.mark.skipif(not sys.platform.startswith("win"), reason="DPAPI is Windows-only")
def test_dpapi_round_trip():
    key = "BSA_round_trip_key_abcdef"

    secrets.store_secret(key)

    assert secrets.load_secret() == key


@pytest.mark.skipif(not sys.platform.startswith("win"), reason="DPAPI is Windows-only")
def test_forget_removes_the_stored_key():
    secrets.store_secret("BSA_to_be_forgotten_1234")

    assert secrets.forget_secret() is True
    assert secrets.load_secret() is None


def test_environment_wins_and_nothing_is_stored(monkeypatch):
    monkeypatch.setenv("SWEEPY_BRAVE_KEY", "BSA_from_environment_9999")

    assert secrets.load_secret() == "BSA_from_environment_9999"
    assert not secrets.ciphertext_path().exists()
    assert secrets.configured()["source"] == "environment"


def test_mask_shows_only_the_last_four():
    assert secrets.mask("BSA_abcdefghijkl1234") == "••••1234"
    assert secrets.mask("short") == "••••"
    assert secrets.mask(None) == "(not set)"


def test_masked_never_contains_the_key():
    key = "BSA_super_secret_value_5678"
    assert key not in secrets.mask(key)


def test_store_refuses_an_empty_key():
    with pytest.raises(ValueError):
        secrets.store_secret("   ")


def test_configured_reports_state_without_a_key():
    state = secrets.configured()

    assert state["configured"] is False
    assert state["source"] == "none"
    assert state["masked"] == "(not set)"


def test_no_plaintext_fallback_on_a_linux_without_secret_tool(monkeypatch):
    # A missing OS store must raise and name the env vars, never write a file.
    monkeypatch.setattr(secrets.sys, "platform", "linux")
    monkeypatch.setattr(secrets.shutil, "which", lambda name: None)

    with pytest.raises(secrets.SecretStoreUnavailable) as excinfo:
        secrets.store_secret("BSA_no_store_here")

    assert "SWEEPY_BRAVE_KEY" in str(excinfo.value)
    assert not secrets.ciphertext_path().exists()
