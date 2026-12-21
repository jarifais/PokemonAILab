"""Segmentación visual de figuras sobre fondos compuestos por tiles DMG."""

import numpy as np

from .visual_entities import PLAYER_BOX, Box, Detection, Entity, luma
from .visual_terrain import _keys, _palette


def _components(mask, *, radius=1):
    remaining = set(map(tuple, np.argwhere(mask).tolist()))
    offsets = range(-radius, radius + 1)
    while remaining:
        component = [remaining.pop()]
        for y, x in component:
            for dy in offsets:
                for dx in offsets:
                    point = (y + dy, x + dx)
                    if point in remaining:
                        remaining.remove(point)
                        component.append(point)
        yield component


def _repeated_strip(pixels, x, y, width):
    """Comprueba si las dos filas intermedias repiten la textura de un bloque vecino."""
    strip = pixels[y:y+2, x:x+width]
    return np.ptp(strip) > 0 and any(
        np.array_equal(strip, pixels[y:y+2, start:start+width])
        for start in (x - 16, x + 16) if 0 <= start <= pixels.shape[1] - width
    )


def _top_on_plain_floor(pixels, excluded, x, width):
    """Contrasta el residuo recortado con el fondo visible a ambos lados y debajo."""
    left = x + width // 2 - 8
    if left < 0 or left + 16 > pixels.shape[1] or excluded[:13, left:left+16].any():
        return False
    region = pixels[:13, left:left+16]
    if not (np.all(region[:, (0, -1)] == 3) and np.all(region[-1] == 3)):
        return False
    # La celda más parecida del catálogo puede haber absorbido trazos oscuros.
    for part in _components(region[:12] != 3):
        if len(part) >= 40:
            h, w = np.ptp(part, axis=0) + 1
            if h == 12 and w >= 10:
                return True
    return False


def _repeated_seam(pixels, excluded, x, y, width, height):
    """Detecta fragmentos de los extremos de dos motivos contiguos idénticos."""
    top = y // 8 * 8
    bottom = (y + height + 7) // 8 * 8
    # La unión debe atravesar la separación, con ambos motivos a la vista.
    for seam in range((x // 8 + 1) * 8, x + width, 8):
        for size in (16, 32):
            if seam < size or seam + size > pixels.shape[1]:
                continue
            if excluded[top:bottom, seam-size:seam+size].any():
                continue
            if np.array_equal(pixels[top:bottom, seam-size:seam], pixels[top:bottom, seam:seam+size]):
                return True
    return False


def _silhouettes(residual, excluded, pixels, *, at_top=True):
    """Conserva las figuras completas y reúne fragmentos con fondo visible entre ellos."""
    fragments = np.zeros_like(residual)
    crosses_tile = np.zeros_like(residual)
    for component in _components(residual):
        if len(component) < 16:
            continue
        y, x = np.min(component, axis=0)
        h, w = np.max(component, axis=0) - (y, x) + 1
        complete = 8 <= h <= 18 and 10 <= w <= 18 and (h >= 10 or len(component) >= 54)
        if len(component) >= 40 and complete:
            yield x, y, w, h
        elif at_top and y == 0 and h == 12 and 10 <= w <= 16 and _top_on_plain_floor(pixels, excluded, x, w):
            yield x, y, w, h
        elif 4 <= h <= 16 and 4 <= w <= 16:
            # Descartar líneas finas de estantes y marcos antes de unirlas.
            indices = tuple(zip(*component))
            fragments[indices] = True
            if x // 8 != (x + w - 1) // 8 or y // 8 != (y + h - 1) // 8:
                crosses_tile[indices] = True

    # El fondo puede coincidir con una franja interior del sprite. Sólo se
    # admite la unión si cabe en una figura y tiene suficiente área visible.
    partial = {}
    for component in _components(fragments, radius=2):
        # Los restos de dos tiles de terreno contiguos pueden tocarse en
        # diagonal. Exigir que algún fragmento ya cruce la cuadrícula.
        if not crosses_tile[tuple(zip(*component))].any():
            continue
        y, x = np.min(component, axis=0)
        h, w = np.max(component, axis=0) - (y, x) + 1
        if not 10 <= w <= 16 or excluded[y:y+h, x:x+w].any():
            continue
        if len(component) >= 54 and 10 <= h <= 16:
            if not _repeated_seam(pixels, excluded, x, y, w, h):
                yield x, y, w, h
        elif h <= 8:
            partial[x, y, w] = h, len(component)

    # En hierba alta pueden verse una cabeza y pocos píxeles de las piernas.
    # Exigir la misma extensión horizontal y dos filas de textura repetida.
    for (x, y, w), (h, area) in partial.items():
        lower = partial.get((x, y + h + 2, w))
        if lower is None or area < 54:
            continue
        lower_height, lower_area = lower
        height = h + 2 + lower_height
        if lower_area * 2 > area or height > 16:
            continue
        if not excluded[y+h:y+h+2, x:x+w].any() and _repeated_strip(pixels, x, y+h, w):
            yield x, y, w, height


def _fit_horizontal_padding(excluded, box, x, width):
    """Ajusta sólo el margen lateral de la caja sin recortar la silueta."""
    if width >= box.width or not box.crop(excluded).any():
        return box
    # El centrado puede invadir un bloque ya explicado por el fondo.
    # Conservar la caja original si no cabe entera en el espacio libre.
    first = max(0, x + width - box.width)
    last = min(x, excluded.shape[1] - box.width)
    for left in sorted(range(first, last + 1), key=lambda p: abs(p - box.x)):
        candidate = Box(left, box.y, box.width, box.height)
        if not candidate.crop(excluded).any():
            return candidate
    return box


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
        found = []
        excluded = np.zeros_like(pixels, dtype=bool)
        for region in (*occluded, *actors, PLAYER_BOX):
            excluded[max(0, region.y):max(0, region.y + region.height),
                     max(0, region.x):max(0, region.x + region.width)] = True
        mask = excluded[dy:dy + height * 8, dx:dx + width * 8]
        residual[mask] = False
        for x, y, w, h in _silhouettes(residual, mask, aligned, at_top=dy == 0):
            # Dos celdas completas de una fila o un marco con bordes negros
            # horizontales pueden producir un residuo del tamaño de un NPC.
            if w == 16 and x % 8 == 0:
                if h == 8 and y % 8 == 0:
                    continue
                if (aligned[[y, y+h-1], x:x+w] == 0).all():
                    continue
            left, top = int(x + dx + w // 2 - 8), int(y + dy + h // 2 - 8)
            box_height = 16
            if top < 0 and dy == y == 0 and h == 12:
                # El sprite empieza cuatro píxeles por encima de la casilla.
                # Al asomar por la primera fila sólo se ven sus doce filas finales.
                top, box_height = 0, 12
            if not (0 <= left <= 144 and 0 <= top <= 128):
                continue
            # Un resto unido al borde negro del mapa puede ser un marco o una puerta.
            if outside[max(0, top - 2):top + 8].any():
                continue
            box = Box(left, top, 16, box_height)
            box = _fit_horizontal_padding(excluded, box, int(x + dx), int(w))
            if box.iou(PLAYER_BOX) >= 0.35 or any(box.iou(actor) >= 0.35 for actor in actors):
                continue
            found.append(Detection(Entity.NPC, box, 0.7))
        return found
