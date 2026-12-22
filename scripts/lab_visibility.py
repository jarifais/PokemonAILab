"""Reconstrucción DMG conservadora para verificar referencias de laboratorio."""

import hashlib
import re

import numpy as np


SHADES = np.array([255, 153, 85, 0], dtype=np.uint8)
REFERENCE_VERSION = 1


def has_cell_contrast(pixels):
    return bool((pixels != pixels[0, 0]).any())


def decode_tiles(vram):
    planes = np.frombuffer(vram[:0x1800], dtype=np.uint8).reshape(384, 8, 2)
    bits = np.unpackbits(planes[..., None], axis=-1)
    return bits[:, :, 0] + 2 * bits[:, :, 1]


def verify_layers(rgb, vram, oam, registers):
    """Devuelve atribución de píxeles sólo cuando se reproduce todo el RGB."""
    lcdc, scy, scx, bgp, obp0, obp1, wy, wx = registers
    if not lcdc & 0x80:
        return None
    tiles = decode_tiles(vram)
    tilemaps = np.frombuffer(vram[0x1800:], dtype=np.uint8).reshape(2, 32, 32)
    y, x = np.indices((144, 160))
    bx, by = (x + scx) % 256, (y + scy) % 256
    window = ((y >= wy) & (x >= wx - 7)) if lcdc & 0x21 == 0x21 else np.zeros_like(x, dtype=bool)
    bx = np.where(window, x - wx + 7, bx)
    by = np.where(window, y - wy, by)
    layer = np.where(window, (lcdc >> 6) & 1, (lcdc >> 3) & 1)
    addresses = tilemaps[layer, by // 8, bx // 8].astype(np.int16)
    if not lcdc & 0x10:
        addresses = np.where(addresses < 128, addresses + 256, addresses)
    bg = tiles[addresses, by % 8, bx % 8] if lcdc & 1 else np.zeros_like(x)
    background = SHADES[(bgp >> (2 * bg)) & 3]
    composed = background.copy()
    owner = np.full((144, 160), -1, dtype=np.int16)
    if lcdc & 2:
        height = 16 if lcdc & 4 else 8
        sprites = np.frombuffer(oam, dtype=np.uint8).reshape(40, 4).astype(int)
        for line in range(144):
            eligible = [slot for slot, (sy, _, _, _) in enumerate(sprites)
                        if sy - 16 <= line < sy - 16 + height][:10]
            free = np.ones(160, dtype=bool)
            for slot in sorted(eligible, key=lambda index: (sprites[index, 1], index)):
                sy, sx, tile, attr = sprites[slot]
                start = sx - 8
                left, right = max(0, start), min(160, start + 8)
                if left >= right:
                    continue
                row = line - sy + 16
                if attr & 0x40:
                    row = height - 1 - row
                if height == 16:
                    tile = (tile & 0xFE) + row // 8
                values = tiles[tile, row % 8]
                if attr & 0x20:
                    values = values[::-1]
                values = values[left - start:right - start]
                # Incluso un sprite detrás del fondo oculta sprites de prioridad inferior.
                visible = free[left:right] & (values != 0)
                free[left:right] &= values == 0
                if attr & 0x80:
                    visible &= bg[line, left:right] == 0
                palette = obp1 if attr & 0x10 else obp0
                # NumPy conserva uint8 para las operaciones sobre el índice de color.
                colors = SHADES[(palette >> (2 * values)) & 3]
                composed[line, left:right][visible] = colors[visible]
                distinctive = visible & (colors != background[line, left:right])
                owner[line, left:right][distinctive] = slot
    if not np.all(np.frombuffer(rgb, dtype=np.uint8).reshape(144, 160, 3) == composed[..., None]):
        return None
    return owner, composed, addresses, bx % 8, by % 8, window


def tile_mask(value, size=64):
    if isinstance(value, str) and len(value) == 2 * size and re.fullmatch(r"(?:00|01)+", value):
        return bytes.fromhex(value)
    return None


def npc_groups(tiles):
    boxes = set()
    indexed = {tile["slot"]: tile["box"] for tile in tiles}
    for start in range(4, 40, 4):
        cluster = [indexed.get(slot) for slot in range(start, start + 4)]
        if not all(cluster) or any(row[2:] != [8, 8] for row in cluster):
            continue
        x = min(row[0] for row in cluster)
        y = min(row[1] for row in cluster)
        if {(row[0], row[1]) for row in cluster} == {
            (x, y), (x + 8, y), (x, y + 8), (x + 8, y + 8),
        }:
            boxes.add((start, x, y))
    return boxes


def verified_references(emulator, frame, oam_tiles):
    """Registra propuestas con evidencia de visibilidad y conserva las abstenciones."""
    # Dos instantes distintos pueden presentar exactamente los mismos píxeles.
    if frame.frame_number != emulator.frame_number:
        raise ValueError("La captura no corresponde al fotograma actual del emulador.")
    registers = emulator.read_memory(0xFF40, 12)
    selected = tuple(registers[i] for i in (0, 2, 3, 7, 8, 9, 10, 11))
    layers = verify_layers(frame.rgb, emulator.read_memory(0x8000, 0x2000),
                           emulator.read_memory(0xFE00, 160), selected)
    if layers is None:
        return {"version": REFERENCE_VERSION, "reconstruccion_rgb": False}
    owner, composed, addresses, px, py, window = layers
    sprites = []
    for tile in oam_tiles:
        x, y, width, height = tile["box"]
        visible = owner[y:y + height, x:x + width] == tile["slot"]
        if visible.any():
            sprites.append({"slot": tile["slot"], "box": tile["box"],
                            "mascara_visible": visible.astype(np.uint8).tobytes().hex()})
    cells = []
    # Sólo celdas completas, alineadas y sin contribución de sprites.
    for y in range(0, 144, 8):
        for x in range(0, 160, 8):
            region = np.s_[y:y + 8, x:x + 8]
            index = addresses[y, x]
            pixels = composed[region]
            if (not selected[0] & 1 or px[y, x] or py[y, x] or (owner[region] >= 0).any()
                    or not has_cell_contrast(pixels)
                    or not (addresses[region] == index).all()
                    or not (window[region] == window[y, x]).all()
                    or not (px[region] == np.arange(8)).all()
                    or not (py[region] == np.arange(8)[:, None]).all()):
                continue
            cells.append([x, y, hashlib.sha256(pixels.tobytes()).hexdigest()])
    map_id = emulator.read_memory(0xD363, 1)[0]
    if frame.frame_number != emulator.frame_number:
        raise ValueError("El fotograma cambió durante la lectura de las referencias de laboratorio.")
    return {"version": REFERENCE_VERSION, "reconstruccion_rgb": True,
            "mapa": map_id,
            "sprites": sprites, "celdas": cells, "requiere_revision": True}
