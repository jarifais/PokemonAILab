"""Segmentación visual de figuras sobre fondos compuestos por tiles DMG."""

import numpy as np

from .visual_entities import Box, Detection, Entity, luma
from .visual_terrain import _keys, _palette


def _components(mask):
    remaining = set(map(tuple, np.argwhere(mask).tolist()))
    while remaining:
        component = [remaining.pop()]
        for y, x in component:
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    point = (y + dy, x + dx)
                    if point in remaining:
                        remaining.remove(point)
                        component.append(point)
        yield component


class VisualSpriteSegmenter:
    """Propone NPC por residuo visual y se abstiene ante fondos poco explicados."""

    def __init__(self, examples):
        shades = [np.full((8, 8), level, np.uint8) for level in range(4)]
        for frame, box in examples:
            if (box.width, box.height) != (8, 8):
                raise ValueError("El fondo de segmentación requiere celdas de 8 × 8.")
            shades.append(_palette(box.crop(luma(frame))))
        self._background = np.unique(np.stack(shades).reshape(-1, 64), axis=0)
        self._signatures = np.unique(np.array([_keys(tile.reshape(8, 8), 8)[0, 0] for tile in self._background]))

    def observe(self, frame, *, occluded=(), actors=()):
        if (frame.width, frame.height) != (160, 144):
            return []
        pixels = _palette(luma(frame))
        grid = _keys(pixels, 8)
        indexes = self._signatures.searchsorted(grid).clip(max=len(self._signatures) - 1)
        match = self._signatures[indexes] == grid
        scores = []
        for y in range(8):
            for x in range(8):
                placed = grid[y::8, x::8]
                local = match[y::8, x::8]
                _, inverse, counts = np.unique(placed, return_inverse=True, return_counts=True)
                supported = local | (counts[inverse.reshape(placed.shape)] >= 3)
                scores.append((int(local.sum()) + int(supported.sum()), int(supported.sum()), y, x))
        scores.sort(reverse=True)
        score, count, dy, dx = scores[0]
        height, width = (frame.height - dy) // 8, (frame.width - dx) // 8
        if count < height * width * 0.70 or score - scores[1][0] < 8:
            return []
        aligned = pixels[dy:dy + height * 8, dx:dx + width * 8]
        tiles = aligned.reshape(height, 8, width, 8).transpose(0, 2, 1, 3).reshape(-1, 64)
        variants, counts = np.unique(tiles, axis=0, return_counts=True)
        background = np.concatenate((self._background, variants[counts >= 3]))
        errors = np.count_nonzero(tiles[:, None, :] != background[None, :, :], axis=2)
        best = np.argmin(errors, axis=1)
        difference = (tiles != background[best]) & (errors[np.arange(len(tiles)), best] <= 39)[:, None]
        residual = difference.reshape(height, width, 8, 8).transpose(0, 2, 1, 3).reshape(aligned.shape)
        outside = np.logical_and.accumulate((pixels == 0).mean(axis=1) >= 0.9)
        ignored_center = Box(64, 60, 16, 16)
        found = []
        for region in (*occluded, *actors, ignored_center):
            y0, x0 = max(0, region.y - dy), max(0, region.x - dx)
            y1, x1 = max(0, region.y + region.height - dy), max(0, region.x + region.width - dx)
            residual[y0:y1, x0:x1] = False
        for component in _components(residual):
            if len(component) < 40:
                continue
            y, x = np.min(component, axis=0)
            h, w = np.max(component, axis=0) - (y, x) + 1
            if not (8 <= h <= 18 and 10 <= w <= 18):
                continue
            if h < 10 and len(component) < 54:
                continue
            left, top = int(x + dx + w // 2 - 8), int(y + dy + h // 2 - 8)
            if not (0 <= left <= 144 and 8 <= top <= 128):
                continue
            # Un resto unido al borde negro del mapa puede ser un marco o una puerta.
            if outside[top - 2:top + 8].any():
                continue
            box = Box(left, top, 16, 16)
            if box.iou(ignored_center) >= 0.35 or any(box.iou(actor) >= 0.35 for actor in actors):
                continue
            found.append(Detection(Entity.NPC, box, 0.7))
        return found
