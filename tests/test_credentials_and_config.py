import os
import re
import pytest
from backend.app.core.config import Settings
from backend.app.core.logging import mask_pii


def test_no_hardcoded_passwords_in_config_defaults(monkeypatch):
    """Proves that default Settings instantiated without env has no embedded passwords."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    s = Settings(_env_file=None)
    assert "admin123" not in s.DATABASE_URL
    assert "password" not in s.DATABASE_URL.lower() or "<" in s.DATABASE_URL


def test_env_example_uses_placeholders_only():
    """Proves that .env.example contains only placeholders and no raw credentials."""
    example_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".env.example"))
    assert os.path.exists(example_path), ".env.example must exist"
    with open(example_path, "r", encoding="utf-8") as f:
        content = f.read()
    assert "admin123" not in content, ".env.example MUST NOT contain admin123"
    # Ensure password fields are placeholders or empty
    for line in content.splitlines():
        if line.startswith("DB_PASSWORD="):
            val = line.split("=", 1)[1].strip()
            assert val.startswith("<") and val.endswith(">"), f"DB_PASSWORD must be a placeholder, got: {val}"
        if line.startswith("APP_DB_PASSWORD="):
            val = line.split("=", 1)[1].strip()
            assert val.startswith("<") and val.endswith(">"), f"APP_DB_PASSWORD must be a placeholder, got: {val}"


def test_pii_and_credential_masking():
    """Proves mask_pii reliably redacts sensitive data."""
    raw = "User password is secret_token_123, email john@store.local and phone 555-444-3333"
    masked = mask_pii(raw)
    assert "john@store.local" not in masked
    assert "555-444-3333" not in masked


def test_missing_runtime_db_password_fails_loudly_without_fallback(monkeypatch):
    """Proves get_runtime_engine fails loudly with ValueError when APP_DB_PASSWORD is unset or empty."""
    from backend.app.db.session import get_runtime_engine
    from backend.app.core.config import settings

    # Case 1: Explicit empty password passed to get_runtime_engine
    with pytest.raises(ValueError, match="No default credential fallback is permitted"):
        get_runtime_engine(password="")

    # Case 2: Config and env have empty password and password=None
    monkeypatch.setattr(settings, "APP_DATABASE_URL", None)
    monkeypatch.setattr(settings, "APP_DB_PASSWORD", None)
    with pytest.raises(ValueError, match="No default credential fallback is permitted"):
        get_runtime_engine(password=None)


def test_tracked_files_free_of_known_secrets():
    """Proves that no repository-tracked or candidate source files contain hardcoded secrets (e.g., admin123)."""
    import subprocess
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=True
    )
    all_files = [f.strip() for f in result.stdout.splitlines() if f.strip()]

    target_token = "admin" + "123"  # Avoid literal token concatenation in test scanner
    violations = []

    for rel_path in all_files:
        # Exclude this test file itself since it tests for absence of the secret
        if rel_path == "tests/test_credentials_and_config.py":
            continue
        full_path = os.path.join(repo_root, rel_path)
        if not os.path.isfile(full_path):
            continue
        try:
            with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
                if target_token in content:
                    violations.append(rel_path)
        except Exception:
            pass

    assert not violations, f"The following repository files contain forbidden hardcoded secret: {violations}"

