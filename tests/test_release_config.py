"""release-please's configuration. While below 1.0 a breaking change only bumps the minor (`bump-minor-pre-major`), so 1.0.0 is
reached with `release-as` (#167). That pin must go once the release it names is cut: left in, every later release PR would be
proposed as the same version again (release-please docs/manifest-releaser.md).

The release commit itself carries the pin and the version it names, and it must pass: the image job needs a green test job,
so a guard that failed there would cut the release without its images. Equal is therefore allowed, with a warning; a pin
behind the released version is the mistake this test refuses."""
from __future__ import annotations
import json
import warnings
from pathlib import Path

ROOT = Path(__file__).parent.parent


def _version(v: str) -> tuple[int, ...]:
    return tuple(int(p) for p in v.split("."))


def test_a_release_as_pin_is_ahead_of_the_last_release():
    pkg = json.loads((ROOT / "release-please-config.json").read_text())["packages"]["."]
    current = json.loads((ROOT / ".release-please-manifest.json").read_text())["."]
    pin = pkg.get("release-as")
    if pin is None:
        return
    assert _version(pin) >= _version(current), (
        f"release-please-config.json still pins release-as {pin}, but {current} is already released: remove the pin, "
        f"or every release PR will be proposed as {pin} again")
    if _version(pin) == _version(current):
        warnings.warn(f"release-as {pin} is the released version: remove the pin from release-please-config.json before the next release")
