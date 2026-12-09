"""Comprobación de estructura visual para exteriores densamente texturados."""

import numpy as np

from .emulators import ScreenFrame
from .visual_entities import luma


def has_dense_terrain(frame: ScreenFrame) -> bool:
    """Detecta textura repartida por toda la pantalla en la cuadrícula de GB."""
    if (frame.width, frame.height) != (160, 144):
        return False
    tiles = luma(frame).reshape(18, 8, 20, 8).transpose(0, 2, 1, 3)
    textured = tiles.std(axis=(2, 3)) > 24
    # Una sola zona muy texturada no basta: un menú superpuesto ocupa su propio bloque.
    sectors = textured.reshape(3, 6, 4, 5).mean(axis=(1, 3))
    return bool(np.all(sectors > 0.9))
