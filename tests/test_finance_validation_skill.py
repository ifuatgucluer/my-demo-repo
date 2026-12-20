from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = REPO_ROOT / "scripts" / "validate_finance_automation_repo.sh"


def _run(command: list[str], cwd: Path) -> None:
    subprocess.run(command, cwd=cwd, check=True, text=True, capture_output=True)


def test_generic_validator_runs_on_another_repository(tmp_path: Path) -> None:
    fixture = tmp_path / "other-repository"
    (fixture / "tests").mkdir(parents=True)
    (fixture / "scripts").mkdir()
    (fixture / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
    (fixture / "tests" / "test_smoke.py").write_text(
        "def test_fixture_smoke():\n    assert 2 + 2 == 4\n",
        encoding="utf-8",
    )
    installer = fixture / "scripts" / "install_weekly_expense_cron.sh"
    installer.write_text("#!/usr/bin/env bash\nset -euo pipefail\n", encoding="utf-8")
    installer.chmod(0o755)

    _run(["git", "init", "-q"], fixture)
    _run(["git", "add", "."], fixture)
    _run(
        [
            "git",
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.com",
            "commit",
            "-qm",
            "Initial fixture",
        ],
        fixture,
    )

    env = os.environ.copy()
    env["PYTHON_BIN"] = sys.executable
    result = subprocess.run(
        [str(VALIDATOR), str(fixture)],
        cwd=REPO_ROOT,
        env=env,
        check=True,
        text=True,
        capture_output=True,
    )
    assert "Finance automation repository validation passed." in result.stdout
