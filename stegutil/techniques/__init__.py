from enum import StrEnum

from stegutil.techniques.base import BaseTechnique, Conversion
from stegutil.techniques.jpeg import DcLsb
from stegutil.techniques.spatial import LsbMatch, LsbReplace


class Technique(StrEnum):
    lsb_r = "lsb_replace"
    lsb_m = "lsb_match"
    dct_dc = "dct_dc"


_REGISTRY: dict[Technique, type[BaseTechnique]] = {
    Technique.lsb_r: LsbReplace,
    Technique.lsb_m: LsbMatch,
    Technique.dct_dc: DcLsb,
}


def get_technique(technique: Technique) -> BaseTechnique:
    return _REGISTRY[technique]()


__all__ = ["BaseTechnique", "Conversion", "Technique", "get_technique"]
