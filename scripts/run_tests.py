#!/usr/bin/env python3
"""
BizCrew AI: One-Command Test Target
Ensures schema migrations are current and runs the complete pytest suite.
Reports exact test outcomes (pass, fail, skip).
"""

import os
import sys
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))


def main():
    print("=" * 70)
    print(" BizCrew AI: One-Command Test Suite Runner")
    print("=" * 70)

    # 1. Run database migrations to ensure current schema
    print("\n[STEP 1/2] Verifying and applying database migrations...")
    try:
        mig_result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "migrate.py")],
            cwd=str(REPO_ROOT),
            capture_output=False,
            text=True
        )
        if mig_result.returncode != 0:
            print("[WARN] Migration check returned non-zero. Continuing to pytest in case tests manage isolated schemas...")
    except Exception as e:
        print(f"[WARN] Migration step encountered error: {e}")

    # 2. Run pytest suite
    print("\n[STEP 2/2] Running full test suite...")
    pytest_cmd = [sys.executable, "-m", "pytest", "-v"]
    if len(sys.argv) > 1:
        pytest_cmd.extend(sys.argv[1:])

    test_result = subprocess.run(
        pytest_cmd,
        cwd=str(REPO_ROOT)
    )

    print("\n" + "=" * 70)
    if test_result.returncode == 0:
        print(" [RESULT] ALL TESTS PASSED.")
    else:
        print(f" [RESULT] TESTS FAILED with exit code {test_result.returncode}.")
    print("=" * 70)

    sys.exit(test_result.returncode)


if __name__ == "__main__":
    main()
