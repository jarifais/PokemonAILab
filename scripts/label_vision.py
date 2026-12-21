"""Propone etiquetas de escena y entidades para capturas privadas de laboratorio."""

import argparse
import json
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import NamedTuple

import numpy as np

from pokemonailab.emulators import ScreenFrame
from pokemonailab.perception import Scene
from pokemonailab.storage import LocalStorage
from pokemonailab.visual_corpus import _signature
from pokemonailab.visual_entities import Box, luma
from pokemonailab.visual_windows import WindowGeometry, battle_health_bars


def _grid_fragments(frame, size, offset):
    """Devuelve la caja en pantalla y el origen del recorte dentro del patrón."""
    dx, dy = offset
    if any(type(n) is not int or not 0 <= n < size for n in (dx, dy)):
        raise ValueError(f"El desplazamiento de la cuadrícula debe estar entre 0 y {size - 1}.")
    for y in range(dy - size if dy else 0, frame.height, size):
        for x in range(dx - size if dx else 0, frame.width, size):
            left, top = max(x, 0), max(y, 0)
            box = Box(left, top, min(x + size, frame.width) - left, min(y + size, frame.height) - top)
            yield box, left - x, top - y


def _visible_cells(frame, occluded, offset):
    pixels, visible = _visible_view(frame, occluded)
    for box, ox, oy in _grid_fragments(frame, 8, offset):
        mask = box.crop(visible)
        if mask.any():
            yield box, box.crop(pixels), mask, ox, oy


class BackgroundReview:
    """Localiza celdas que requieren inspección, sin decidir si hay un NPC."""

    def __init__(self):
        self._sources = defaultdict(set)

    def add(self, frame, *, occluded=(), offset=(0, 0)):
        """Incorpora exclusivamente celdas completas de un fondo revisado."""
        key = frame.sha256
        for _, crop, mask, _, _ in _visible_cells(frame, occluded, offset):
            if crop.shape == (8, 8) and mask.all():
                self._sources[crop.tobytes()].add(key)

    def reference_counts(self, frame, *, occluded=(), offset=(0, 0)) -> dict[Box, int]:
        """Cuenta imágenes distintas que explican todos los píxeles visibles de cada celda."""
        key = frame.sha256
        tiles = list(self._sources)
        catalog = np.frombuffer(b"".join(tiles), dtype=np.uint8).reshape(-1, 8, 8)
        counts = {}
        for box, crop, mask, ox, oy in _visible_cells(frame, occluded, offset):
            if crop.shape == (8, 8) and mask.all():
                sources = self._sources.get(crop.tobytes(), ())
            else:
                parts = catalog[:, oy:oy + box.height, ox:ox + box.width]
                matches = (parts[:, mask] == crop[mask]).all(axis=1)
                # Varios patrones de una misma imagen pueden compartir el fragmento visible.
                sources = set()
                for index in np.flatnonzero(matches):
                    sources.update(self._sources[tiles[index]])
            counts[box] = len(sources) - int(key in sources)
        return counts

    def unmatched(self, frame, *, occluded=(), offset=(0, 0)):
        """Exige una misma referencia para todos los píxeles visibles de cada celda."""
        counts = self.reference_counts(frame, occluded=occluded, offset=offset)
        return [box for box, count in counts.items() if not count]


def _visible_view(frame, regions):
    pixels = luma(frame)
    mask = np.ones_like(pixels, dtype=bool)
    for region in regions:
        region.crop(mask)[:] = False
    return pixels, mask


def _visible_views(before, after, before_occluded, after_occluded):
    if (before.width, before.height) != (after.width, after.height):
        raise ValueError("Los fotogramas deben tener las mismas dimensiones.")
    return _visible_view(before, before_occluded), _visible_view(after, after_occluded)


def _terrain_grid(pixels):
    height, width = pixels.shape
    for y in range(0, height - 15, 16):
        for x in range(0, width - 15, 16):
            yield Box(x, y, 16, 16)


class BlockVisibility(NamedTuple):
    visible_pixels: int
    distinct_levels: int


def _review_blocks(frame, pixels, offset):
    if offset is None:
        for box in _terrain_grid(pixels):
            yield box, 0, 0
    else:
        yield from _grid_fragments(frame, 16, offset)


def terrain_block_visibility(frame: ScreenFrame, *, occluded=(), offset=None) -> dict[Box, BlockVisibility]:
    """Cuenta píxeles y niveles visibles. Con offset incluye los bordes recortados."""
    pixels, mask = _visible_view(frame, occluded)
    result = {}
    for box, _, _ in _review_blocks(frame, pixels, offset):
        visible = box.crop(pixels)[box.crop(mask)]
        result[box] = BlockVisibility(visible.size, np.unique(visible).size)
    return result


class InteractionOcclusion(NamedTuple):
    position: int | None
    target: int
    beyond: int | None


def interaction_occlusion(frame: ScreenFrame, position: Box, target: Box, *, occluded) -> InteractionOcclusion:
    """Cuenta por separado las oclusiones en la posición, el objetivo y la casilla posterior.

    La posición incluye las cuatro filas de la figura que sobresalen de su
    casilla. Si se recortan esas filas o la casilla posterior, el recuento
    correspondiente queda sin comprobar (None).
    """
    dx, dy = target.x - position.x, target.y - position.y
    adjacent = (abs(dx), abs(dy)) in {(16, 0), (0, 16)}
    if not adjacent or any((box.width, box.height) != (16, 16) for box in (position, target)):
        raise ValueError("Se requieren dos casillas contiguas de 16 × 16 en la misma fila o columna.")
    mask = np.zeros((frame.height, frame.width), dtype=bool)
    for box in occluded:
        box.crop(mask)[:] = True
    standing = int(position.crop(mask).sum())
    if position.y >= 4:
        standing += int(Box(position.x, position.y - 4, 16, 4).crop(mask).sum())
    beyond = Box(target.x + dx, target.y + dy, 16, 16)
    inside = 0 <= beyond.x <= frame.width - 16 and 0 <= beyond.y <= frame.height - 16
    return InteractionOcclusion(
        standing if position.y >= 4 else None,
        int(target.crop(mask).sum()),
        int(beyond.crop(mask).sum()) if inside else None,
    )


def _validate_visible_minimum(min_visible):
    if type(min_visible) is not int or not 1 <= min_visible <= 256:
        raise ValueError("El mínimo de píxeles visibles debe estar entre 1 y 256.")


def _terrain_pattern(reference, region):
    if (region.width, region.height) != (16, 16):
        raise ValueError("La referencia debe medir 16 × 16 píxeles.")
    return luma(reference, region=region)


def _overlap(frame, shift):
    dx, dy = shift
    if any(type(n) is not int for n in (dx, dy)):
        raise ValueError("El desplazamiento del fondo debe expresarse en píxeles enteros.")
    width, height = frame.width - abs(dx), frame.height - abs(dy)
    if width <= 0 or height <= 0:
        return None
    return (Box(max(-dx, 0), max(-dy, 0), width, height),
            Box(max(dx, 0), max(dy, 0), width, height))


def _merge_terrain_view(frame, ref, pixels, support, conflicts):
    other, mask = _visible_view(ref.frame, ref.occluded)
    if other.shape != pixels.shape:
        raise ValueError("Los fotogramas deben tener las mismas dimensiones.")
    overlap = _overlap(frame, ref.shift)
    if overlap is None:
        return
    source, target = overlap
    count, incoming = target.crop(support), source.crop(mask)
    current, sample = target.crop(pixels), source.crop(other)
    known = count > 0
    target.crop(conflicts)[known & incoming & (current != sample)] = True
    np.copyto(current, sample, where=incoming & ~known)
    count += incoming


def terrain_pattern_candidates(frame: ScreenFrame, patterns: dict[str, tuple[ScreenFrame, Box]], *,
                               min_visible: int, occluded=(), references=(),
                               offset=None) -> dict[Box, tuple[str, ...]]:
    """Conserva todas las referencias compatibles con cada bloque de la cuadrícula.

    El mínimo se aplica a la vista principal. Cada TerrainReference se alinea
    hacia ella y sólo puede descartar patrones. Una tupla vacía indica que
    ningún patrón explica todos los píxeles expuestos en las vistas.
    Con offset se comparan también los fragmentos de borde contra la parte
    correspondiente del patrón. Las cajas se limitan a la pantalla.
    """
    _validate_visible_minimum(min_visible)
    pixels, visible = _visible_view(frame, occluded)
    support = visible.astype(np.intp)
    conflicts = np.zeros_like(visible)
    for ref in references:
        _merge_terrain_view(frame, ref, pixels, support, conflicts)
    exposed = support > 0
    names = tuple(patterns)
    catalog = np.array([_terrain_pattern(*patterns[name]) for name in names],
                       dtype=np.uint8).reshape(-1, 16, 16)
    result = {}
    for box, ox, oy in _review_blocks(frame, pixels, offset):
        if np.count_nonzero(box.crop(visible)) < min_visible:
            continue
        if box.crop(conflicts).any():
            result[box] = ()
            continue
        mask = box.crop(exposed)
        parts = catalog[:, oy:oy + box.height, ox:ox + box.width]
        exact = np.all(parts[:, mask] == box.crop(pixels)[mask], axis=1)
        result[box] = tuple(names[i] for i in np.flatnonzero(exact))
    return result


def matching_visible_blocks(frame: ScreenFrame, reference: ScreenFrame, region: Box, *,
                            min_visible: int, occluded=()) -> dict[Box, int]:
    """Busca un bloque completo de referencia en cada posición, sin presuponer la cuadrícula.

    Devuelve cuántos píxeles visibles sostienen cada coincidencia exacta de
    luminancia. Las exclusiones sólo afectan a la imagen que se revisa.
    """
    _validate_visible_minimum(min_visible)
    pattern = _terrain_pattern(reference, region)
    pixels, visible = _visible_view(frame, occluded)
    if frame.width < 16 or frame.height < 16:
        return {}
    crops = np.lib.stride_tricks.sliding_window_view(pixels, pattern.shape)
    masks = np.lib.stride_tricks.sliding_window_view(visible, pattern.shape)
    exact = ~np.any((crops != pattern) & masks, axis=(-2, -1))
    result = {}
    for y, x in np.argwhere(exact):
        count = int(masks[y, x].sum())
        if count >= min_visible:
            result[Box(int(x), int(y), 16, 16)] = count
    return result


def _terrain_views(before, after, before_occluded, after_occluded):
    def complete_blocks(pixels, mask):
        blocks = {box: box.crop(pixels) for box in _terrain_grid(pixels) if box.crop(mask).all()}
        return pixels, mask, blocks

    old, new = _visible_views(before, after, before_occluded, after_occluded)
    return complete_blocks(*old), complete_blocks(*new)


class VisibilityMasks(NamedTuple):
    common: np.ndarray
    changed: np.ndarray
    revealed: np.ndarray


def visible_pixel_masks(before: ScreenFrame, after: ScreenFrame, *, shift=(0, 0),
                        before_occluded=(), after_occluded=(), region: Box | None = None) -> VisibilityMasks:
    """Localiza píxeles comunes, cambios de luminancia y zonas que dejan de estar tapadas.

    Las máscaras usan las coordenadas de la segunda vista. Los bordes que
    entran en pantalla al desplazarse la cámara quedan fuera de las tres.
    """
    overlap = _overlap(after, shift)
    (old, old_mask), (new, new_mask) = _visible_views(before, after, before_occluded, after_occluded)
    if region is not None:
        selected = np.zeros_like(new_mask)
        region.crop(selected)[:] = True
        new_mask &= selected
    masks = VisibilityMasks(*(np.zeros_like(new_mask) for _ in range(3)))
    if overlap is None:
        return masks
    source, target = overlap
    previous, current = source.crop(old_mask), target.crop(new_mask)
    common = previous & current
    target.crop(masks.common)[:] = common
    target.crop(masks.changed)[:] = common & (source.crop(old) != target.crop(new))
    target.crop(masks.revealed)[:] = ~previous & current
    return masks


class PixelComparison(NamedTuple):
    compared: int
    changed: int


def compare_visible_pixels(before: ScreenFrame, after: ScreenFrame, *, shift=(0, 0),
                           before_occluded=(), after_occluded=(), region: Box | None = None) -> PixelComparison:
    """Compara la luminancia común, incluso en bloques parciales. La región se sitúa en la segunda vista."""
    masks = visible_pixel_masks(before, after, shift=shift, before_occluded=before_occluded,
                                after_occluded=after_occluded, region=region)
    return PixelComparison(int(masks.common.sum()), int(masks.changed.sum()))


class TargetContext(NamedTuple):
    target: PixelComparison
    above: PixelComparison
    right: PixelComparison
    below: PixelComparison
    left: PixelComparison


def compare_target_context(before: ScreenFrame, after: ScreenFrame, before_target: Box, after_target: Box,
                           *, before_occluded=(), after_occluded=()) -> TargetContext:
    """Alinea dos motivos y contrasta por separado las cuatro casillas contiguas.

    Cada recuento excluye lo que queda fuera de una vista o tapado en ella.
    Cero píxeles comunes deja esa casilla sin comprobar.
    """
    for frame, box in ((before, before_target), (after, after_target)):
        if any(type(n) is not int for n in (box.x, box.y, box.width, box.height)):
            raise ValueError("Cada objetivo requiere píxeles enteros.")
        if (box.width, box.height) != (16, 16):
            raise ValueError("Cada objetivo debe medir 16 × 16 píxeles.")
        if not (0 <= box.x <= frame.width - 16 and 0 <= box.y <= frame.height - 16):
            raise ValueError("Objetivo fuera de la pantalla.")
    x, y = after_target.x, after_target.y
    masks = visible_pixel_masks(before, after, shift=(x - before_target.x, y - before_target.y),
                                before_occluded=before_occluded, after_occluded=after_occluded)

    def compare(col, row):
        area = np.s_[max(0, row):row + 16, max(0, col):col + 16]
        return PixelComparison(int(masks.common[area].sum()), int(masks.changed[area].sum()))

    return TargetContext(compare(x, y), compare(x, y - 16), compare(x + 16, y),
                         compare(x, y + 16), compare(x - 16, y))


class TerrainShiftEvidence(NamedTuple):
    blocks: int
    distinct_patterns: int


def terrain_shift_evidence(before: ScreenFrame, after: ScreenFrame, *, min_blocks: int,
                           before_occluded=(), after_occluded=()) -> dict[tuple[int, int], TerrainShiftEvidence]:
    """Enumera desplazamientos de bloques enteros sin discrepancias en la zona común.

    Los bloques uniformes pueden descartar un desplazamiento, pero no aportan
    evidencia a favor. Se conservan las alternativas de los fondos repetitivos.
    """
    if type(min_blocks) is not int or min_blocks < 1:
        raise ValueError("El mínimo de bloques debe ser un entero positivo.")
    (_, _, old), (_, _, new) = _terrain_views(before, after, before_occluded, after_occluded)
    targets = {box: crop.tobytes() for box, crop in new.items()}
    support = Counter()
    patterns = defaultdict(set)
    rejected = set()
    for source, crop in old.items():
        pattern = crop.tobytes()
        textured = bool(np.ptp(crop))
        for target, other in targets.items():
            shift = target.x - source.x, target.y - source.y
            if pattern != other:
                rejected.add(shift)
            elif textured:
                support[shift] += 1
                patterns[shift].add(pattern)
    return {s: TerrainShiftEvidence(n, len(patterns[s]))
            for s, n in support.items() if s not in rejected and n >= min_blocks}


def matching_terrain_shifts(before: ScreenFrame, after: ScreenFrame, *, min_blocks: int,
                            before_occluded=(), after_occluded=()) -> dict[tuple[int, int], int]:
    """Cuenta los bloques no uniformes de cada desplazamiento compatible."""
    evidence = terrain_shift_evidence(before, after, min_blocks=min_blocks,
                                      before_occluded=before_occluded, after_occluded=after_occluded)
    return {shift: match.blocks for shift, match in evidence.items()}


def compare_terrain_blocks(before: ScreenFrame, after: ScreenFrame, *, shift=(0, 0),
                           before_occluded=(), after_occluded=()) -> dict[Box, int | None]:
    """Cuenta píxeles distintos por bloque completo y visible de la segunda imagen.

    shift indica cuánto se desplazó el fondo en píxeles. None marca un bloque
    sin referencia completa en la primera imagen. No se infieren etiquetas.
    """
    dx, dy = shift
    if any(type(n) is not int for n in (dx, dy)):
        raise ValueError("El desplazamiento del fondo debe expresarse en píxeles enteros.")
    (previous, old_visible, _), (_, _, current) = _terrain_views(
        before, after, before_occluded, after_occluded
    )
    differences = {}
    for box, crop in current.items():
        source = Box(box.x - dx, box.y - dy, 16, 16)
        differences[box] = None
        if (0 <= source.x <= before.width - 16 and 0 <= source.y <= before.height - 16
                and source.crop(old_visible).all()):
            differences[box] = int(np.count_nonzero(source.crop(previous) != crop))
    return differences


class TerrainReference(NamedTuple):
    frame: ScreenFrame
    shift: tuple[int, int] = (0, 0)
    occluded: tuple[Box, ...] = ()


def _distinct_terrain_views(references, *, exclude=None):
    seen = {}
    for ref in references:
        key = ref.frame.sha256
        if key == exclude:
            continue
        regions = frozenset(ref.occluded)
        alignment = (ref.shift, regions)
        if key in seen:
            if seen[key] != alignment:
                raise ValueError("Una referencia repetida tiene desplazamientos u oclusiones incompatibles.")
            continue
        seen[key] = alignment
        yield ref._replace(occluded=tuple(regions))


class StableTerrainMasks(NamedTuple):
    comparable: np.ndarray
    changed: np.ndarray


def stable_terrain_changes(before, after, *, min_views: int = 2, require_all: bool = False) -> StableTerrainMasks:
    """Compara dos grupos de TerrainReference alineados al mismo origen.

    Cada píxel debe verse en suficientes imágenes distintas de cada grupo
    y mantener su luminancia en todas las vistas del grupo que lo exponen.
    Con require_all debe verse en todas las imágenes distintas de cada
    grupo, incluso si los grupos tienen tamaños diferentes.
    """
    if type(min_views) is not int or min_views < 2:
        raise ValueError("Se necesitan al menos dos vistas por grupo.")
    if type(require_all) is not bool:
        raise ValueError("require_all debe ser un booleano.")
    before, after = tuple(before), tuple(after)
    if not before or not after:
        raise ValueError("Se necesitan vistas antes y después.")
    frame = before[0].frame
    shape = (frame.height, frame.width)

    def stable(group):
        pixels = np.zeros(shape, dtype=np.uint8)
        support = np.zeros(shape, dtype=np.intp)
        conflicts = np.zeros(shape, dtype=bool)
        distinct = tuple(_distinct_terrain_views(group))
        for ref in distinct:
            _merge_terrain_view(frame, ref, pixels, support, conflicts)
        minimum = max(min_views, len(distinct)) if require_all else min_views
        return pixels, (support >= minimum) & ~conflicts

    old, first = stable(before)
    new, last = stable(after)
    common = first & last
    return StableTerrainMasks(common, common & (old != new))


class BlockEvidence(NamedTuple):
    matching: int
    changed: int
    unavailable: int


def compare_terrain_references(frame: ScreenFrame, references, *, occluded=()) -> dict[Box, BlockEvidence]:
    """Cuenta vistas distintas por bloque completo, con el desplazamiento desde cada vista hasta frame."""
    occluded = tuple(occluded)
    visibility = terrain_block_visibility(frame, occluded=occluded)
    counts = {box: BlockEvidence(0, 0, 0) for box, info in visibility.items() if info.visible_pixels == 256}
    for ref in _distinct_terrain_views(references, exclude=frame.sha256):
        differences = compare_terrain_blocks(ref.frame, frame, shift=ref.shift,
                                             before_occluded=ref.occluded, after_occluded=occluded)
        for box, difference in differences.items():
            matching, changed, unavailable = counts[box]
            if difference is None:
                unavailable += 1
            elif difference:
                changed += 1
            else:
                matching += 1
            counts[box] = BlockEvidence(matching, changed, unavailable)
    return counts


class TerrainVariation(NamedTuple):
    blocks: tuple[Box, ...]
    states: tuple[int, ...]


def terrain_variations(frame: ScreenFrame, references, *, occluded=()) -> list[TerrainVariation]:
    """Agrupa bloques que muestran la misma secuencia exacta de texturas.

    Se conserva el orden de las vistas, incluidas las repeticiones. Sólo se
    comparan bloques completos en todas ellas. Los estados son locales al grupo.
    """
    pixels, visible = _visible_view(frame, occluded)
    sequences = {b: [b.crop(pixels).tobytes()] for b in _terrain_grid(pixels) if b.crop(visible).all()}
    for ref in references:
        dx, dy = ref.shift
        if any(type(n) is not int for n in (dx, dy)):
            raise ValueError("El desplazamiento del fondo debe expresarse en píxeles enteros.")
        other, mask = _visible_view(ref.frame, ref.occluded)
        if other.shape != pixels.shape:
            raise ValueError("Los fotogramas deben tener las mismas dimensiones.")
        for box in list(sequences):
            source = Box(box.x - dx, box.y - dy, 16, 16)
            if (0 <= source.x <= frame.width - 16 and 0 <= source.y <= frame.height - 16
                    and source.crop(mask).all()):
                sequences[box].append(source.crop(other).tobytes())
            else:
                del sequences[box]

    groups = defaultdict(list)
    for box, sequence in sequences.items():
        if len(set(sequence)) > 1:
            groups[tuple(sequence)].append(box)
    changes = []
    for sequence, boxes in groups.items():
        ids = {}
        states = tuple(ids.setdefault(texture, len(ids)) for texture in sequence)
        changes.append(TerrainVariation(tuple(boxes), states))
    return changes


def classify(frame, windows, battle):
    boxes = windows.locate(frame)
    bars = battle_health_bars(frame)
    dialogue = Box(0, 96, 160, 48)
    menu = any(box != dialogue for box in boxes)
    if battle and bars:
        return Scene.BATTLE
    if menu:
        return Scene.MENU
    if dialogue in boxes and not battle:
        return Scene.DIALOGUE
    # Una imagen sin recuadro puede ser un mapa, un fundido u otra pantalla.
    # Se conserva como propuesta para muestreo y revisión.
    pixels = luma(frame)
    if not battle and pixels.std() >= 26 and min((pixels < 224).mean(), (pixels > 24).mean()) >= 0.1:
        return Scene.MAP
    return Scene.UNKNOWN


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("runs", type=Path, nargs="+")
    parser.add_argument("--data-dir", type=Path)
    args = parser.parse_args()
    storage = LocalStorage(args.data_dir)
    reference = ScreenFrame(0, 160, 144, args.reference.read_bytes())
    windows = WindowGeometry(reference, Box(0, 96, 160, 48))
    output = Path(tempfile.mkdtemp(prefix="proposals-", dir=storage.directory("vision")))
    counts = Counter()
    signatures = set()
    with (output / "proposals.jsonl").open("x", encoding="utf-8") as manifest:
        for run in args.runs:
            base = LocalStorage(run).root
            with (base / "captures.jsonl").open(encoding="utf-8") as captures:
                for line in captures:
                    row = json.loads(line)
                    if "archivo" not in row:
                        continue
                    file = (base / row["archivo"]).resolve()
                    if file.parent != base or file.suffix != ".rgb":
                        raise ValueError("Captura fuera de su sesión.")
                    frame = ScreenFrame(row["fotograma"], 160, 144, file.read_bytes())
                    if frame.sha256 != row["sha256"]:
                        raise ValueError(f"Hash inválido en {file.name}.")
                    signature = _signature(frame)
                    if any((signature ^ other).bit_count() <= 6 for other in signatures):
                        continue
                    signatures.add(signature)
                    lab = row["referencia_laboratorio"]
                    scene = classify(frame, windows, lab["estado_combate"][5] in (1, 2))
                    counts[scene] += 1
                    manifest.write(json.dumps({
                        "archivo": str(file), "sha256": frame.sha256, "sesion": base.name,
                        "secuencia": f"{base.name}-{row['secuencia']}", "fotograma": frame.frame_number,
                        "ubicacion": lab["mapa"], "propuesta": scene, "revisada": False,
                    }) + "\n")
    print(json.dumps({"directorio": str(output), "propuestas": counts}))


if __name__ == "__main__":
    main()
