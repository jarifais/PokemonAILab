"""Reproduce referencias privadas usadas en la excepción de contexto uniforme."""

import hashlib
import json
from pathlib import Path

from pokemonailab.emulators import Button, Checkpoint, EmulatorMode, PyBoyEmulator
from pokemonailab.roms import locate_red
from pokemonailab.storage import LocalStorage


class ReplayEvidence:
    def __init__(self, root, rows):
        self.root = root
        self.rows = rows
        manifest = root / "replays.json"
        self.entries = {}
        self.verified = {}
        self.fingerprints = {}
        if manifest.exists():
            if manifest.is_symlink():
                raise ValueError("El manifiesto de reproducción debe ser local al corpus.")
            for entry in json.loads(manifest.read_text(encoding="utf-8-sig")):
                key = (entry["sesion"], entry["secuencia"])
                if key in self.entries:
                    raise ValueError("Reproducción duplicada para una secuencia.")
                self.entries[key] = entry

    def covers(self, key, frame):
        if key not in self.entries:
            return False
        if key not in self.verified:
            self.verified[key] = self.replay(key)
        return self.verified[key].get(frame.frame_number) == frame.sha256

    def initial_state(self, key):
        return self.fingerprints[json.dumps(key, ensure_ascii=False)]["estado"]

    def replay(self, key):
        spec = self.entries[key]
        source = LocalStorage(Path(spec["directorio"])).root
        checkpoint_file = Path(spec["checkpoint"]).resolve(strict=True)
        LocalStorage(checkpoint_file.parent)
        data = checkpoint_file.read_bytes()
        checkpoint_hash = hashlib.sha256(data).hexdigest()
        plan_file = source / "session.json"
        if plan_file.is_symlink():
            raise ValueError("El plan de reproducción debe ser local a la sesión.")
        plan_data = plan_file.read_bytes()
        metadata = json.loads(plan_data)
        anchors = [row for row in self.rows if (row.session, row.sequence) == key]
        if (not anchors or metadata["checkpoint_sha256"] != checkpoint_hash
                or any(row.checkpoint_sha256 != checkpoint_hash for row in anchors)):
            raise ValueError("La reproducción no acredita el checkpoint de toda la secuencia.")
        checkpoint = Checkpoint.from_bytes(data)
        rom = locate_red(LocalStorage(), checkpoint.rom_sha256)
        if metadata["rom_sha256"] != checkpoint.rom_sha256:
            raise ValueError("La reproducción corresponde a otra ROM.")
        wanted = {}
        captures = source / "captures.jsonl"
        if captures.is_symlink():
            raise ValueError("El índice de capturas debe ser local a la sesión.")
        capture_data = captures.read_bytes()
        for line in capture_data.splitlines():
            event = json.loads(line)
            number = event["fotograma"]
            if type(number) is not int or number <= checkpoint.frame_number or number in wanted:
                raise ValueError("Fotograma de reproducción inválido o duplicado.")
            wanted[number] = event["sha256"]
        if any(wanted.get(row.frame.frame_number) != row.frame.sha256 for row in anchors):
            raise ValueError("La reproducción no incluye todas las muestras puntuadas de la secuencia.")
        anchor_locations = {row.frame.frame_number: row.location for row in anchors}
        ordered = iter(sorted(wanted))
        next_frame = next(ordered, None)
        steps = metadata["steps"]
        if not 1 <= len(steps) <= 5000 or not 1 <= metadata["planned_frames"] <= 120000:
            raise ValueError("El plan de reproducción excede el presupuesto.")
        with PyBoyEmulator(rom.path, mode=EmulatorMode.LABORATORY,
                           expected_rom_sha256=rom.sha256) as emulator:
            emulator.restore_checkpoint(checkpoint)
            end = checkpoint.frame_number + metadata["planned_frames"]
            for step in steps:
                wait, hold = step.get("espera", 1), step.get("pulsacion", 8)
                if type(wait) is not int or type(hold) is not int or not 1 <= wait <= 3600 or not 1 <= hold <= 120:
                    raise ValueError("Duración inválida en el plan de reproducción.")
                button = Button(step["boton"]) if "boton" in step else None
                stop = emulator.frame_number + wait + (hold + 1 if button else 0)
                if stop > end:
                    raise ValueError("La reproducción excede su duración declarada.")
                if button:
                    emulator.press(button, hold)
                while next_frame is not None and next_frame <= stop:
                    if next_frame <= emulator.frame_number:
                        raise ValueError("Captura fuera de la espera causal del plan.")
                    frame = emulator.step(next_frame - emulator.frame_number)
                    if frame.sha256 != wanted[next_frame]:
                        raise ValueError("La reproducción diverge de la captura declarada.")
                    if (next_frame in anchor_locations
                            and str(emulator.read_memory(0xD363, 1)[0]) != anchor_locations[next_frame]):
                        raise ValueError("La ubicación declarada no coincide con el mapa reproducido.")
                    next_frame = next(ordered, None)
                if emulator.frame_number < stop:
                    emulator.step(stop - emulator.frame_number)
            if next_frame is not None or emulator.frame_number != end:
                raise ValueError("La reproducción no cubre todas las capturas.")
        self.fingerprints[json.dumps(key, ensure_ascii=False)] = {
            "checkpoint": checkpoint_hash, "estado": hashlib.sha256(checkpoint.state).hexdigest(),
            "plan": hashlib.sha256(plan_data).hexdigest(),
            "capturas": hashlib.sha256(capture_data).hexdigest(),
        }
        return wanted


def uniform_rgb(frame):
    color = frame.rgb[:3]
    return frame.rgb == color * (frame.width * frame.height)
