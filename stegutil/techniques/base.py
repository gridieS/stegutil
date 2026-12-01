import tempfile
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, ClassVar, NamedTuple

from PIL import Image

from stegutil.exceptions import UnsupportedFormatError, UnsupportedModeError


class Conversion(NamedTuple):
    src_format: str
    src_mode: str
    dst_format: str
    dst_mode: str

    def __str__(self) -> str:
        return (
            f"{self.src_format}/{self.src_mode} -> "
            f"{self.dst_format}/{self.dst_mode}"
        )


class BaseTechnique(ABC):
    name: ClassVar[str]
    formats: ClassVar[frozenset[str]]
    modes: ClassVar[frozenset[str]]
    target_format: ClassVar[str]
    target_mode: ClassVar[str]

    # ---- validation ----

    @staticmethod
    def probe(path: Path) -> tuple[str | None, str]:
        try:
            with Image.open(path) as img:
                return img.format, img.mode
        except OSError as e:
            raise UnsupportedFormatError(f"can't read '{path.name}' as an image") from e

    @classmethod
    def check(cls, path: Path) -> tuple[bool, bool]:
        fmt, mode = cls.probe(path)
        return fmt in cls.formats, mode in cls.modes

    @classmethod
    def validate(cls, path: Path) -> None:
        fmt, mode = cls.probe(path)
        if fmt not in cls.formats:
            raise UnsupportedFormatError(
                f"{cls.name} needs one of {sorted(cls.formats)}, got {fmt}"
            )
        if mode not in cls.modes:
            raise UnsupportedModeError(
                f"{cls.name} needs one of {sorted(cls.modes)}, got mode {mode}"
            )

    # ---- conversion ----

    @classmethod
    def convert_mode(cls, src_mode: str) -> str:
        return src_mode if src_mode in cls.modes else cls.target_mode

    @classmethod
    def convert(cls, path: Path, workdir: Path) -> tuple[Path, Conversion]:
        with Image.open(path) as img:
            src_format, src_mode = img.format, img.mode
            dst_mode = cls.convert_mode(src_mode)
            dst_format = (
                src_format if src_format in cls.formats else cls.target_format
            )
            out = workdir / f"cover.{dst_format.lower()}"
            img.convert(dst_mode).save(out, format=dst_format)
        return out, Conversion(src_format, src_mode, dst_format, dst_mode)

    # ---- public api ----

    def embed(
        self,
        cover: Path,
        payload: bytes,
        out: Path,
        force_convert: bool = False,
    ) -> Conversion | None:
        conversion = None
        with tempfile.TemporaryDirectory() as tmp:
            if force_convert and not all(self.check(cover)):
                cover, conversion = self.convert(cover, Path(tmp))
            self.validate(cover)
            stego = self._embed(self.load(cover), payload)
            self.save(stego, out)
        return conversion

    def extract(self, stego: Path) -> bytes:
        self.validate(stego)
        return self._extract(self.load(stego))

    def detect(self, path: Path) -> float:
        self.validate(path)
        return self._detect(self.load(path))

    # ---- domain hooks ----

    @abstractmethod
    def load(self, path: Path) -> Any: ...

    @abstractmethod
    def save(self, carrier: Any, path: Path) -> None: ...

    # ---- algorithm hooks ----

    @abstractmethod
    def _embed(self, carrier: Any, payload: bytes) -> Any: ...

    @abstractmethod
    def _extract(self, carrier: Any) -> bytes: ...

    @abstractmethod
    def _detect(self, carrier: Any) -> float: ...
