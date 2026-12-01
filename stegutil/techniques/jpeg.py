from pathlib import Path

import jpeglib
import numpy as np
from PIL import Image

from stegutil.exceptions import UnsupportedFormatError
from stegutil.techniques import stats
from stegutil.techniques.base import BaseTechnique


class DCTTechnique(BaseTechnique):
    formats = frozenset({"JPEG"})
    modes = frozenset({"L", "RGB"})
    target_format = "JPEG"
    target_mode = "RGB"

    # ---- io ----

    def load(self, path: Path) -> jpeglib.DCTJPEG:
        return jpeglib.read_dct(str(path))

    def save(self, carrier: jpeglib.DCTJPEG, path: Path) -> None:
        fmt = Image.registered_extensions().get(path.suffix.lower())
        if fmt not in self.formats:
            raise UnsupportedFormatError(
                f"output must be a JPEG (.jpg/.jpeg), got '{path.suffix}'"
            )
        carrier.write_dct(str(path))


class DcLsb(DCTTechnique):
    name = "dct_dc"

    # ---- values: luminance dc ----

    def _values(self, carrier: jpeglib.DCTJPEG) -> np.ndarray:
        return carrier.Y[:, :, 0, 0].flatten()

    def _store(self, carrier: jpeglib.DCTJPEG, values: np.ndarray) -> jpeglib.DCTJPEG:
        carrier.Y[:, :, 0, 0] = values.reshape(carrier.Y.shape[:2])
        return carrier

    # ---- embed ----

    def _apply(self, values: np.ndarray, bits: np.ndarray) -> np.ndarray:
        return values - (values & 1) + bits

    # ---- detect: sample pairs analysis ----

    _MIN_BLOCKS = 1024
    _MIDPOINT = 0.5  # empirical: clean <= ~0.3, stego >= ~0.75
    _SPREAD = 0.06

    def _detect(self, carrier: jpeglib.DCTJPEG) -> float:
        grid = carrier.Y[:, :, 0, 0]
        if min(grid.shape) < 2:
            return 0.0
        start = max(2, -(-self._MIN_BLOCKS // grid.shape[1]))
        rate = max(
            stats.spa_rate(grid[:rows])
            for rows in stats.doubling(start, grid.shape[0])
        )
        return stats.logistic(rate, self._MIDPOINT, self._SPREAD)
