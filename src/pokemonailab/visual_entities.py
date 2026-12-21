"""Reconocimiento por patrones de entidades y texto en la pantalla."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Callable, Iterable

import numpy as np

from .emulators import ScreenFrame


class Entity(StrEnum):
    PLAYER = "personaje"
    NPC = "npc"
    OBSTACLE = "obstaculo"
    DOOR = "puerta"
    PATH = "camino"
    DIALOGUE_BOX = "cuadro_dialogo"
    MENU_OPTION = "opcion_menu"
    BATTLE_ELEMENT = "elemento_combate"
    ITEM = "objeto"
    BATTLE_POKEMON = "pokemon_en_combate"
    HEALTH_BAR = "barra_salud"
    LEVEL_INDICATOR = "indicador_nivel"
    STATUS_CONDITION = "estado_alterado"
    INTERACTIVE = "elemento_interactivo"


STATUS_CODES = frozenset({"DOR", "ENV", "QUE", "CON", "PAR"})


@dataclass(frozen=True, slots=True)
class Box:
    x: int
    y: int
    width: int
    height: int

    def crop(self, pixels: np.ndarray) -> np.ndarray:
        if (
            self.x < 0 or self.y < 0 or self.width < 1 or self.height < 1
            or self.y + self.height > pixels.shape[0] or self.x + self.width > pixels.shape[1]
        ):
            raise ValueError("Región fuera de la pantalla.")
        return pixels[self.y : self.y + self.height, self.x : self.x + self.width]

    def iou(self, other: "Box") -> float:
        w = max(0, min(self.x + self.width, other.x + other.width) - max(self.x, other.x))
        h = max(0, min(self.y + self.height, other.y + other.height) - max(self.y, other.y))
        intersection = w * h
        return intersection / (self.width * self.height + other.width * other.height - intersection)


def luma(frame: ScreenFrame, *, region: Box | None = None) -> np.ndarray:
    rgb = np.frombuffer(frame.rgb, dtype=np.uint8).reshape(frame.height, frame.width, 3)
    if region is not None:
        rgb = region.crop(rgb)
    return (rgb.astype(np.uint16) @ np.array([3, 6, 1], dtype=np.uint16) // 10).astype(np.uint8)


@dataclass(frozen=True, slots=True)
class Detection:
    entity: Entity
    box: Box
    confidence: float


PLAYER_BOX = Box(64, 60, 16, 16)


def _masked_matches(pixels, template, mask, threshold):
    """Acota la similitud con una muestra y verifica todos los píxeles de cada candidato."""
    windows = np.lib.stride_tricks.sliding_window_view(pixels, template.shape)
    rows, cols = np.nonzero(mask)
    count = len(rows)
    sample = np.linspace(0, count - 1, min(24, count), dtype=np.intp)
    sy, sx = rows[sample], cols[sample]
    errors = windows[:, :, sy, sx]
    errors -= template[sy, sx]
    np.abs(errors, out=errors)
    # Los errores restantes son no negativos. Dividir por el tamaño total
    # de la máscara da la mejor puntuación aún posible en cada posición.
    upper = 1 - errors.sum(axis=-1) / count / 255
    ys, xs = np.nonzero(upper >= threshold)
    if len(sample) == count:
        yield from zip(ys, xs, upper[ys, xs])
        return

    # Limitar las copias de ventanas incluso en fondos muy repetitivos.
    batch = max(1, 65536 // template.size)
    target = template[mask]
    for start in range(0, len(ys), batch):
        y, x = ys[start:start+batch], xs[start:start+batch]
        candidates = windows[y, x][:, mask]
        scores = 1 - np.abs(candidates - target).mean(axis=1) / 255
        accepted = scores >= threshold
        yield from zip(y[accepted], x[accepted], scores[accepted])


class EntityRecognizer:
    def __init__(
        self, examples: Iterable[tuple[Entity, ScreenFrame, Box]], *,
        masked: Iterable[tuple[Entity, ScreenFrame, Box, bytes]] = (),
    ):
        self._templates = [(label, box.crop(luma(frame)).astype(np.float32)) for label, frame, box in examples]
        self._masked = []
        for label, frame, box, mask in masked:
            target = box.crop(luma(frame)).astype(np.float32)
            if len(mask) != target.size or not any(mask):
                raise ValueError("Máscara vacía o con dimensiones incompatibles.")
            foreground = np.frombuffer(mask, dtype=np.uint8).reshape(target.shape) != 0
            self._masked.append((label, target, foreground))

    def player_in_grass(self, frame: ScreenFrame, *, wipe_visible: np.ndarray | None = None) -> Detection | None:
        """Contrasta las poses del jugador con una franja de hierba que tapa el cuerpo."""
        if (frame.width, frame.height) != (160, 144):
            return None
        poses = [(template, mask) for label, template, mask in self._masked
                 if label == Entity.PLAYER and mask.shape == (16, 16)]
        if not poses:
            return None
        pixels = luma(frame)
        player = PLAYER_BOX.crop(pixels)
        if wipe_visible is not None:
            exposed = PLAYER_BOX.crop(wipe_visible)
            if not exposed[:12].all():
                return None
        strip = player[8:12]
        # La hierba interrumpe el cuerpo con una textura, no con una banda lisa.
        if np.count_nonzero(strip[:, 1:] != strip[:, :-1]) < 16:
            return None
        for template, mask in poses:
            matches = (player == template) & mask
            if (mask[:8].sum() < 64 or not np.array_equal(matches[:8], mask[:8])
                    or not np.ptp(player[:8][mask[:8]])):
                continue
            if np.count_nonzero(mask[8:12] & ~matches[8:12]) < 16:
                continue
            # Buscar la misma textura en otro bloque de la cuadrícula del mapa.
            blocks = pixels.reshape(9, 16, 10, 16).transpose(0, 2, 1, 3)
            offset = (PLAYER_BOX.y + 8) % 16
            scores = (blocks[:, :, offset:offset+4] == strip).mean(axis=(2, 3))
            scores[(PLAYER_BOX.y + 8) // 16, PLAYER_BOX.x // 16] = 0
            if wipe_visible is not None:
                regions = wipe_visible.reshape(9, 16, 10, 16).transpose(0, 2, 1, 3)
                scores[~regions[:, :, offset:offset+8].all(axis=(2, 3))] = 0
            best = scores.max()
            if best < 0.8:
                continue
            if wipe_visible is not None and not exposed[12:].any():
                # El barrido tapa los pies. Sólo corroboran la pose la cabeza
                # completa y la textura de hierba repetida fuera del barrido.
                return Detection(Entity.PLAYER, PLAYER_BOX, 0.8)
            # Ante un empate, cada fondo plausible debe dejar visibles los pies.
            backgrounds = blocks[scores == best][:, offset+4:offset+8]
            visible = matches[12:] & (player[12:] != backgrounds)
            if wipe_visible is not None:
                visible &= exposed[12:]
            if visible.sum(axis=(1, 2)).min() >= 8:
                return Detection(Entity.PLAYER, PLAYER_BOX, 0.9)
        return None

    def observe(
        self, frame: ScreenFrame, *, stride: int = 2, threshold: float = 0.97,
        accept: Callable[[Detection, np.ndarray | None], bool] | None = None,
    ) -> list[Detection]:
        if type(stride) is not int or stride < 1 or not 0 < threshold <= 1:
            raise ValueError("Paso o umbral de coincidencia inválido.")
        pixels = luma(frame).astype(np.float32)
        detections = []

        def consider(hit, mask=None):
            # Una coincidencia oculta no debe desplazar a otra visible al eliminar solapamientos.
            if accept is None or accept(hit, mask):
                detections.append(hit)

        for label, template in self._templates:
            h, w = template.shape
            if h > frame.height or w > frame.width:
                continue
            windows = np.lib.stride_tricks.sliding_window_view(pixels, template.shape)
            for y in range(0, windows.shape[0], stride):
                matches = 1 - np.abs(windows[y, ::stride] - template).mean(axis=(1, 2)) / 255
                for x in np.flatnonzero(matches >= threshold):
                    consider(Detection(label, Box(int(x) * stride, y, w, h), float(matches[x])))
        # Los sprites pueden ocupar píxeles impares y aparecer sobre fondos distintos.
        for label, template, mask in self._masked:
            if template.shape[0] > frame.height or template.shape[1] > frame.width:
                continue
            # La máscara de un objeto puede cubrir sólo unos pocos trazos de
            # un NPC. Una coincidencia parcial ocultaría al actor al segmentar.
            required = 1.0 if label is Entity.ITEM else threshold
            for y, x, score in _masked_matches(pixels, template, mask, required):
                box = Box(int(x), int(y), template.shape[1], template.shape[0])
                consider(Detection(label, box, float(score)), mask)
        kept: list[Detection] = []
        for detection in sorted(detections, key=lambda item: -item.confidence):
            if all(other.entity != detection.entity or other.box.iou(detection.box) < 0.4 for other in kept):
                kept.append(detection)
        return kept


DEFAULT_GLYPH_ERRORS = 2


def glyph_code(glyph: np.ndarray) -> int:
    """Codifica la máscara binaria de una celda para comparar sus 64 píxeles."""
    return int.from_bytes(np.packbits(glyph).tobytes(), "big")


class SpanishGlyphReader:
    """Lee regiones de celdas de 8 × 8 con glifos españoles etiquetados localmente."""

    def __init__(self, examples: Iterable[tuple[str, ScreenFrame, Box]]):
        self._glyphs: dict[int, str] = {0: " "}
        self._labels: set[str] = set()
        for character, frame, box in examples:
            if len(character) != 1 or (box.width, box.height) != (8, 8):
                raise ValueError("Se requiere un carácter y una celda de 8 × 8.")
            code = glyph_code(luma(frame, region=box) < 128)
            self._labels.add(character)
            if self._glyphs.setdefault(code, character) != character:
                self._glyphs[code] = "�"

    def _recognize(self, code: int, max_errors: int) -> str:
        if code in self._glyphs or max_errors == 0:
            return self._glyphs.get(code, "�")
        best, result = max_errors + 1, "�"
        for reference, character in self._glyphs.items():
            distance = (code ^ reference).bit_count()
            if distance < best:
                best, result = distance, character
            elif distance == best and character != result:
                # El empate entre variantes de la misma letra sí permite leerla.
                result = "�"
        return result

    def has_reference(self, character: str) -> bool:
        """Indica si se proporcionó la etiqueta, incluso cuando su forma es ambigua."""
        return character in self._labels

    def exact_characters(self) -> frozenset[str]:
        """Devuelve los caracteres con alguna máscara exacta y sin colisión."""
        return frozenset(character for character in self._glyphs.values() if character != "�")

    def is_shared_enye(self, frame: ScreenFrame, cell: Box) -> bool:
        """Comprueba si la Ñ exacta usa el cuerpo de la n y carece de variante minúscula."""
        if (cell.width, cell.height) != (8, 8) or "ñ" in self._glyphs.values():
            return False
        ink = luma(frame, region=cell) < 128
        if self._glyphs.get(glyph_code(ink)) != "Ñ" or not ink[0].any() or not ink[1].any():
            return False
        # La virgulilla ocupa las dos primeras filas. Las seis restantes
        # deben coincidir exactamente con la referencia de la n sin tilde.
        ink[:2] = False
        return self._glyphs.get(glyph_code(ink)) == "n"

    def read(self, frame: ScreenFrame, region: Box, *, max_errors: int = DEFAULT_GLYPH_ERRORS) -> str:
        if type(max_errors) is not int or not 0 <= max_errors <= 64:
            raise ValueError("Tolerancia de glifo no válida.")
        pixels = luma(frame, region=region) < 128
        if region.width % 8 or region.height % 8:
            raise ValueError("La región debe alinearse con celdas de 8 × 8.")
        lines = []
        for y in range(0, region.height, 8):
            line = ""
            for x in range(0, region.width, 8):
                code = glyph_code(pixels[y : y + 8, x : x + 8])
                line += self._recognize(code, max_errors)
            lines.append(line.rstrip())
        return "\n".join(lines)

    def read_integer(self, frame: ScreenFrame, region: Box, *, minimum: int, maximum: int) -> int | None:
        if region.height != 8 or minimum > maximum:
            raise ValueError("Campo numérico de una línea o rango no válido.")
        text = self.read(frame, region, max_errors=0).strip()
        if not text or not text.isascii() or not text.isdecimal():
            return None
        value = int(text)
        return value if minimum <= value <= maximum else None


def _edit_distance(actual, expected) -> int:
    row = list(range(len(expected) + 1))
    for i, a in enumerate(actual, 1):
        next_row = [i]
        for j, b in enumerate(expected, 1):
            next_row.append(min(row[j] + 1, next_row[-1] + 1, row[j-1] + (a != b)))
        row = next_row
    return row[-1]


def text_metrics(samples: Iterable[tuple[str, str]], numeric: Iterable[tuple[int | None, int]]) -> dict:
    pairs = list(samples)
    fields = list(numeric)
    characters = sum(len(expected) for _, expected in pairs)
    words = sum(len(expected.split()) for _, expected in pairs)
    return {
        "character_error_rate": (
            sum(_edit_distance(actual, expected) for actual, expected in pairs) / characters
            if characters else None
        ),
        "word_error_rate": (
            sum(_edit_distance(actual.split(), expected.split()) for actual, expected in pairs) / words
            if words else None
        ),
        "numeric_accuracy": sum(actual == expected for actual, expected in fields) / len(fields) if fields else None,
        "numeric_abstentions": sum(actual is None for actual, _ in fields),
        "numeric_incorrect": sum(actual is not None and actual != expected for actual, expected in fields),
        "characters": characters, "words": words, "numeric_fields": len(fields),
    }


def entity_metrics(
    samples: Iterable[tuple[Iterable[Detection], Iterable[tuple[Entity, Box]]]],
    *, minimum_iou: float = 0.5,
) -> dict[Entity, dict[str, int | float | None]]:
    """Evalúa detecciones por categoría frente a anotaciones exhaustivas."""
    if not 0 < minimum_iou <= 1:
        raise ValueError("El umbral IoU debe estar en (0, 1].")
    counts = {label: [0, 0, 0] for label in Entity}
    for predictions, annotations in samples:
        pending = list(annotations)
        for prediction in sorted(predictions, key=lambda item: -item.confidence):
            overlap, best = max(
                ((prediction.box.iou(box), index) for index, (label, box) in enumerate(pending)
                 if label == prediction.entity),
                default=(0.0, -1),
            )
            if overlap >= minimum_iou:
                pending.pop(best)
                counts[prediction.entity][0] += 1
            else:
                counts[prediction.entity][1] += 1
        for label, _ in pending:
            counts[label][2] += 1
    return {
        label: {
            "tp": tp, "fp": fp, "fn": fn,
            "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / (tp + fn) if tp + fn else None,
        }
        for label, (tp, fp, fn) in counts.items()
    }
