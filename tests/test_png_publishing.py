"""`export_staging.publish_png_pages`/`publish_png_zip`: one publishing path for page and help-card PNGs."""

from __future__ import annotations

import io
import zipfile

import pytest
from PIL import Image

from blattwerk.core.export_staging import publish_png_pages, publish_png_zip


@pytest.fixture
def out(tmp_path):
    """An own folder: `tmp_path` also holds the test data folder of `conftest`."""
    folder = tmp_path / "out"
    folder.mkdir()
    return folder


def _images(count):
    return [Image.new("RGB", (4, 3), (index * 40, 0, 0)) for index in range(count)]


def test_one_image_is_the_target_itself(out):
    target = out / "karte.png"

    assert publish_png_pages(target, _images(1)) == [target]
    assert Image.open(target).size == (4, 3)


def test_several_images_are_numbered_next_to_the_target(out):
    written = publish_png_pages(out / "karte.png", _images(2))

    assert [path.name for path in written] == ["karte_01.png", "karte_02.png"]
    assert sorted(path.name for path in out.iterdir()) == ["karte_01.png", "karte_02.png"]


def test_zip_holds_numbered_pngs_with_the_given_prefix(out):
    target = out / "lernhilfen.zip"

    assert publish_png_zip(target, _images(2), member_prefix="lernhilfe") == target
    with zipfile.ZipFile(target) as archive:
        assert archive.namelist() == ["lernhilfe_001.png", "lernhilfe_002.png"]
        assert Image.open(io.BytesIO(archive.read("lernhilfe_002.png"))).getpixel((0, 0)) == (40, 0, 0)
    assert [path.name for path in out.iterdir()] == ["lernhilfen.zip"]


@pytest.mark.parametrize("publish", [publish_png_pages, lambda target, images: publish_png_zip(target, images, member_prefix="page")])
def test_no_image_is_an_error_and_writes_nothing(out, publish):
    with pytest.raises(ValueError, match="keine Seiten"):
        publish(out / "leer.png", [])
    assert list(out.iterdir()) == []
