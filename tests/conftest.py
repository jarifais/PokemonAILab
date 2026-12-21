"""Aislamiento de los archivos sintéticos de cada ejecución en Windows."""

import os
import tempfile
from pathlib import Path

import pytest


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config: pytest.Config) -> None:
    if os.name != "nt" or config.option.basetemp is not None or os.environ.get("PYTEST_DEBUG_TEMPROOT"):
        return

    # Dos sesiones del mismo usuario pueden tener permisos distintos sobre
    # pytest-of-usuario. Pytest solo debe gestionar una ruta nueva y exclusiva.
    session = tempfile.TemporaryDirectory(prefix="pailab-")
    config.add_cleanup(session.cleanup)
    config.option.basetemp = str(Path(session.name) / "pytest")
