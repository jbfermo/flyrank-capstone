import pytest
from pydantic import ValidationError

from app.guard.rules import evaluate
from app.schemas.image import ImageMetadata

LIMITS = dict(threshold=0.60, min_confidence=0.70)


def test_accepts_fox_with_synonym():
    assert evaluate("Vulpes vulpes", "red fox", 0.8, 0.9, **LIMITS).accepted


def test_rejects_wolf_even_when_similar():
    v = evaluate("red fox", "gray wolf", 0.95, 0.99, **LIMITS)
    assert not v.accepted
    assert v.reasons == ["Subject mismatch: expected red fox, detected wolf"]


@pytest.mark.parametrize("args", [("red fox", "red fox", 0.2, 0.9),
                                  ("red fox", "red fox", 0.8, 0.3),
                                  (None, "red fox", 0.8, 0.9)])
def test_rejects_weak_evidence(args):
    assert not evaluate(*args, **LIMITS).accepted


def test_schema_rejects_bad_output():
    with pytest.raises(ValidationError):
        ImageMetadata.model_validate_json('{"subject": "fox", "confidence": 1.7}')
