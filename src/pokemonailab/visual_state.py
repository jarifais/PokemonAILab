"""Estado tipado construido exclusivamente a partir de la pantalla."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

import numpy as np

from .emulators import Button, ScreenFrame
from .perception import Observation, Scene
from .visual_entities import (
    PLAYER_BOX, STATUS_CODES, Box, Detection, Entity, EntityRecognizer, SpanishGlyphReader, luma,
)
from .visual_fields import DialogueReading, locate_fields, read_dialogue, split_opponent_level
from .visual_sprites import VisualSpriteSegmenter
from .visual_terrain import ENTITY_BY_TERRAIN, TerrainObservation, TileTerrainRecognizer
from .visual_windows import (
    COMMAND_PANEL, ITEM_LIST, MOVE_INFO, MOVE_LIST, PC_QUANTITY, SHOP_QUANTITY, WindowGeometry,
    battle_back_sprite, battle_health_bars, battle_opponent, battle_team_option, diagonal_wipe_regions,
    stats_health_bar,
)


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
    dialogue_continuation: Box | None = None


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
        health = battle_health_bars(frame, scan_shift=True) if battle or scene.scene is Scene.MAP else []
        # Sólo el par de contornos completos permite trasladar los campos del HUD.
        dx, dy = (health[0].x - 31, health[0].y - 18) if len(health) == 2 else (0, 0)
        dialogue_offset = (0, 0)
        if battle and (dx or dy) and isinstance(self.windows, WindowGeometry):
            shifted = self.windows.shifted_dialogue(frame, dx, dy)
            if shifted is not None and (not boxes or boxes == [shifted]):
                dialogue = shifted
                dialogue_offset = (dx, dy)
                boxes = [shifted]
        overlays = []
        actions = ()
        has_move_panel = battle and MOVE_INFO in boxes
        command_boxes = {
            box for box in boxes if battle and box.y == 96 and box.x >= 56 and box.x + box.width == 160
        }
        if (battle and not has_move_panel and not command_boxes and boxes == [dialogue]
                and dialogue_offset == (0, 0) and isinstance(self.windows, WindowGeometry)
                and self.windows.partial_commands(frame)):
            boxes.append(COMMAND_PANEL)
            command_boxes.add(COMMAND_PANEL)
        if has_move_panel:
            actions = (Button.UP, Button.DOWN, Button.A, Button.B)
        elif command_boxes:
            actions = (Button.UP, Button.DOWN, Button.LEFT, Button.RIGHT, Button.A, Button.B)
        for box in boxes:
            kind = Overlay.WINDOW
            if box == dialogue and not actions:
                kind = Overlay.DIALOGUE
            if has_move_panel and box in (MOVE_INFO, MOVE_LIST):
                kind = Overlay.MOVE_SELECTION
            elif box in command_boxes:
                kind = Overlay.MOVE_SELECTION if has_move_panel else Overlay.BATTLE_COMMANDS
            overlays.append(Window(kind, box))
        has_dialogue = dialogue in boxes and not actions
        partial_menu = scene.scene is Scene.MENU and has_dialogue and Box(0, 0, 160, 144) not in boxes
        wipe = diagonal_wipe_regions(luma(frame)) if scene.scene is Scene.TRANSITION else ()
        map_visible = scene.scene in (Scene.MAP, Scene.DIALOGUE) or partial_menu or bool(wipe)
        map_occlusions = [*boxes, *wipe]
        shop = Box(0, 0, 88, 56)
        selecting_quantity = SHOP_QUANTITY in boxes or PC_QUANTITY in boxes
        parent_covered = ITEM_LIST in boxes or selecting_quantity

        exposed = None
        if self.entities and map_visible and map_occlusions:
            exposed = np.ones((frame.height, frame.width), dtype=bool)
            for box in map_occlusions:
                box.crop(exposed)[:] = False

        def visible_template(item, mask=None):
            if item.entity == Entity.MENU_OPTION and not battle and parent_covered:
                # La lista se solapa con el menú original. Distinguir las filas
                # por su inicio para conservar los artículos seleccionables.
                b = item.box
                if b.iou(shop) and (b.x < ITEM_LIST.x or b.y < ITEM_LIST.y):
                    return False
                # El diálogo puede repetir el nombre y tapar el borde de la lista.
                # Limitar el filtro a la columna de nombres permite otras respuestas.
                list_option = b.x == ITEM_LIST.x + 16 and b.iou(ITEM_LIST) > 0
                if selecting_quantity and (list_option or (has_dialogue and b.iou(dialogue))):
                    return False
            if item.entity == Entity.BATTLE_POKEMON:
                return battle and (not has_move_panel or item.box.iou(MOVE_INFO) == 0)
            if item.entity == Entity.PLAYER or item.entity in ENTITY_BY_TERRAIN.values():
                if exposed is None:
                    return map_visible
                # Sólo cuentan los píxeles de la plantilla fuera de las ventanas y del barrido.
                visible = item.box.crop(exposed)
                return bool(visible.any() if mask is None else (visible & mask).any())
            return True

        if isinstance(self.entities, EntityRecognizer):
            detections = self.entities.observe(frame, accept=visible_template)
        else:
            candidates = self.entities.observe(frame) if self.entities else []
            detections = [item for item in candidates if visible_template(item)]

        def add_visible(entity, box, confidence=0.95):
            if not any(hit.entity == entity and hit.box.iou(box) >= 0.4 for hit in detections):
                detections.append(Detection(entity, box, confidence))

        for window in overlays:
            if window.kind in (Overlay.MOVE_SELECTION, Overlay.BATTLE_COMMANDS):
                add_visible(Entity.BATTLE_ELEMENT, window.box)
        if self.ocr and command_boxes and not has_move_panel:
            complete = COMMAND_PANEL in command_boxes
            for label, box in (("LUCHA", Box(80, 112, 40, 8)), ("OBJ.", Box(80, 128, 32, 8)),
                               ("ESC", Box(128, 128, 24, 8))):
                if self.ocr.read(frame, box) == label:
                    add_visible(Entity.MENU_OPTION, box)
                else:
                    complete = False
            if complete:
                team = battle_team_option(frame)
                if team is not None:
                    add_visible(Entity.MENU_OPTION, team, 0.9)
        if self.ocr and shop in boxes and not parent_covered:
            for label, y in (("COMPRAR", 8), ("VENDER", 24), ("¡ADIÓS!", 40)):
                box = Box(16, y, len(label) * 8, 8)
                if self.ocr.read(frame, box) == label:
                    add_visible(Entity.MENU_OPTION, box)
        if battle and len(health) < 2:
            health = battle_health_bars(frame)
        if battle or len(health) == 2:
            detections.extend(Detection(Entity.HEALTH_BAR, box, 0.95) for box in health)
        elif scene.scene is Scene.MENU:
            bar = stats_health_bar(frame)
            if bar is not None:
                add_visible(Entity.HEALTH_BAR, bar)
                status = Box(128, 48, 24, 8)
                if (self.ocr and self.ocr.read(frame, Box(72, 48, 48, 8), max_errors=0) == "ESTADO"
                        and self.ocr.read(frame, status, max_errors=0) in STATUS_CODES):
                    add_visible(Entity.STATUS_CONDITION, status)
            # La página de experiencia muestra el nivel siguiente. Su indicador
            # es visible, pero el número no representa el nivel actual.
            elif (self.ocr and self.ocr.read(frame, Box(72, 24, 80, 8), max_errors=0) == "PUNTOS EXP"
                  and self.ocr.read(frame, Box(72, 40, 72, 8), max_errors=0) == "SIG.NIVEL"
                  and self.ocr.read(frame, Box(120, 48, 8, 8), max_errors=0) == "A"
                  and self.ocr.read(frame, Box(128, 48, 8, 8), max_errors=0) in ("�", ":")):
                target = self.ocr.read_integer(frame, Box(136, 48, 16, 8), minimum=1, maximum=100)
                if target is not None:
                    add_visible(Entity.LEVEL_INDICATOR, Box(128, 48, 8 * (1 + len(str(target))), 8), 0.9)
        player_status = False
        if battle:
            opponent = battle_opponent(frame, health)
            if opponent:
                add_visible(Entity.BATTLE_POKEMON, opponent, 0.85)
            if not has_move_panel:
                back = battle_back_sprite(frame, health)
                if back:
                    add_visible(Entity.BATTLE_POKEMON, back, 0.85)
            status = Box(120 + dx, 64 + dy, 24, 8)
            if (self.ocr and Box(95 + dx, 74 + dy, 50, 4) in health
                    and self.ocr.read(frame, status, max_errors=0) in STATUS_CODES):
                player_status = True
                detections.append(Detection(Entity.STATUS_CONDITION, status, 0.95))
        detections.extend(
            Detection(Entity.DIALOGUE_BOX, window.box, 0.95)
            for window in overlays if window.kind is Overlay.DIALOGUE
        )
        panel = read_dialogue(frame, self.ocr, dialogue_offset) if has_dialogue else DialogueReading()
        text = tuple(line for _, line in panel.lines)
        located_text = ()
        auto_regions = ()
        if self.ocr:
            regions, readings = locate_fields(
                frame, scene.scene, self.ocr, dialogue=panel, moves=has_move_panel, windows=boxes,
                hud_offset=(dx, dy), player_status=player_status, health_bars=health,
            )
            auto_regions = tuple(NumericRegion(name, box, 0, maximum) for name, box, maximum in regions)
            located_text = tuple(TextObservation(*reading) for reading in readings)
            if has_move_panel:
                for reading in located_text:
                    if (reading.name == "movimiento" and reading.value[0].isalpha()
                            and all(c.isalpha() or c in " -" for c in reading.value)):
                        box = Box(reading.box.x, reading.box.y, len(reading.value) * 8, 8)
                        add_visible(Entity.MENU_OPTION, box, 0.9)

        numbers = []
        for field in (auto_regions if numeric is None else numeric):
            value = self.ocr.read_integer(
                frame, field.box, minimum=field.minimum, maximum=field.maximum,
            ) if self.ocr else None
            split = False
            if (value is None and numeric is None and battle and dx and field.name == "nivel"
                    and field.box == Box(40 + dx, 8, 16, 8)):
                value = split_opponent_level(frame, self.ocr, dx)
                split = value is not None
            numbers.append(NumericObservation(field.name, field.box, value))
            if numeric is None and field.name == "nivel" and value is not None:
                # La caja de la entidad abarca las dos posiciones del indicador.
                left = field.box.x - 8 - (max(dx, 0) if split else 0)
                width = 8 * (1 + len(str(value))) + (abs(dx) if split else 0)
                detections.append(Detection(Entity.LEVEL_INDICATOR, Box(left, field.box.y, width, 8), 0.9))
        values = tuple(numbers)
        terrain = ()
        if map_visible:
            actors = [hit.box for hit in detections if hit.entity in (Entity.PLAYER, Entity.NPC, Entity.ITEM)]
            if (isinstance(self.entities, EntityRecognizer)
                    and not any(hit.entity == Entity.PLAYER for hit in detections)
                    and not any(PLAYER_BOX.iou(box) for box in (*boxes, *actors))):
                player = self.entities.player_in_grass(frame, wipe_visible=exposed if wipe else None)
                if player:
                    detections.append(player)
                    actors.append(player.box)
            if self.terrain:
                terrain = self.terrain.observe(frame, occluded=[*map_occlusions, *actors])
            if self.sprites:
                # Un bloque completo del catálogo explica los píxeles mejor que
                # una silueta residual. Una celda suelta puede ser parte de un NPC.
                blocks = [item.box for item in terrain if item.box.width == 16]
                sprites = self.sprites.observe(frame, occluded=[*map_occlusions, *blocks], actors=actors)
                detections.extend(sprites)
                if sprites:
                    terrain = tuple(item for item in terrain
                                    if not any(item.box.iou(hit.box) for hit in sprites))
            if isinstance(self.terrain, TileTerrainRecognizer):
                terrain = self.terrain.recover_doors(frame, terrain, detections, occluded=map_occlusions)
            if self.terrain:
                for hit in self.terrain.entities(terrain):
                    if all(other.entity != hit.entity or other.box.iou(hit.box) < 0.4 for other in detections):
                        detections.append(hit)
        return VisualState(scene, tuple(detections), tuple(overlays), text, values, actions, self.temporal,
                           located_text, terrain, dialogue_continuation=panel.continuation)
