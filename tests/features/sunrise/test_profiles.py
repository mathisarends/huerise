from pathlib import Path

import pytest

from huerise.features.sunrise.application.service import SunrisePlans
from huerise.features.sunrise.domain.errors import (
    InvalidProfiles,
    InvalidSunrise,
    UnknownProfile,
)
from huerise.features.sunrise.domain.model import Profile, Sunrise
from huerise.features.sunrise.infrastructure.profiles import (
    YamlProfiles,
    parse_duration,
)


@pytest.mark.parametrize(
    ("text", "seconds"),
    [
        ("30m", 1800),
        ("90s", 90),
        ("100m", 6000),
        ("1h30m", 5400),
        ("1.5m", 90),
        ("1000ms", 1),
    ],
)
def test_duration(text: str, seconds: int) -> None:
    assert parse_duration(text) == seconds


@pytest.mark.parametrize(
    "text", ["", "0s", "1.5s", "-1s", "100m1s", "1h20", "90", "nan", "90s "]
)
def test_bad_duration(text: str) -> None:
    with pytest.raises(ValueError):
        parse_duration(text)


async def test_profile_selection_and_reload(tmp_path: Path) -> None:
    path = tmp_path / "profiles.yml"
    profiles = YamlProfiles(path)
    plans = SunrisePlans(profiles)
    assert await profiles.list_profiles() == []
    assert await plans.resolve(scene="Sun") == Sunrise(None, "Sun", 1800)
    path.write_text("profiles: {weekend: {scene: Bedroom/Relax, duration: 45m}}")
    assert await plans.resolve() == Sunrise("weekend", "Bedroom/Relax", 2700)
    path.write_text("""
profiles:
  weekend: {scene: Bedroom/Relax, duration: 45m}
  default: {scene: Sunrise, duration: 20m}
""")
    assert await profiles.list_profiles() == [
        Profile("default", "Sunrise", 1200, True),
        Profile("weekend", "Bedroom/Relax", 2700, False),
    ]
    assert await plans.resolve() == Sunrise("default", "Sunrise", 1200)
    assert await plans.resolve(profile="weekend", duration_seconds=10) == Sunrise(
        "weekend", "Bedroom/Relax", 10
    )
    with pytest.raises(UnknownProfile):
        await plans.resolve(profile="unknown")
    with pytest.raises(InvalidSunrise):
        await plans.resolve(profile="weekend", scene="Relax")
    with pytest.raises(InvalidSunrise):
        await plans.resolve(duration_seconds=0)
    with pytest.raises(InvalidSunrise):
        await plans.resolve(scene="Sun", duration_seconds=6001)


@pytest.mark.parametrize(
    "document",
    [
        "",
        "profiles: {}",
        "profiles: {x: {duration: 1m}}",
        "profiles: {x: {scene: ' ', duration: 10m}}",
        "profiles: {x: {scene: Sun, duration: 30m, unknown: 1}}",
        "profiles: {bad name: {scene: Sun, duration: 1m}}",
        "profiles: {x: {scene: Sun, duration: 101m}}",
        "profiles: {x: {scene: Sun, scene: Moon, duration: 30m}}",
        "profiles: {x: [",
    ],
)
async def test_invalid_profiles(tmp_path: Path, document: str) -> None:
    path = tmp_path / "profiles.yml"
    path.write_text(document)
    with pytest.raises(InvalidProfiles):
        await YamlProfiles(path).list_profiles()


async def test_no_implicit_choice_among_multiple_profiles(tmp_path: Path) -> None:
    path = tmp_path / "profiles.yml"
    path.write_text("""
profiles:
  early: {scene: Sunrise, duration: 45m}
  late: {scene: Sunrise, duration: 30m}
""")
    with pytest.raises(UnknownProfile):
        await SunrisePlans(YamlProfiles(path)).resolve()
