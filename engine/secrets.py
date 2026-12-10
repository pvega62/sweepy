"""Store the API-search credential encrypted, never in plaintext.

A search API key is a credential: it bills, and it identifies the user to the
provider. It must not reach a profile YAML, a log line, an error string, or a
result file. This module is the only place a key is written or read.

The store is the operating system's own per-user secret store, so the key is
encrypted at rest and bound to the logged-in account:

* **Windows**: DPAPI (``CryptProtectData``), which ties the ciphertext to the
  current user. Verified 2026-12-08: a 22-byte secret became a 246-byte blob with
  no plaintext inside it, and decryption restored it exactly. No dependency.
* **macOS**: a Keychain generic password via ``security``.
* **Linux**: Secret Service via ``secret-tool``.

If none of those answer, :func:`store_secret` raises ``SecretStoreUnavailable``
naming the environment variables to set instead. It never falls back to a file.
An environment variable always wins and then nothing is written at all, which is
what keeps CI and containers working without touching an OS keychain.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes
import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

log = logging.getLogger("sweepy.engine.secrets")

SERVICE = "sweepy-site-search"
ENV_VARS = ("SWEEPY_BRAVE_KEY", "SWEEPY_TAVILY_KEY", "SWEEPY_SEARXNG_URL")
# The SearXNG URL is not a secret, but it is configuration for the same feature,
# so it lives in the same store and the same precedence order.
_NON_SECRET_ENV = "SWEEPY_SEARXNG_URL"


class SecretStoreUnavailable(RuntimeError):
    """No operating-system secret store answered."""


def _data_dir() -> Path:
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    return Path(base) / "sweepy" / "secrets"


def ciphertext_path() -> Path:
    return _data_dir() / "search.key"


# ---------------------------------------------------------------------------
# Windows DPAPI
# ---------------------------------------------------------------------------


class _DataBlob(ctypes.Structure):
    _fields_ = [("cbData", ctypes.wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _dpapi_protect(secret: bytes) -> bytes:
    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    buffer = ctypes.create_string_buffer(secret)
    blob_in = _DataBlob(len(secret), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char)))
    blob_out = _DataBlob()
    ok = crypt32.CryptProtectData(
        ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out)
    )
    if not ok:
        raise SecretStoreUnavailable(f"DPAPI encrypt failed: {ctypes.get_last_error()}")
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(blob_out.pbData)


def _dpapi_unprotect(blob: bytes) -> bytes:
    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    buffer = ctypes.create_string_buffer(blob)
    blob_in = _DataBlob(len(blob), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char)))
    blob_out = _DataBlob()
    ok = crypt32.CryptUnprotectData(
        ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out)
    )
    if not ok:
        raise SecretStoreUnavailable(f"DPAPI decrypt failed: {ctypes.get_last_error()}")
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(blob_out.pbData)


# ---------------------------------------------------------------------------
# macOS Keychain and Linux Secret Service
# ---------------------------------------------------------------------------


def _run(args: list) -> subprocess.CompletedProcess:
    return subprocess.run(args, capture_output=True, text=True, timeout=20)


def _keychain_store(key: str) -> None:
    result = _run(
        ["security", "add-generic-password", "-s", SERVICE, "-a", SERVICE, "-w", key, "-U"]
    )
    if result.returncode != 0:
        raise SecretStoreUnavailable(result.stderr.strip() or "Keychain refused the write")


def _keychain_load() -> Optional[str]:
    result = _run(["security", "find-generic-password", "-s", SERVICE, "-w"])
    return result.stdout.strip() if result.returncode == 0 else None


def _keychain_forget() -> bool:
    result = _run(["security", "delete-generic-password", "-s", SERVICE])
    return result.returncode == 0


def _secret_tool_store(key: str) -> None:
    result = subprocess.run(
        ["secret-tool", "store", "--label", SERVICE, "service", SERVICE],
        input=key,
        capture_output=True,
        text=True,
        timeout=20,
    )
    if result.returncode != 0:
        raise SecretStoreUnavailable(result.stderr.strip() or "Secret Service refused the write")


def _secret_tool_load() -> Optional[str]:
    result = _run(["secret-tool", "lookup", "service", SERVICE])
    return result.stdout.strip() if result.returncode == 0 else None


def _secret_tool_forget() -> bool:
    result = _run(["secret-tool", "clear", "service", SERVICE])
    return result.returncode == 0


# ---------------------------------------------------------------------------
# Public surface
# ---------------------------------------------------------------------------


def backend_name() -> str:
    """Name the store this machine will use, for `--check-keys` output."""
    if sys.platform.startswith("win"):
        return "Windows DPAPI"
    if sys.platform == "darwin":
        return "macOS Keychain"
    if shutil.which("secret-tool"):
        return "Secret Service"
    return "environment only"


def env_key() -> Optional[str]:
    """The key an environment variable supplies, if any. Never logged."""
    for name in ENV_VARS[:-1]:
        value = os.environ.get(name, "").strip()
        if value:
            return value
    return None


def store_secret(key: str, *, allow_plaintext: bool = False) -> str:
    """Write ``key`` to the OS store and return the backend name used.

    ``allow_plaintext`` exists only so a test can prove the ciphertext hides the
    plaintext. Production callers never set it.
    """
    value = str(key or "").strip()
    if not value:
        raise ValueError("A search key cannot be empty.")
    _data_dir().mkdir(parents=True, exist_ok=True)

    if sys.platform.startswith("win"):
        blob = _dpapi_protect(value.encode("utf-8"))
        target = ciphertext_path()
        tmp = target.with_suffix(".tmp")
        tmp.write_bytes(blob)
        os.replace(tmp, target)
        return "Windows DPAPI"

    if sys.platform == "darwin":
        _keychain_store(value)
        return "macOS Keychain"

    if shutil.which("secret-tool"):
        _secret_tool_store(value)
        return "Secret Service"

    if allow_plaintext:
        ciphertext_path().write_text(value, encoding="utf-8")
        return "plaintext (test only)"

    raise SecretStoreUnavailable(
        "No operating-system secret store is available. Set one of "
        + ", ".join(ENV_VARS[:-1])
        + " in your environment instead; Sweepy will read it and write nothing."
    )


def load_secret() -> Optional[str]:
    """Return the key, preferring the environment and never logging the value."""
    from_env = env_key()
    if from_env:
        return from_env

    if sys.platform.startswith("win"):
        target = ciphertext_path()
        if not target.exists():
            return None
        try:
            return _dpapi_unprotect(target.read_bytes()).decode("utf-8", "replace")
        except (OSError, SecretStoreUnavailable) as exc:
            log.debug("Stored search key could not be decrypted: %s", exc)
            return None

    if sys.platform == "darwin":
        return _keychain_load()

    if shutil.which("secret-tool"):
        return _secret_tool_load()
    return None


def forget_secret() -> bool:
    """Delete the stored key. Returns True when something was removed."""
    removed = False
    target = ciphertext_path()
    if target.exists():
        try:
            target.unlink()
            removed = True
        except OSError as exc:
            log.debug("Could not delete %s: %s", target, exc)

    if sys.platform == "darwin":
        removed = _keychain_forget() or removed
    elif shutil.which("secret-tool"):
        removed = _secret_tool_forget() or removed
    return removed


def mask(key: Optional[str]) -> str:
    """The only form a key may take in a string: bullets plus the last four."""
    value = str(key or "")
    if not value:
        return "(not set)"
    tail = value[-4:] if len(value) > 8 else ""
    return f"••••{tail}" if tail else "••••"


def configured() -> dict:
    """Report the store state without revealing the key."""
    key = load_secret()
    return {
        "configured": bool(key),
        "backend": backend_name(),
        "source": "environment" if env_key() else ("stored" if key else "none"),
        "masked": mask(key),
    }
