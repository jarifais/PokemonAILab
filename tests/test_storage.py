from pathlib import Path

import pytest

from pokemonailab.storage import LocalStorage


def test_root_can_be_configured_without_creating_data(tmp_path, monkeypatch):
    default_override = tmp_path / "env"
    explicit = tmp_path / "external"
    monkeypatch.setenv("POKEMONAILAB_HOME", str(default_override))
    assert LocalStorage().root == default_override.resolve()
    assert LocalStorage(explicit).root == explicit.resolve()
    assert not default_override.exists()
    assert not explicit.exists()


@pytest.mark.parametrize("marker_is_directory", [True, False])
def test_rejects_checkout_and_worktree(tmp_path, marker_is_directory):
    marker = tmp_path / ".git"
    if marker_is_directory:
        marker.mkdir()
    else:
        marker.write_text("gitdir: otro-directorio\n", encoding="utf-8")
    with pytest.raises(ValueError, match="fuera de cualquier repositorio"):
        LocalStorage(tmp_path / "privado" / "datos")


def test_private_subdirectories_cannot_escape_or_contain_git(tmp_path):
    storage = LocalStorage(tmp_path / "lab")
    for name in (str(tmp_path), "../escape", str(Path(tmp_path.anchor))):
        with pytest.raises(ValueError, match="un solo componente"):
            storage.directory(name)
    (storage.root / "runs" / ".git").mkdir(parents=True)
    with pytest.raises(ValueError, match="subdirectorio runs"):
        storage.new_validation_run()
