"""Reconocimiento de celdas y bloques del mapa a partir de píxeles DMG."""

from collections import defaultdict
from dataclasses import dataclass
from enum import StrEnum

import numpy as np

from .emulators import Button, ScreenFrame
from .visual_entities import Box, Detection, Entity, luma


class Terrain(StrEnum):
    PATH = "camino"
    GRASS = "hierba"
    TREE = "arbol"
    WALL = "muro"
    BUILDING = "edificio"
    WATER = "agua"
    DOOR = "puerta"
    OBSTACLE = "obstaculo"
    ITEM = "objeto"
    NPC = "npc"
    INTERACTIVE = "elemento_interactivo"


ENTITY_BY_TERRAIN = {
    Terrain.PATH: Entity.PATH, Terrain.DOOR: Entity.DOOR, Terrain.OBSTACLE: Entity.OBSTACLE,
    Terrain.ITEM: Entity.ITEM, Terrain.NPC: Entity.NPC, Terrain.INTERACTIVE: Entity.INTERACTIVE,
}


@dataclass(frozen=True, slots=True)
class TerrainObservation:
    appearance: Terrain
    box: Box


def visible_scroll(before: ScreenFrame, after: ScreenFrame, button: Button) -> int:
    """Mide movimiento compatible con el botón; cero también admite cámara fija."""
    a, b = luma(before), luma(after)
    if button in (Button.LEFT, Button.RIGHT):
        a, b = a.T, b.T
    elif button not in (Button.UP, Button.DOWN):
        return 0
    if a.shape != b.shape or min(a.shape) <= 32:
        return 0
    if button in (Button.DOWN, Button.RIGHT):
        a, b = b, a
    reference = a[16:-16, 8:-8]
    unchanged = (reference == b[16:-16, 8:-8]).mean()
    options = [
        ((reference == b[16 + shift:len(b) - 16 + shift, 8:-8]).mean(), shift)
        for shift in (8, 16)
    ]
    agreement, shift = max(options)
    return shift if agreement >= 0.75 and agreement - unchanged >= 0.08 else 0


def _palette(pixels):
    """Codifica la paleta que produce PyBoy en los fotogramas DMG de desarrollo."""
    return np.digitize(pixels, [42, 119, 204]).astype(np.uint8)


def _keys(pixels, size):
    # Dos bits por píxel. Agrupar primero en horizontal permite reutilizar las
    # mismas filas empaquetadas en todas las ventanas deslizantes verticales.
    shifted = np.lib.stride_tricks.sliding_window_view(pixels, size, axis=1)
    dtype = np.uint16 if size == 8 else np.uint32
    weights = np.left_shift(dtype(1), np.arange(size, dtype=dtype) * 2)
    packed = shifted @ weights
    columns = np.lib.stride_tricks.sliding_window_view(packed, size, axis=0)
    return np.ascontiguousarray(columns).view(f"V{size * weights.itemsize}")[..., 0]


class TileTerrainRecognizer:
    """Aprende variantes revisadas y se abstiene ante firmas y fases ambiguas."""

    def __init__(self, examples):
        labels = {8: defaultdict(set), 16: defaultdict(set)}
        for appearance, frame, box in examples:
            if box.width != box.height or box.width not in labels:
                raise ValueError("El terreno se calibra en celdas de 8 × 8 o bloques de 16 × 16.")
            label = Terrain(appearance)
            pixels = _palette(box.crop(luma(frame)))
            if not (pixels == pixels[0, 0]).all():
                labels[box.width][_keys(pixels, box.width)[0, 0].tobytes()].add(label)
        self._catalog = {}
        for size, entries in labels.items():
            available = sorted((key, next(iter(names))) for key, names in entries.items() if len(names) == 1)
            if available:
                keys, appearances = zip(*available)
                self._catalog[size] = (np.frombuffer(b"".join(keys), dtype=f"V{len(keys[0])}"), appearances)

    def observe(self, frame, *, occluded=()):
        pixels = _palette(luma(frame))
        matches = []
        phases = defaultdict(set)
        for size, (keys, appearances) in self._catalog.items():
            if min(pixels.shape) < size:
                continue
            grid = _keys(pixels, size)
            positions = keys.searchsorted(grid).clip(max=len(keys) - 1)
            for y, x in np.argwhere(keys[positions] == grid):
                box = Box(int(x), int(y), size, size)
                if any(box.iou(other) for other in occluded):
                    continue
                index = int(positions[y, x])
                phase = (box.x % 8, box.y % 8)
                phases[phase].add((size, index))
                matches.append((phase, TerrainObservation(appearances[index], box)))
        ranked = sorted(phases, key=lambda phase: -len(phases[phase]))
        if not ranked or (len(ranked) > 1 and len(phases[ranked[0]]) == len(phases[ranked[1]])):
            return ()
        selected = [match for phase, match in matches if phase == ranked[0]]
        blocks = [match.box for match in selected if match.box.width == 16]
        return tuple(match for match in selected if match.box.width == 16
                     or not any(match.box.iou(block) for block in blocks))

    @staticmethod
    def entities(observations):
        return [Detection(ENTITY_BY_TERRAIN[item.appearance], item.box, 0.95)
                for item in observations if item.appearance in ENTITY_BY_TERRAIN]
