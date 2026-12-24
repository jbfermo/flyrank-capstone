"""Mismatch guard: pure functions, no database or model calls."""
from dataclasses import dataclass

SYNONYMS = {
    "vulpes vulpes": "red fox",
    "fox": "red fox",
    "canis lupus": "wolf",
    "gray wolf": "wolf",
    "grey wolf": "wolf",
    "canis familiaris": "dog",
    "domestic dog": "dog",
    "brown bear": "bear",
    "ursus arctos": "bear",
}


@dataclass(frozen=True)
class Verdict:
    accepted: bool
    reasons: list[str]


def normalise(subject: str) -> str:
    key = " ".join(subject.lower().split())
    return SYNONYMS.get(key, key)


def evaluate(post_subject: str | None, image_subject: str, similarity: float,
             confidence: float, *, threshold: float, min_confidence: float) -> Verdict:
    reasons = []
    if confidence < min_confidence:
        reasons.append(f"Low classification confidence: {confidence:.2f} < {min_confidence:.2f}")
    if not post_subject:
        reasons.append("Post subject unknown, cannot verify the match")
    elif normalise(post_subject) != normalise(image_subject):
        reasons.append(f"Subject mismatch: expected {normalise(post_subject)}, "
                       f"detected {normalise(image_subject)}")
    if similarity < threshold:
        reasons.append(f"Similarity below threshold: {similarity:.2f} < {threshold:.2f}")
    return Verdict(not reasons, reasons)
