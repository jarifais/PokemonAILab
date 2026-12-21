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


@dataclass(frozen=True, slots=True)
class CameraScroll:
    direction: Button | None
    pixels: int

    def for_button(self, button: Button) -> int:
        return self.pixels if button == self.direction else 0


def estimate_scroll(before: ScreenFrame, after: ScreenFrame) -> CameraScroll | None:
    """Estima el movimiento de cámara sin conocer la entrada. Se abstiene si hay ambigüedad."""
    a, b = luma(before), luma(after)
    if a.shape != b.shape or min(a.shape) <= 32:
        return None
    # Todas las hipótesis usan la misma región. El fondo se desplaza en
    # sentido contrario a la cámara y puede repetirse cada dos bloques.
    reference = a[16:-16, 16:-16]
    height, width = reference.shape
    scores = [((reference == b[16:-16, 16:-16]).mean(), CameraScroll(None, 0))]
    for direction, dx, dy in ((Button.UP, 0, -1), (Button.DOWN, 0, 1),
                              (Button.LEFT, -1, 0), (Button.RIGHT, 1, 0)):
        for shift in (8, 16):
            x, y = 16 - dx * shift, 16 - dy * shift
            agreement = (reference == b[y:y + height, x:x + width]).mean()
            scores.append((agreement, CameraScroll(direction, shift)))
    scores.sort(key=lambda pair: pair[0], reverse=True)
    best, motion = scores[0]
    return motion if best >= 0.75 and best - scores[1][0] >= 0.08 else None


def visible_scroll(before: ScreenFrame, after: ScreenFrame, button: Button) -> int:
    """Devuelve los píxeles compatibles con el botón, o cero sin evidencia suficiente."""
    motion = estimate_scroll(before, after)
    return motion.for_button(button) if motion else 0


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
        tops = defaultdict(set)
        white_blocks = defaultdict(set)
        paths = defaultdict(set)
        for appearance, frame, box in examples:
            if box.width != box.height or box.width not in labels:
                raise ValueError("El terreno se calibra en celdas de 8 × 8 o bloques de 16 × 16.")
            label = Terrain(appearance)
            pixels = _palette(box.crop(luma(frame)))
            if not (pixels == pixels[0, 0]).all():
                labels[box.width][_keys(pixels, box.width)[0, 0].tobytes()].add(label)
                if box.width == 16 and label == Terrain.PATH:
                    paths[frame.sha256].add(pixels.tobytes())
            elif box.width == 16 and pixels[0, 0] == 3:
                white_blocks[label].add(frame.sha256)
            if box.width == 16 and np.ptp(pixels[:12]):
                tops[pixels[:12].tobytes()].add(label)
        self._door_tops = {key for key, names in tops.items() if names == {Terrain.DOOR}}
        white_paths = white_blocks[Terrain.PATH] if set(white_blocks) == {Terrain.PATH} else ()
        self._white_contexts = {frozenset(paths[key]) for key in white_paths if len(paths[key]) >= 2}
        self._catalog = {}
        for size, entries in labels.items():
            available = sorted((key, next(iter(names))) for key, names in entries.items() if len(names) == 1)
            if available:
                keys, appearances = zip(*available)
                self._catalog[size] = (np.frombuffer(b"".join(keys), dtype=f"V{len(keys[0])}"), appearances)

    def _white_paths(self, pixels, selected, occluded):
        """Extiende el suelo un solo bloque desde texturas de la misma calibración."""
        anchors = defaultdict(list)
        for item in selected:
            if item.appearance == Terrain.PATH and item.box.width == 16:
                anchors[item.box.crop(pixels).tobytes()].append(item.box)
        supported = set()
        for context in self._white_contexts:
            matches = context.intersection(anchors)
            if len(matches) >= 2:
                supported.update(matches)
        neighbors = set()
        height, width = pixels.shape
        for key in supported:
            for b in anchors[key]:
                neighbors.update(Box(x, y, 16, 16)
                                 for y in (b.y - 16, b.y, b.y + 16) if 0 <= y <= height - 16
                                 for x in (b.x - 16, b.x, b.x + 16) if 0 <= x <= width - 16)
        return [TerrainObservation(Terrain.PATH, box)
                for box in sorted(neighbors, key=lambda b: (b.y, b.x))
                if (box.crop(pixels) == 3).all() and not any(box.iou(other) for other in occluded)]

    def observe(self, frame, *, occluded=()):
        pixels = _palette(luma(frame))
        occluded = tuple(occluded)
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
                matches.append((phase, index, TerrainObservation(appearances[index], box)))
        ranked = sorted(phases, key=lambda phase: -len(phases[phase]))
        if not ranked or (len(ranked) > 1 and len(phases[ranked[0]]) == len(phases[ranked[1]])):
            return ()
        # Un suelo de 16 × 16 puede repetir la misma celda de 8 × 8. Solo
        # las variantes distintas aportan votos para alinear los bloques.
        selected = []
        offsets = defaultdict(set)
        for phase, index, match in matches:
            if phase != ranked[0]:
                continue
            selected.append(match)
            box = match.box
            if box.width == 16:
                offsets[box.x % 16, box.y % 16].add(index)
        if len(offsets) > 1:
            support = max(map(len, offsets.values()))
            winners = [offset for offset, keys in offsets.items() if len(keys) == support]
            offset = winners[0] if len(winners) == 1 else None
            selected = [match for match in selected if match.box.width == 8
                        or (match.box.x % 16, match.box.y % 16) == offset]
        # El blanco no vota por una alineación ni permite propagar más suelo.
        if self._white_contexts:
            selected.extend(self._white_paths(pixels, selected, occluded))
        blocks = [match.box for match in selected if match.box.width == 16]
        return tuple(match for match in selected if match.box.width == 16
                     or not any(match.box.iou(block) for block in blocks))

    def recover_doors(self, frame, terrain, detections, *, occluded=()):
        """Comprueba el umbral tapado por las cuatro primeras filas de un actor."""
        if not self._door_tops:
            return terrain
        actors = dict.fromkeys(d.box for d in detections if d.entity in (Entity.PLAYER, Entity.NPC))
        blocked = list(occluded)
        blocked.extend(d.box for d in detections if d.entity == Entity.ITEM)
        blocked.extend(t.box for t in terrain if t.box.width == 16)
        doors = []
        for actor in actors:
            if ((actor.width, actor.height) != (16, 16) or not 12 <= actor.y <= frame.height - 16
                    or not 0 <= actor.x <= frame.width - 16):
                continue
            box = Box(actor.x, actor.y - 12, 16, 16)
            if any(box.iou(other) for other in blocked) or any(box.iou(a) for a in actors if a != actor):
                continue
            # La parte visible debe coincidir entera y respetar la cuadrícula del mapa.
            if any((t.box.x - box.x) % t.box.width or (t.box.y - box.y) % t.box.height for t in terrain):
                continue
            top = Box(box.x, box.y, 16, 12)
            if _palette(luma(frame, region=top)).tobytes() in self._door_tops:
                doors.append(TerrainObservation(Terrain.DOOR, box))
        if not doors or len({(d.box.x % 16, d.box.y % 16) for d in doors}) != 1:
            return terrain
        remaining = (t for t in terrain if not any(t.box.iou(d.box) for d in doors))
        return (*remaining, *doors)

    @staticmethod
    def entities(observations):
        return [Detection(ENTITY_BY_TERRAIN[item.appearance], item.box, 0.95)
                for item in observations if item.appearance in ENTITY_BY_TERRAIN]
