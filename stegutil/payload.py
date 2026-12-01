import struct

import numpy as np

from stegutil.exceptions import CapacityError, PayloadError

HEADER_BITS = 32
_HEADER_FMT = ">I"


def to_bits(data: bytes) -> np.ndarray:
    return np.unpackbits(np.frombuffer(data, dtype=np.uint8))


def from_bits(bits: np.ndarray) -> bytes:
    return np.packbits(bits.astype(np.uint8)).tobytes()


def framed_size(n_bytes: int) -> int:
    return HEADER_BITS + n_bytes * 8


def read_length(bits: np.ndarray) -> int:
    return struct.unpack(_HEADER_FMT, from_bits(bits[:HEADER_BITS]))[0]


# ---- framing ----


def frame(data: bytes, capacity: int) -> np.ndarray:
    bits = to_bits(struct.pack(_HEADER_FMT, len(data)) + data)
    if bits.size > capacity:
        raise CapacityError(f"payload needs {bits.size} bits, cover holds {capacity}")
    return bits


def unframe(bits: np.ndarray) -> bytes:
    if bits.size < HEADER_BITS:
        raise PayloadError("cover too small to contain a header")
    length = read_length(bits)
    end = framed_size(length)
    if end > bits.size:
        raise PayloadError(
            f"header claims {length} bytes, more than the cover can hold "
            "(probably no payload)"
        )
    return from_bits(bits[HEADER_BITS:end])
