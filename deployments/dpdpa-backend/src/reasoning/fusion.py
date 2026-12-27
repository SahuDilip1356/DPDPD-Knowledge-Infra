"""Reciprocal Rank Fusion (spec dpdpa-wiki-platform, T4): standard k = 60, equal weights, exact hits first."""

from typing import Dict, List, Sequence, Tuple

RRF_K = 60


def fuse(lanes: Dict[str, Sequence[str]], exact: Sequence[str], top_k: int) -> List[Tuple[str, List[str]]]:
    """[(urn, lanes that found it)], best first. Ties keep the order the lanes were given in."""
    scores: Dict[str, float] = {}
    found: Dict[str, List[str]] = {urn: ["exact"] for urn in exact}
    for lane, urns in lanes.items():
        for rank, urn in enumerate(urns, 1):
            scores[urn] = scores.get(urn, 0.0) + 1 / (RRF_K + rank)
            found.setdefault(urn, []).append(lane)
    named = list(dict.fromkeys(exact))
    rest = sorted((urn for urn in scores if urn not in named), key=lambda urn: -scores[urn])
    return [(urn, found[urn]) for urn in (named + rest)[:top_k]]
