from pathlib import Path

import pytest

from huerise.features.sunrise.application import ResolveSunrise
from huerise.features.sunrise.domain import (
    InvalidProfiles,
    InvalidSunrise,
    Profile,
    Sunrise,
    UnknownProfile,
)
from huerise.features.sunrise.infrastructure.profiles import (
    YamlProfiles,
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
async def test_duration(tmp_path: Path, text: str, seconds: int) -> None:
    path = tmp_path / "profiles.yml"
    path.write_text(f"profiles: {{x: {{scene: Sun, duration: '{text}'}}}}")
    profiles = YamlProfiles(path)
    (profile,) = await profiles()
    assert profile.duration_seconds == seconds


@pytest.mark.parametrize(
    "text", ["", "0s", "1.5s", "-1s", "100m1s", "1h20", "90", "nan", "90s "]
)
async def test_bad_duration(tmp_path: Path, text: str) -> None:
    path = tmp_path / "profiles.yml"
    path.write_text(f"profiles: {{x: {{scene: Sun, duration: '{text}'}}}}")
    profiles = YamlProfiles(path)
    with pytest.raises(InvalidProfiles):
        await profiles()


async def test_profile_selection_and_reload(tmp_path: Path) -> None:
    path = tmp_path / "profiles.yml"
    profiles = YamlProfiles(path)
    plans = ResolveSunrise(profiles)
    assert await profiles() == []
    assert await plans(scene="Sun") == Sunrise(None, "Sun", 1800)
    path.write_text("profiles: {weekend: {scene: Bedroom/Relax, duration: 45m}}")
    assert await plans() == Sunrise("weekend", "Bedroom/Relax", 2700)
    path.write_text("""
profiles:
  weekend: {scene: Bedroom/Relax, duration: 45m}
  default: {scene: Sunrise, duration: 20m}
""")
    assert await profiles() == [
        Profile("default", "Sunrise", 1200, default=True),
        Profile("weekend", "Bedroom/Relax", 2700, default=False),
    ]
    assert await plans() == Sunrise("default", "Sunrise", 1200)
    assert await plans(profile="weekend", duration_seconds=10) == Sunrise(
        "weekend", "Bedroom/Relax", 10
    )
    with pytest.raises(UnknownProfile):
        await plans(profile="unknown")
    with pytest.raises(InvalidSunrise):
        await plans(profile="weekend", scene="Relax")
    with pytest.raises(InvalidSunrise):
        await plans(duration_seconds=0)
    with pytest.raises(InvalidSunrise):
        await plans(scene="Sun", duration_seconds=6001)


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
        await YamlProfiles(path)()


async def test_no_implicit_choice_among_multiple_profiles(tmp_path: Path) -> None:
    path = tmp_path / "profiles.yml"
    path.write_text("""
profiles:
  early: {scene: Sunrise, duration: 45m}
  late: {scene: Sunrise, duration: 30m}
""")
    with pytest.raises(UnknownProfile):
        await ResolveSunrise(YamlProfiles(path))()
