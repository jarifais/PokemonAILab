import json
import sys
from pathlib import Path

import numpy as np
import pytest


@pytest.fixture
def scripts(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))


@pytest.mark.parametrize("legacy", [False, True])
def test_lab_proposals_preserve_capture_origin(scripts, tmp_path, legacy):
    from pokemonailab.emulators import ScreenFrame
    from propose_lab_annotations import REFERENCE_VERSION, load_session

    frame = ScreenFrame(7, 160, 144, bytes(160 * 144 * 3))
    (tmp_path / "7.rgb").write_bytes(frame.rgb)
    metadata = dict(mode="laboratorio", checkpoint_sha256="a" * 64)
    if not legacy:
        metadata["context_step"] = None
    (tmp_path / "session.json").write_text(json.dumps(metadata), encoding="utf-8")
    row = dict(fotograma=7, archivo="7.rgb", sha256=frame.sha256, context_only=False,
               sesion=tmp_path.name, checkpoint_sha256=metadata["checkpoint_sha256"],
               visibilidad_laboratorio=dict(version=REFERENCE_VERSION, reconstruccion_rgb=True))
    manifest = tmp_path / "captures.jsonl"

    def write(*entries):
        manifest.write_text("\n".join(map(json.dumps, entries)), encoding="utf-8")

    write(row)
    assert load_session(tmp_path)[7] == row
    write(row | {"checkpoint_sha256": "b" * 64})
    with pytest.raises(ValueError, match="Checkpoint.*línea 1"):
        load_session(tmp_path)
    write(row, row | {"context_only": True})
    with pytest.raises(ValueError, match="duplicado.*línea 2"):
        load_session(tmp_path)
    manifest.write_text('{"checkpoint_sha256":"otro",' + json.dumps(row)[1:], encoding="utf-8")
    with pytest.raises(ValueError, match="Clave duplicada"):
        load_session(tmp_path)
    if not legacy:
        write(row | {"sesion": "otra"})
        with pytest.raises(ValueError, match="Sesión.*línea 1"):
            load_session(tmp_path)
    write({k: v for k, v in row.items() if k != "checkpoint_sha256"})
    if legacy:
        assert load_session(tmp_path)[7] == row
    else:
        with pytest.raises(ValueError, match="Checkpoint.*línea 1"):
            load_session(tmp_path)


@pytest.mark.parametrize(("changes", "error"), [
    ({"context_only": 0}, "context_only"),
    ({"context_only": "false"}, "context_only"),
    ({"visibilidad_laboratorio": None}, "reconstruccion_rgb"),
    ({"visibilidad_laboratorio": {}}, "reconstruccion_rgb"),
    ({"visibilidad_laboratorio": {"reconstruccion_rgb": "false", "version": 1}}, "reconstruccion_rgb"),
    ({"visibilidad_laboratorio": {"reconstruccion_rgb": 1, "version": 1}}, "reconstruccion_rgb"),
    ({"visibilidad_laboratorio": {"reconstruccion_rgb": True, "version": True}}, "incompatible"),
])
def test_lab_proposals_require_explicit_rgb_confirmation(scripts, tmp_path, changes, error):
    from propose_lab_annotations import load_session

    metadata = dict(mode="laboratorio", checkpoint_sha256="a" * 64)
    (tmp_path / "session.json").write_text(json.dumps(metadata), encoding="utf-8")
    # Ninguna de estas filas debe provocar la apertura de un archivo RGB.
    skipped = [
        dict(fotograma=1, context_only=False),
        dict(fotograma=2, context_only=True, visibilidad_laboratorio={"reconstruccion_rgb": True}),
        dict(fotograma=3, context_only=False, visibilidad_laboratorio={"reconstruccion_rgb": False}),
    ]
    manifest = tmp_path / "captures.jsonl"
    manifest.write_text("\n".join(map(json.dumps, skipped)), encoding="utf-8")
    assert load_session(tmp_path) == {}
    with manifest.open("a", encoding="utf-8") as file:
        file.write("\n" + json.dumps(dict(fotograma=4, context_only=False) | changes))
    with pytest.raises(ValueError, match=rf"{error}.*línea 4"):
        load_session(tmp_path)


@pytest.mark.integration
def test_lab_references_require_the_same_frame_even_when_pixels_repeat(scripts, tmp_path, monkeypatch):
    from lab_visibility import verified_references
    from pokemonailab.emulators import EmulatorMode, PyBoyEmulator
    from record_vision import visible_oam
    from synthetic_rom import write_synthetic_rom

    rom = write_synthetic_rom(tmp_path / "synthetic.gb")
    with PyBoyEmulator(rom, mode=EmulatorMode.LABORATORY) as emulator:
        previous = emulator.step(180)
        current = emulator.step(1)
        assert previous.rgb == current.rgb
        tiles = visible_oam(emulator)
        assert "mapa" in verified_references(emulator, current, tiles)
        with pytest.raises(ValueError, match="fotograma actual"):
            verified_references(emulator, previous, tiles)

        read = emulator.read_memory

        def advance_before_map(address, size):
            if address == 0xD363:
                emulator.step(1)
            return read(address, size)

        monkeypatch.setattr(emulator, "read_memory", advance_before_map)
        with pytest.raises(ValueError, match="fotograma cambió"):
            verified_references(emulator, current, tiles)


@pytest.mark.integration
def test_lab_cell_digests_must_match_archived_rgb(scripts, tmp_path):
    from lab_visibility import verified_references
    from pokemonailab.emulators import EmulatorMode, PyBoyEmulator
    from propose_lab_annotations import load_session
    from record_vision import visible_oam
    from synthetic_rom import write_synthetic_rom

    rom = write_synthetic_rom(tmp_path / "synthetic.gb")
    with PyBoyEmulator(rom, mode=EmulatorMode.LABORATORY) as emulator:
        frame = emulator.step(180)
        evidence = verified_references(emulator, frame, visible_oam(emulator))
    cells = evidence["celdas"]
    assert cells
    metadata = dict(mode="laboratorio", checkpoint_sha256="a" * 64, context_step=None)
    (tmp_path / "session.json").write_text(json.dumps(metadata), encoding="utf-8")
    row = dict(fotograma=frame.frame_number, archivo="180.rgb", sha256=frame.sha256,
               context_only=False, sesion=tmp_path.name, checkpoint_sha256=metadata["checkpoint_sha256"],
               visibilidad_laboratorio=evidence)
    (tmp_path / row["archivo"]).write_bytes(frame.rgb)

    def read(entries):
        evidence["celdas"] = entries
        (tmp_path / "captures.jsonl").write_text(json.dumps(row), encoding="utf-8")
        return load_session(tmp_path)

    assert read(cells)[frame.frame_number] == row
    x, y, digest = cells[-1]
    with pytest.raises(ValueError, match="incompatible con el RGB.*180"):
        read([[x, y, "0" * 64]])
    with pytest.raises(ValueError, match="duplicada.*180"):
        read([cells[-1], cells[-1]])
    for bad_x in (-8, 1, 160):
        with pytest.raises(ValueError, match="cuadrícula.*180"):
            read([[bad_x, y, digest]])


@pytest.mark.parametrize("base, corner", [(0, 0), (85, 85), (153, 153), (255, 255), (0, 154)])
def test_background_cell_requires_dmg_contrast_even_with_matching_digest(scripts, base, corner):
    import hashlib
    from pokemonailab.emulators import ScreenFrame
    from propose_lab_annotations import check_visible_cells

    pixels = np.full((144, 160, 3), base, dtype=np.uint8)
    occupied = np.zeros((144, 160), dtype=bool)

    def check(shade):
        pixels[-1, -1] = shade
        frame = ScreenFrame(11, 160, 144, pixels.tobytes())
        digest = hashlib.sha256(pixels[-8:, -8:, 0].tobytes()).hexdigest()
        check_visible_cells(frame, [[152, 136, digest]], occupied)

    check(255 if base == 0 else 0)
    with pytest.raises(ValueError, match=r"DMG.*152, 136.*fotograma 11"):
        check(corner)


def test_background_cell_excludes_visible_sprite_pixels(scripts, tmp_path):
    import hashlib
    from pokemonailab.emulators import ScreenFrame
    from propose_lab_annotations import REFERENCE_VERSION, load_session

    pixels = np.zeros((144, 160, 3), dtype=np.uint8)
    pixels[0, 7:9] = 255
    frame = ScreenFrame(9, 160, 144, pixels.tobytes())
    digest = hashlib.sha256(pixels[:8, 8:16, 0].tobytes()).hexdigest()
    metadata = dict(mode="laboratorio", checkpoint_sha256="a" * 64)
    (tmp_path / "session.json").write_text(json.dumps(metadata), encoding="utf-8")
    (tmp_path / "9.rgb").write_bytes(frame.rgb)
    piece = dict(slot=4, box=[7, 0, 8, 8], opaque_mask="01" * 64)

    def read(mask):
        evidence = dict(version=REFERENCE_VERSION, reconstruccion_rgb=True, celdas=[[8, 0, digest]],
                        sprites=[dict(slot=4, box=piece["box"], mascara_visible=mask)])
        row = dict(fotograma=9, archivo="9.rgb", sha256=frame.sha256, context_only=False,
                   referencia_oam=[piece], visibilidad_laboratorio=evidence)
        (tmp_path / "captures.jsonl").write_text(json.dumps(row), encoding="utf-8")
        return load_session(tmp_path)

    assert 9 in read("01" + "00" * 63)
    with pytest.raises(ValueError, match="Celda.*sprite.*fotograma 9"):
        read("00" + "01" + "00" * 62)
    with pytest.raises(ValueError, match="Máscaras.*fotograma 9"):
        read("01" * 63)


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


@pytest.mark.parametrize("change", [
    {"mascara_visible": "00" * 64},
    {"mascara_visible": None},
    {"mascara_visible": "01" * 63},
    {"mascara_visible": "01" * 63 + "02"},
    {"slot": 8},
    {"box": [16, 24, 8, 7]},
])
def test_npc_proposal_requires_four_visible_tiles_in_one_group(scripts, change):
    from propose_lab_annotations import proposals
    from pokemonailab.visual_entities import Entity

    sprites = [
        {"slot": 4 + i, "box": [x, y, 8, 8], "mascara_visible": "00" * 63 + "01"}
        for i, (x, y) in enumerate([(16, 16), (8, 16), (8, 24), (16, 24)])
    ]
    row = {"visibilidad_laboratorio": {"celdas": [], "sprites": sprites},
           "referencia_oam": [dict(tile, opaque_mask="01" * 64) for tile in sprites],
           "propuesta_npc": {"box": [8, 16, 16, 16], "antes_sha256": "anterior"}}
    assert proposals(row, []) == [
        {"entity": Entity.NPC, "box": [8, 16, 16, 16], "referencias": ["anterior"]},
    ]
    sprites[-1].update(change)
    assert proposals(row, []) == []


@pytest.mark.parametrize("change", [
    {"opaque_mask": "00" + "01" * 63},
    {"opaque_mask": "01" * 63},
    {"opaque_mask": "02" * 64},
    {"opaque_mask": None},
    {"slot": 8},
    {"box": [16, 16, 8, 8]},
])
def test_visible_npc_pixels_must_be_opaque_in_matching_oam_tile(scripts, change):
    from propose_lab_annotations import proposals

    tiles = [
        {"slot": i, "box": [x, y, 8, 8], "opaque_mask": "01" * 64}
        for i, (x, y) in enumerate(((8, 8), (16, 8), (8, 16), (16, 16)), 4)
    ]
    sprites = [{"slot": t["slot"], "box": t["box"], "mascara_visible": "01" + "00" * 63}
               for t in tiles]
    row = {"visibilidad_laboratorio": {"celdas": [], "sprites": sprites},
           "referencia_oam": tiles, "propuesta_npc": {"box": [8, 8, 16, 16], "antes_sha256": "previa"}}
    assert len(proposals(row, [])) == 1
    assert proposals(row | {"referencia_oam": []}, []) == []
    assert proposals(row | {"referencia_oam": tiles + [tiles[0]]}, []) == []
    tiles[0].update(change)
    assert proposals(row, []) == []


def test_visible_npc_requires_unique_pixel_ownership(scripts):
    from propose_lab_annotations import visible_npc

    tiles = [{"slot": i, "box": [x, y, 8, 8], "opaque_mask": "01" * 64}
             for i, (x, y) in enumerate(((0, 8), (8, 8), (0, 16), (8, 16)), 4)]
    sprites = [tile | {"mascara_visible": "01" + "00" * 63} for tile in tiles]
    # Pieza recortada por el borde izquierdo. Sólo se ve su segundo píxel.
    edge = {"slot": 0, "box": [0, 8, 2, 8], "opaque_mask": "01" * 16}
    other = edge | {"mascara_visible": "00" + "01" + "00" * 14}
    box = [0, 8, 16, 16]
    assert visible_npc(box, sprites + [other], tiles + [edge])
    conflict = other | {"mascara_visible": "01" + "00" * 15}
    assert not visible_npc(box, sprites + [conflict], tiles + [edge])
    assert not visible_npc(box, [conflict] + sprites, tiles + [edge])
    assert not visible_npc(box, sprites + [sprites[0]], tiles)


def test_npc_session_rechecks_interaction_against_previous_non_context_frame(scripts, tmp_path):
    from pokemonailab.emulators import ScreenFrame
    from propose_lab_annotations import REFERENCE_VERSION, load_session, proposals

    metadata = dict(mode="laboratorio", checkpoint_sha256="a" * 64, context_step=1)
    (tmp_path / "session.json").write_text(json.dumps(metadata), encoding="utf-8")
    tiles = [{"slot": i, "box": [x, y, 8, 8], "opaque_mask": "01" * 64}
             for i, (x, y) in enumerate(((8, 16), (16, 16), (8, 24), (16, 24)), 4)]
    pixels = np.zeros((144, 160, 3), dtype=np.uint8)

    def capture(number):
        frame = ScreenFrame(number, 160, 144, pixels.tobytes())
        name = f"{number}.rgb"
        (tmp_path / name).write_bytes(frame.rgb)
        return dict(fotograma=number, archivo=name, sha256=frame.sha256, referencia_oam=tiles,
                    sesion=tmp_path.name, checkpoint_sha256=metadata["checkpoint_sha256"], context_only=False)

    before = capture(1)
    before["visibilidad_laboratorio"] = {"reconstruccion_rgb": False}
    pixels[16, 8:16] = 255
    context = capture(5) | {"context_only": True}
    pixels[112, 8:16] = 255
    after = capture(6)
    after["visibilidad_laboratorio"] = dict(version=REFERENCE_VERSION, reconstruccion_rgb=True)
    interaction = dict(box=[8, 16, 16, 16], antes_sha256=before["sha256"])

    def read(*rows):
        (tmp_path / "captures.jsonl").write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
        return load_session(tmp_path)

    last = after | {"propuesta_npc": interaction}
    # Un segundo grupo aparece en la misma caja al abrirse el diálogo.
    original = tiles
    new = [tile | {"slot": tile["slot"] + 4} for tile in original]
    for group, count in ((new, 0), (original, 1)):
        sprites = [tile | {"mascara_visible": "01" * 64} for tile in group]
        evidence = after["visibilidad_laboratorio"] | {"celdas": [], "sprites": sprites}
        overlap = last | {"referencia_oam": original + new, "visibilidad_laboratorio": evidence,
                          "propuesta_npc": interaction | {"grupo_oam": 8}}
        loaded = read(before, context, overlap)
        assert loaded[6]["propuesta_npc"]["grupo_oam"] == 4
        assert len(proposals(loaded[6], [])) == count

    expected = {6: last | {"propuesta_npc": interaction | {"grupo_oam": 4}}}
    assert read(before, context, last) == expected
    # Un píxel que aparece o desaparece puede ser del personaje. El fondo común no.
    hole = [tiles[0] | {"opaque_mask": "00" + "01" * 63}, *tiles[1:]]
    prior = before | {"referencia_oam": hole}
    later = last | {"referencia_oam": hole}
    assert read(prior, context, last) == expected
    assert read(before, context, later)[6]["propuesta_npc"]["grupo_oam"] == 4
    with pytest.raises(ValueError, match="NPC.*línea 3"):
        read(prior, context, later)
    with pytest.raises(ValueError, match="NPC.*línea 3"):
        read(before | {"referencia_oam": [tiles[0] | {"opaque_mask": None}, *tiles[1:]]}, context, last)
    with pytest.raises(ValueError, match="NPC.*línea 1"):
        read(last)
    for change in ({"antes_sha256": context["sha256"]}, {"box": [16, 16, 16, 16]}):
        with pytest.raises(ValueError, match="NPC.*línea 3"):
            read(before, context, after | {"propuesta_npc": interaction | change})
    step = dict(boton="a", pulsacion=1, espera=2, captura=True,
                npc_antes_sha256=before["sha256"], sha256=after["sha256"])
    for change in ({}, {"boton": "b"}, {"espera": 3}, {"captura": False},
                   {"npc_antes_sha256": context["sha256"]}, {"sha256": context["sha256"]}):
        metadata["steps"] = [{"captura": True}, {"espera": 1}, step | change]
        (tmp_path / "session.json").write_text(json.dumps(metadata), encoding="utf-8")
        if change:
            with pytest.raises(ValueError, match="NPC.*plan.*línea 3"):
                read(before, context, last)
        else:
            assert read(before, context, last) == expected
    metadata["steps"][-1] = step
    metadata["steps"][0]["sha256"] = context["sha256"]
    (tmp_path / "session.json").write_text(json.dumps(metadata), encoding="utf-8")
    with pytest.raises(ValueError, match="NPC.*plan.*línea 3"):
        read(before, context, last)
    metadata["steps"][0]["sha256"] = before["sha256"]
    (tmp_path / "session.json").write_text(json.dumps(metadata), encoding="utf-8")
    assert read(before, context, last) == expected
    pixels[0, 0] = 255
    with pytest.raises(ValueError, match="NPC.*línea 3"):
        read(before, context, last | capture(6))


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
