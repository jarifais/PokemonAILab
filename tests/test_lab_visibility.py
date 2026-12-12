import sys
from pathlib import Path

import numpy as np
import pytest


@pytest.fixture
def scripts(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))


def test_reconstruction_excludes_hidden_sprites_and_checks_rendered_pixels(scripts):
    from lab_visibility import verify_layers

    vram = bytearray(0x2000)
    vram[16:32:2] = b"\xff" * 8  # Tile 1, color 1.
    vram[32 + 1:48:2] = b"\xff" * 8  # Tile 2, color 2.
    oam = bytearray(160)
    # El segundo sprite queda detrás del primero. El tercero queda detrás del fondo.
    oam[:12] = bytes((16, 8, 1, 0, 16, 8, 2, 0, 16, 16, 2, 0x80))
    vram[0x1801] = 1
    rgb = np.full((144, 160, 3), 255, dtype=np.uint8)
    rgb[:8, :16] = 153
    registers = (0x93, 0, 0, 0xE4, 0xE4, 0xE4, 0, 0)
    owner, *_ = verify_layers(rgb.tobytes(), vram, oam, registers)
    assert (owner[:8, :8] == 0).all()
    assert (owner[:8, 8:16] == -1).all()
    rgb[0, 0] = 0
    assert verify_layers(rgb.tobytes(), vram, oam, registers) is None


def test_tile_proposal_requires_every_visible_cell(scripts):
    from propose_lab_annotations import pattern_from, proposals
    from pokemonailab.visual_entities import Entity

    reference = {"visibilidad_laboratorio": {"celdas": [[0, 0, "top"], [0, 8, "bottom"]]}}
    pattern = pattern_from(reference, [0, 0, 8, 16])
    patterns = [(Entity.DOOR, 8, 16, pattern, "reference")]
    target = {"visibilidad_laboratorio": {"celdas": [[8, 0, "top"], [8, 8, "bottom"], [16, 0, "top"]]}}
    assert proposals(target, patterns) == [
        {"entity": Entity.DOOR, "box": [8, 0, 8, 16], "referencias": ["reference"]},
    ]


def test_sparse_anchors_preserve_box_origin_and_reject_missing_corners(scripts):
    from propose_lab_annotations import pattern_from, proposals
    from pokemonailab.visual_entities import Entity

    reference = {"visibilidad_laboratorio": {"celdas": [[16, 8, "one"], [24, 16, "two"]]}}
    pattern = pattern_from(reference, [8, 8, 24, 16], [[8, 0], [16, 8]])
    patterns = [(Entity.DIALOGUE_BOX, 24, 16, pattern, "reference")]
    target = {"visibilidad_laboratorio": {"celdas": [[40, 16, "one"], [48, 24, "two"], [8, 16, "one"]]}}
    assert proposals(target, patterns) == [
        {"entity": Entity.DIALOGUE_BOX, "box": [32, 16, 24, 16], "referencias": ["reference"]},
    ]
