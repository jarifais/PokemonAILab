import hashlib
import os
from concurrent.futures import ThreadPoolExecutor

import pytest

from pokemonailab import roms
from pokemonailab.roms import import_rom, locate_red
from pokemonailab.storage import LocalStorage


def _gb_header(title=b"LAB HEADER", colour_flag=0):
    data = bytearray(32_768)
    data[0x134:0x134 + len(title)] = title
    data[0x143] = colour_flag
    data[0x14D] = (-sum(data[0x134:0x14D]) - 25) & 0xFF
    return data


def test_concurrent_imports_deduplicate_and_leave_source_untouched(tmp_path):
    source = tmp_path / "export.GB"
    data = _gb_header()
    source.write_bytes(data)
    save = source.with_suffix(".sav")
    save.write_bytes(b"datos de prueba")
    storage = LocalStorage(tmp_path / "library")

    with ThreadPoolExecutor(max_workers=4) as executor:
        copies = list(executor.map(lambda _: import_rom(storage, source), range(8)))

    saved = copies[0]
    assert all(copied == saved for copied in copies)
    assert saved.sha256 == hashlib.sha256(data).hexdigest()
    assert (saved.title, saved.system, saved.size_bytes) == ("LAB HEADER", "GB", len(data))
    assert list(storage.directory("roms").iterdir()) == [saved.path]
    assert saved.path.read_bytes() == source.read_bytes() == data
    assert save.read_bytes() == b"datos de prueba"


@pytest.mark.skipif(os.name != "nt", reason="El fallo de uso compartido se observó en Windows.")
@pytest.mark.parametrize("transient", [True, False])
def test_deduplication_handles_windows_read_contention(tmp_path, monkeypatch, transient):
    source = tmp_path / "export.gb"
    data = _gb_header()
    source.write_bytes(data)
    storage = LocalStorage(tmp_path / "library")
    saved = import_rom(storage, source)
    read_rom = roms._read_rom
    reads = 0

    def contended_read(path):
        nonlocal reads
        if path == saved.path:
            reads += 1
            if reads == 1 or not transient:
                raise PermissionError(13, "Acceso denegado", path)
        return read_rom(path)

    monkeypatch.setattr(roms, "_read_rom", contended_read)
    if transient:
        assert import_rom(storage, source) == saved
        assert reads == 2
    else:
        with pytest.raises(PermissionError):
            import_rom(storage, source)
        assert reads == 5
    assert saved.path.read_bytes() == source.read_bytes() == data


def test_imports_gbc_and_gba_without_emulating(tmp_path):
    storage = LocalStorage(tmp_path / "library")
    gbc = tmp_path / "export.gbc"
    gbc.write_bytes(_gb_header(colour_flag=0xC0))
    assert import_rom(storage, gbc).system == "GBC"

    gba = tmp_path / "export.gba"
    data = bytearray(0xC0)
    data[0xA0:0xA3] = b"LAB"
    data[0xB2] = 0x96
    data[0xBD] = (-sum(data[0xA0:0xBD]) - 0x19) & 0xFF
    gba.write_bytes(data)
    imported = import_rom(storage, gba)
    assert (imported.system, imported.title, imported.path.suffix) == ("GBA", "LAB", ".gba")


@pytest.mark.parametrize("case, message", [("size", "Tamaño"), ("checksum", "comprobación"), ("extension", "Playback")])
def test_rejects_bad_inputs_without_publishing_a_copy(tmp_path, case, message):
    source = tmp_path / ("wrong.zip" if case == "extension" else "broken.gb")
    data = _gb_header()
    if case == "size":
        data.pop()
    elif case == "checksum":
        data[0x14D] ^= 1
    source.write_bytes(data)
    storage = LocalStorage(tmp_path / "library")
    with pytest.raises(ValueError, match=message):
        import_rom(storage, source)
    assert not storage.root.exists()


def test_validates_red_header_and_rejects_copy_with_mismatched_hash(tmp_path):
    storage = LocalStorage(tmp_path / "library")
    source = tmp_path / "header-only.gb"
    source.write_bytes(_gb_header())
    generic = import_rom(storage, source)
    with pytest.raises(ValueError, match="cabecera"):
        locate_red(storage, generic.sha256)
    with pytest.raises(ValueError, match="64 caracteres"):
        locate_red(storage, "../roms")

    source.write_bytes(_gb_header(title=b"POKEMON RED"))  # Solo metadatos de cabecera.
    red_header = import_rom(storage, source)
    assert locate_red(storage, red_header.sha256.upper()) == red_header
    red_header.path.write_bytes(b"alterado")
    with pytest.raises(ValueError, match="no coincide"):
        locate_red(storage, red_header.sha256)
    with pytest.raises(ValueError, match="no coincide"):
        import_rom(storage, source)
    assert red_header.path.read_bytes() == b"alterado"
