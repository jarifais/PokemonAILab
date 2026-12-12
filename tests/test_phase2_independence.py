import json
import random
from pathlib import Path

import pytest

from pokemonailab.emulators import ScreenFrame
from pokemonailab.visual_corpus import read_corpus
from pokemonailab.visual_sequence import read_context


def make_corpus(path, pixels, *, checkpoint=None):
    path.mkdir()
    (path / "frame.rgb").write_bytes(pixels)
    sample = dict(archivo="frame.rgb", fotograma=2, escena="mapa", split="prueba",
                  sesion=path.name, secuencia=path.name, ubicacion=path.name,
                  checkpoint_sha256=checkpoint)
    (path / "manifest.jsonl").write_text(json.dumps(sample) + "\n", encoding="utf-8")
    return read_corpus(path)


def graphics(seed):
    pixels = bytearray(random.Random(seed).randbytes(160 * 144 * 3))
    # Las dos escenas comparten exactamente un bloque que representa una interfaz.
    pixels[-160 * 3 * 24:] = b"\xcc" * (160 * 3 * 24)
    return bytes(pixels)


def test_common_interface_does_not_override_or_duplicate_provenance(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from phase2_freeze import build_freeze

    config = tmp_path / "config.json"
    config.write_text("{}", encoding="utf-8")
    reserved = tmp_path / "reserved"
    history = tmp_path / "history"
    alternate = tmp_path / "alternate"
    copied = tmp_path / "copied"
    rows = make_corpus(reserved, graphics(1), checkpoint="a" * 64)
    make_corpus(history, graphics(2), checkpoint="b" * 64)
    make_corpus(alternate, graphics(3), checkpoint="a" * 64)
    make_corpus(copied, graphics(1), checkpoint="c" * 64)
    assert build_freeze(reserved, config, rows, {}, [history])["previous"]
    with pytest.raises(ValueError, match="checkpoint"):
        build_freeze(reserved, config, rows, {}, [alternate])
    with pytest.raises(ValueError, match="exactos o similares"):
        build_freeze(reserved, config, rows, {}, [copied])


def test_causal_black_frame_can_conflict_with_other_corpus(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from phase2_freeze import build_freeze

    config = tmp_path / "config.json"
    config.write_text("{}", encoding="utf-8")
    reserved = tmp_path / "reserved"
    history = tmp_path / "history"
    rows = make_corpus(reserved, graphics(4))
    black = ScreenFrame(1, 160, 144, bytes(160 * 144 * 3))
    make_corpus(history, black.rgb)
    folder = reserved / "context"
    folder.mkdir()
    (folder / "black.rgb").write_bytes(black.rgb)
    item = dict(sesion="reserved", secuencia="reserved", fotograma=1, archivo="black.rgb",
                sha256=black.sha256)
    manifest = folder / "manifest.jsonl"
    manifest.write_text(json.dumps(item) + "\n", encoding="utf-8")
    context = read_context(reserved, rows)
    assert context[("reserved", "reserved")][1] == black
    with pytest.raises(ValueError, match="exactos o similares"):
        build_freeze(reserved, config, rows, context, [history])
    item["fotograma"] = 3
    manifest.write_text(json.dumps(item) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="posterior"):
        read_context(reserved, rows)
