from pathlib import Path

import numpy as np
from PIL import Image

from stegutil import payload
from stegutil.exceptions import UnsupportedFormatError
from stegutil.techniques import stats
from stegutil.techniques.base import BaseTechnique


class SpatialTechnique(BaseTechnique):
    formats = frozenset({"PNG", "BMP", "TIFF"})
    modes = frozenset({"L", "RGB", "RGBA"})
    target_format = "PNG"
    target_mode = "RGB"
    _FORMAT_MODES = {"BMP": frozenset({"L", "RGB"})}

    # ---- io ----

    def load(self, path: Path) -> np.ndarray:
        with Image.open(path) as img:
            return np.array(img)

    def save(self, carrier: np.ndarray, path: Path) -> None:
        fmt = Image.registered_extensions().get(path.suffix.lower())
        if fmt not in self.formats:
            raise UnsupportedFormatError(
                f"output must be one of {sorted(self.formats)}, "
                f"got '{path.suffix}' (a lossy format would destroy the payload)"
            )
        img = Image.fromarray(carrier)
        if img.mode not in self._FORMAT_MODES.get(fmt, self.modes):
            raise UnsupportedFormatError(
                f"{fmt} can't store mode {img.mode} (it would drop channels and "
                "the payload with them); use .png or .tiff"
            )
        img.save(path, format=fmt)

    # ---- shared extract ----

    def _extract(self, carrier: np.ndarray) -> bytes:
        return payload.unframe(carrier.reshape(-1) & 1)


# ---- hcf helpers ----


def _hcf_com(channel: np.ndarray) -> float:
    hist = np.bincount(channel.reshape(-1), minlength=256)
    hcf = np.abs(np.fft.fft(hist))[1:129]
    k = np.arange(1, 129)
    return float((k * hcf).sum() / hcf.sum())


def _downsample(channel: np.ndarray) -> np.ndarray:
    h, w = channel.shape[0] // 2 * 2, channel.shape[1] // 2 * 2
    c = channel[:h, :w].astype(np.uint16)
    total = c[0::2, 0::2] + c[1::2, 0::2] + c[0::2, 1::2] + c[1::2, 1::2]
    return (total // 4).astype(np.uint8)


def _calibrated_com(img: np.ndarray) -> float:
    ratios = [
        _hcf_com(img[..., c]) / _hcf_com(_downsample(img[..., c]))
        for c in range(img.shape[2])
    ]
    return float(np.mean(ratios))


class LsbReplace(SpatialTechnique):
    name = "lsb_replace"

    # ---- embed ----

    def _embed(self, carrier: np.ndarray, data: bytes) -> np.ndarray:
        bits = payload.frame(data, carrier.size)
        flat = carrier.reshape(-1).copy()
        n = bits.size
        flat[:n] = (flat[:n] & 0xFE) | bits
        return flat.reshape(carrier.shape)

    # ---- detect: chi-square ----

    _MIN_SAMPLES = 4096
    _MIN_EXPECTED = 5

    def _detect(self, carrier: np.ndarray) -> float:
        flat = carrier.reshape(-1)
        return max(
            stats.chi2_pairs_p(flat[:n], self._MIN_EXPECTED)
            for n in stats.doubling(self._MIN_SAMPLES, flat.size)
        )


class LsbMatch(SpatialTechnique):
    name = "lsb_match"

    def __init__(self, seed: int | None = None):
        self._rng = np.random.default_rng(seed)

    # ---- embed ----

    def _embed(self, carrier: np.ndarray, data: bytes) -> np.ndarray:
        bits = payload.frame(data, carrier.size)
        flat = carrier.reshape(-1).astype(np.int16)
        head = flat[: bits.size]
        step = self._rng.choice(np.array([-1, 1], dtype=np.int16), size=bits.size)
        step[head == 0] = 1
        step[head == 255] = -1
        head += np.where((head & 1) != bits, step, 0).astype(np.int16)
        return flat.astype(np.uint8).reshape(carrier.shape)

    # ---- detect: calibrated hcf-com (Ker, 2005) ----

    _MIN_SAMPLES = 32768
    _MIDPOINT = 0.90  # empirical: clean >= ~0.98, stego <= ~0.83
    _SPREAD = 0.02

    def _detect(self, carrier: np.ndarray) -> float:
        img = carrier[..., None] if carrier.ndim == 2 else carrier[..., :3]
        if img.shape[1] < 2:
            return 0.0
        row = img.shape[1] * img.shape[2]
        start = max(2, -(-self._MIN_SAMPLES // row))
        ratio = min(
            _calibrated_com(img[:rows]) for rows in stats.doubling(start, img.shape[0])
        )
        return 1 - stats.logistic(ratio, self._MIDPOINT, self._SPREAD)
