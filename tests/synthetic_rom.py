"""Original Game Boy test cartridge assembled from small LR35902 routines."""

from pathlib import Path


_INITIALISE_SCREEN = bytes.fromhex(
    "f3"              # di
    "af e0 40"        # turn off the LCD
    "21 00 80 06 08"  # HL = tile 0 in VRAM, B = 8 rows
    "3e aa 22"        # first bit plane, alternating columns
    "3e 55 22"        # second bit plane
    "05 20 f7"        # repeat for all eight rows
    "21 00 98 01 00 04"  # HL = tile map, BC = 1024 entries
    "af 22 0b 78 b1 20 f9"  # fill the map with tile 0
    "3e e4 e0 47"     # default background palette
    "3e 91 e0 40"     # enable background and LCD
)

_RESPOND_TO_BUTTONS = bytes.fromhex(
    "3e 10 e0 00"        # select and sample the button group on the joypad
    "f0 00 e6 09 fe 09"  # test the active-low A and Start bits
    "28 04"              # jump to the normal palette if neither is pressed
    "3e 1b 18 02"        # inverted palette while either button is held
    "3e e4"
    "e0 47 ea 00 c0"    # apply the palette and record its value in work RAM
    "18 e7"              # poll again
)

_ANIMATE_WITHOUT_BUTTONS = bytes.fromhex(
    "f0 04 e6 80"        # use the divider register as an animation clock
    "28 04 3e 1b 18 02 3e e4"
    "e0 47 18 f0"
)


def write_synthetic_rom(
    path: Path, *, title: bytes = b"PAILAB TEST", responds: bool = True, battery: bool = False
) -> Path:
    rom = bytearray(32 * 1024)
    rom[0x100:0x104] = bytes.fromhex("00 c3 50 01")  # jump to code at 0x0150
    # The real console's boot logo is intentionally absent. PyBoy's own bootstrap
    # accepts this checksum-valid header without requiring a commercial asset.
    rom[0x134:0x134 + len(title)] = title
    if battery:
        rom[0x147] = 0x03  # MBC1 with RAM and a battery
        rom[0x149] = 0x02  # 8 KiB cartridge RAM
    rom[0x14D] = (-sum(rom[0x134:0x14D]) - 25) & 0xFF
    game_loop = _RESPOND_TO_BUTTONS if responds else _ANIMATE_WITHOUT_BUTTONS
    battery_setup = bytes.fromhex("3e 0a ea 00 00") if battery else b""  # enable RAM
    program = battery_setup + _INITIALISE_SCREEN + game_loop
    rom[0x150:0x150 + len(program)] = program
    rom[0x14E:0x150] = (sum(rom) & 0xFFFF).to_bytes(2, "big")
    path.write_bytes(rom)
    return path
