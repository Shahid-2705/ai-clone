import json

import pytest
from pydantic import ValidationError

from scripts.fidelity import Dataset, choices, grade, question, report
from scripts.soak import stop_reason


def test_private_references_and_pairing(tmp_path):
    assert choices(" ** ") is None
    assert choices("A/B") is None
    assert choices("**B**. Try this") == "B"
    data = dict(
        origin="synthetic",
        consent=True,
        profile={"Style": "brief"},
        cases=[
            dict(
                prompt=f"Choose option {i} between A and B.",
                reference="<b>sample</b> confidential",
                choice="B",
            )
            for i in range(3)
        ],
    )
    with pytest.raises(ValidationError):
        Dataset.model_validate({**data, "consent": False})
    ds = Dataset.model_validate(data)
    assert all(c.reference not in question(c) for c in ds.cases)
    dest = tmp_path / "review"
    results = report(
        ds, [{"personalized": "B. Done.", "baseline": "A. Instead."}] * 3, dest
    )
    assert results["metrics"]["personalized"]["agreements"] == 3
    assert results["metrics"]["baseline"]["agreements"] == 0
    page = (dest / "review.html").read_text(encoding="utf8")
    assert "personalized" not in page and "<b>sample</b>" not in page
    private = json.loads((dest / "private-key.json").read_text())
    ratings = {"batch": private["batch"]}
    with pytest.raises(ValueError):
        grade(dest, ratings)
    for n, label in enumerate(private["left"], 1):
        for facet in ("Voice", "Priorities", "Judgment"):
            ratings[f"{n}-{facet}"] = "Left" if label == "personalized" else "Right"
    assert grade(dest, ratings)["Voice"]["personalized"] == 3


def test_soak_guards():
    s = dict(ac=True, temp=69, free_vram=1800, available=4000)
    assert not stop_reason(s)
    for change in [
        dict(ac=False),
        dict(temp=82),
        dict(free_vram=100),
        dict(available=800),
    ]:
        assert stop_reason({**s, **change})
