import pytest

from app.catalogue.loader import load_catalogue
from app.core.config import DEFAULT_CATALOGUE


def test_default_catalogue_loads():
    assert [box.name for box in load_catalogue(DEFAULT_CATALOGUE)] == ["A", "B", "C"]


@pytest.mark.parametrize(
    "content",
    [
        "[]",
        "not json",
        '[{"name": "A", "width": 0, "height": 1, "length": 1, "max_weight": 1}]',
        '[{"name": "A", "width": 1, "height": 1, "length": 1, "max_weight": 1},'
        ' {"name": "A", "width": 2, "height": 2, "length": 2, "max_weight": 2}]',
    ],
)
def test_invalid_catalogue_is_rejected(tmp_path, content):
    path = tmp_path / "boxes.json"
    path.write_text(content)
    with pytest.raises(ValueError):
        load_catalogue(path)
