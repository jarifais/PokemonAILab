"""Estado tipado construido exclusivamente a partir de la pantalla."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from .emulators import Button, ScreenFrame
from .perception import Observation, Scene
from .visual_entities import Box, Detection, Entity, EntityRecognizer, SpanishGlyphReader, STATUS_CODES
from .visual_fields import locate_fields
from .visual_sprites import VisualSpriteSegmenter
from .visual_terrain import TerrainObservation, TileTerrainRecognizer
from .visual_windows import WindowGeometry, battle_health_bars, battle_opponent


class Overlay(StrEnum):
    DIALOGUE = "cuadro_dialogo"
    BATTLE_COMMANDS = "comandos_combate"
    MOVE_SELECTION = "seleccion_movimientos"
    WINDOW = "recuadro"


@dataclass(frozen=True, slots=True)
class Window:
    kind: Overlay
    box: Box


@dataclass(frozen=True, slots=True)
class NumericRegion:
    name: str
    box: Box
    minimum: int
    maximum: int


@dataclass(frozen=True, slots=True)
class NumericObservation:
    name: str
    box: Box
    value: int | None


@dataclass(frozen=True, slots=True)
class TextObservation:
    name: str
    box: Box
    value: str


@dataclass(frozen=True, slots=True)
class VisualState:
    scene: Observation
    entities: tuple[Detection, ...]
    overlays: tuple[Window, ...]
    text: tuple[str, ...]
    numeric: tuple[NumericObservation, ...]
    actions: tuple[Button, ...]
    temporal: bool
    located_text: tuple[TextObservation, ...] = ()
    terrain: tuple[TerrainObservation, ...] = ()


class SceneModel(Protocol):
    def observe(self, frame: ScreenFrame) -> Observation: ...


class VisualStateReader:
    def __init__(
        self, model: SceneModel, windows: WindowGeometry, *,
        entities: EntityRecognizer | None = None, ocr: SpanishGlyphReader | None = None,
        temporal: bool = False, terrain: TileTerrainRecognizer | None = None,
        sprites: VisualSpriteSegmenter | None = None,
    ):
        self.model = model
        self.windows = windows
        self.entities = entities
        self.ocr = ocr
        self.temporal = temporal
        self.terrain = terrain
        self.sprites = sprites

    def observe(self, frame: ScreenFrame, *, numeric: tuple[NumericRegion, ...] | None = None) -> VisualState:
        scene = self.model.observe(frame)
        battle = scene.scene is Scene.BATTLE
        dialogue = Box(0, 96, 160, 48)
        boxes = self.windows.locate(frame)
        overlays = []
        actions = ()
        move_panel = Box(0, 64, 88, 40)
        # La lista de ataques puede compartir bordes con el recuadro de PP y tipo.
        has_move_panel = battle and move_panel in boxes
        command_boxes = {
            box for box in boxes if battle and box.y == 96 and box.x >= 56 and box.x + box.width == 160
        }
        if has_move_panel or command_boxes:
            actions = (Button.UP, Button.DOWN, Button.A, Button.B)
        for box in boxes:
            kind = Overlay.WINDOW
            if box == dialogue and not actions:
                kind = Overlay.DIALOGUE
            if has_move_panel and box == move_panel:
                kind = Overlay.MOVE_SELECTION
            elif box in command_boxes:
                kind = Overlay.MOVE_SELECTION if has_move_panel else Overlay.BATTLE_COMMANDS
            overlays.append(Window(kind, box))
        detections = self.entities.observe(frame) if self.entities else []
        detections = [
            item for item in detections
            if item.entity != Entity.BATTLE_POKEMON
            or (battle and (not has_move_panel or item.box.iou(move_panel) == 0))
        ]
        detections.extend(Detection(Entity.BATTLE_ELEMENT, box, 0.95)
                          for box in sorted(command_boxes, key=lambda item: (item.x, item.width)))
        if has_move_panel:
            detections.append(Detection(Entity.BATTLE_ELEMENT, move_panel, 0.95))
        if self.ocr and command_boxes and not has_move_panel:
            for label, box in (("LUCHA", Box(80, 112, 40, 8)), ("OBJ.", Box(80, 128, 32, 8)),
                               ("ESC", Box(128, 128, 24, 8))):
                if self.ocr.read(frame, box) == label:
                    detections.append(Detection(Entity.MENU_OPTION, box, 0.95))
        if self.ocr and Box(0, 0, 88, 56) in boxes and Box(32, 16, 128, 88) not in boxes:
            for label, box in (("COMPRAR", Box(16, 8, 56, 8)), ("VENDER", Box(16, 24, 48, 8))):
                if self.ocr.read(frame, box) == label:
                    detections.append(Detection(Entity.MENU_OPTION, box, 0.95))
        health = battle_health_bars(frame, scan_shift=True) if battle or scene.scene is Scene.MAP else []
        if battle and len(health) < 2:
            health = battle_health_bars(frame)
        if battle or len(health) == 2:
            detections.extend(Detection(Entity.HEALTH_BAR, box, 0.95) for box in health)
        if battle:
            opponent = battle_opponent(frame, health)
            if opponent:
                detections.append(Detection(Entity.BATTLE_POKEMON, opponent, 0.85))
            status = Box(120, 64, 24, 8)
            if (self.ocr and Box(95, 74, 50, 4) in health
                    and self.ocr.read(frame, status, max_errors=0) in STATUS_CODES):
                detections.append(Detection(Entity.STATUS_CONDITION, status, 0.95))
        detections.extend(
            Detection(Entity.DIALOGUE_BOX, window.box, 0.95)
            for window in overlays if window.kind is Overlay.DIALOGUE
        )
        has_dialogue = dialogue in boxes and not actions
        text = ()
        located_text = ()
        auto_regions = ()
        if self.ocr:
            regions, readings = locate_fields(
                frame, scene.scene, self.ocr, dialogue=has_dialogue, moves=has_move_panel, windows=boxes,
            )
            auto_regions = tuple(NumericRegion(name, box, 0, maximum) for name, box, maximum in regions)
            located_text = tuple(TextObservation(*reading) for reading in readings)
            if has_move_panel:
                detections.extend(
                    Detection(Entity.MENU_OPTION, Box(reading.box.x, reading.box.y, len(reading.value) * 8, 8), 0.9)
                    for reading in located_text
                    if reading.name == "movimiento" and reading.value[0].isalpha()
                    and all(character.isalpha() or character in " -" for character in reading.value)
                )
        if self.ocr and has_dialogue:
            text = tuple(self.ocr.read(frame, Box(8, y, 144, 8)) for y in (112, 128))
        values = tuple(
            NumericObservation(field.name, field.box, self.ocr.read_integer(
                frame, field.box, minimum=field.minimum, maximum=field.maximum,
            ) if self.ocr else None)
            for field in (auto_regions if numeric is None else numeric)
        )
        if numeric is None:
            detections.extend(
                Detection(Entity.LEVEL_INDICATOR,
                          Box(value.box.x - 8, value.box.y, 8 * (1 + len(str(value.value))), 8), 0.9)
                for value in values if value.name == "nivel" and value.value is not None
            )
        terrain = ()
        if scene.scene in (Scene.MAP, Scene.DIALOGUE):
            if self.sprites:
                actors = [hit.box for hit in detections if hit.entity in (Entity.PLAYER, Entity.NPC, Entity.ITEM)]
                detections.extend(self.sprites.observe(frame, occluded=boxes, actors=actors))
            if self.terrain:
                foreground = [hit.box for hit in detections if hit.entity in (Entity.PLAYER, Entity.NPC, Entity.ITEM)]
                terrain = self.terrain.observe(frame, occluded=[*boxes, *foreground])
                for hit in self.terrain.entities(terrain):
                    if all(other.entity != hit.entity or other.box.iou(hit.box) < 0.4 for other in detections):
                        detections.append(hit)
        return VisualState(scene, tuple(detections), tuple(overlays), text, values, actions, self.temporal,
                           located_text, terrain)
