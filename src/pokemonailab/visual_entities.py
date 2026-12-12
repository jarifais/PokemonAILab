"""Reconocimiento por patrones de entidades y texto en la pantalla."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Iterable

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


def luma(frame: ScreenFrame) -> np.ndarray:
    rgb = np.frombuffer(frame.rgb, dtype=np.uint8).reshape(frame.height, frame.width, 3)
    return (rgb.astype(np.uint16) @ np.array([3, 6, 1], dtype=np.uint16) // 10).astype(np.uint8)


@dataclass(frozen=True, slots=True)
class Detection:
    entity: Entity
    box: Box
    confidence: float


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

    def observe(self, frame: ScreenFrame, *, stride: int = 2, threshold: float = 0.97) -> list[Detection]:
        if type(stride) is not int or stride < 1 or not 0 < threshold <= 1:
            raise ValueError("Paso o umbral de coincidencia inválido.")
        pixels = luma(frame).astype(np.float32)
        detections = []
        for label, template in self._templates:
            h, w = template.shape
            if h > frame.height or w > frame.width:
                continue
            windows = np.lib.stride_tricks.sliding_window_view(pixels, template.shape)
            for y in range(0, windows.shape[0], stride):
                matches = 1 - np.abs(windows[y, ::stride] - template).mean(axis=(1, 2)) / 255
                detections.extend(
                    Detection(label, Box(int(x) * stride, y, w, h), float(matches[x]))
                    for x in np.flatnonzero(matches >= threshold)
                )
        # Los sprites pueden ocupar píxeles impares y aparecer sobre fondos distintos.
        for label, template, mask in self._masked:
            if template.shape[0] > frame.height or template.shape[1] > frame.width:
                continue
            windows = np.lib.stride_tricks.sliding_window_view(pixels, template.shape)
            for y, row in enumerate(windows):
                similarity = 1 - np.abs(row[:, mask] - template[mask]).mean(axis=1) / 255
                detections.extend(
                    Detection(label, Box(int(x), y, template.shape[1], template.shape[0]), float(similarity[x]))
                    for x in np.flatnonzero(similarity >= threshold)
                )
        kept: list[Detection] = []
        for detection in sorted(detections, key=lambda item: -item.confidence):
            if all(other.entity != detection.entity or other.box.iou(detection.box) < 0.4 for other in kept):
                kept.append(detection)
        return kept


class SpanishGlyphReader:
    """Lee regiones de celdas de 8 × 8 con glifos españoles etiquetados localmente."""

    def __init__(self, examples: Iterable[tuple[str, ScreenFrame, Box]]):
        self._glyphs: dict[str, list[np.ndarray]] = {" ": [np.zeros((8, 8), dtype=bool)]}
        for character, frame, box in examples:
            if len(character) != 1 or (box.width, box.height) != (8, 8):
                raise ValueError("Se requiere un carácter y una celda de 8 × 8.")
            self._glyphs.setdefault(character, []).append(box.crop(luma(frame)) < 128)

    def read(self, frame: ScreenFrame, region: Box, *, max_errors: int = 2) -> str:
        if type(max_errors) is not int or not 0 <= max_errors <= 64:
            raise ValueError("Tolerancia de glifo no válida.")
        pixels = region.crop(luma(frame)) < 128
        if region.width % 8 or region.height % 8:
            raise ValueError("La región debe alinearse con celdas de 8 × 8.")
        lines = []
        for y in range(0, region.height, 8):
            line = ""
            for x in range(0, region.width, 8):
                glyph = pixels[y : y + 8, x : x + 8]
                distances = sorted(
                    (min(int(np.count_nonzero(glyph != example)) for example in examples), character)
                    for character, examples in self._glyphs.items()
                )
                distance, character = distances[0]
                unique = len(distances) == 1 or distances[1][0] > distance
                line += character if distance <= max_errors and unique else "�"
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
