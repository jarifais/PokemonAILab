import subprocess
import sys
from pathlib import Path


def test_git_guard_checks_staged_content_and_omits_secret_values(tmp_path):
    script = Path(__file__).resolve().parents[1] / "scripts" / "check_git.py"
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    test_secret = "ghp_" + "EXAMPLE" * 6
    (tmp_path / "example.txt").write_text(test_secret, encoding="utf-8")
    (tmp_path / "protected.GBA").write_text("contenido sintético", encoding="utf-8")
    subprocess.run(["git", "add", "--", "."], cwd=tmp_path, check=True)
    (tmp_path / "example.txt").write_text("texto sin credenciales", encoding="utf-8")

    rejected = subprocess.run([sys.executable, script], cwd=tmp_path, capture_output=True, text=True)

    assert rejected.returncode == 1
    assert "example.txt" in rejected.stderr and "protected.GBA" in rejected.stderr
    assert test_secret not in rejected.stderr + rejected.stdout

    subprocess.run(["git", "rm", "--cached", "--", "protected.GBA"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "--", "example.txt"], cwd=tmp_path, check=True)
    accepted = subprocess.run([sys.executable, script], cwd=tmp_path, capture_output=True, text=True)
    assert accepted.returncode == 0
