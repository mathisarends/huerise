import httpx2
import pytest
from hueify.onboarding import DiscoveredBridge, RegisteredApp

from huerise import pairing, server


@pytest.fixture
def bridges(monkeypatch) -> list[DiscoveredBridge]:
    found = [DiscoveredBridge(id="a", internalipaddress="192.0.2.10")]

    async def discover():
        return found

    async def register(bridge_ip, device_type):
        return RegisteredApp(app_key=f"key-for-{bridge_ip}")

    monkeypatch.setattr(pairing, "discover_bridges", discover)
    monkeypatch.setattr(pairing, "register_app_key", register)
    return found


def test_setup_output_can_be_redirected_to_env_file(bridges, capsys) -> None:
    assert server.main(["setup"]) == 0

    output = capsys.readouterr()
    api_key, *hue = output.out.splitlines()
    assert api_key.startswith("HUERISE_API_KEY=")
    assert len(api_key.partition("=")[2]) >= 32
    assert hue == ["HUE_BRIDGE_IP=192.0.2.10", "HUE_APP_KEY=key-for-192.0.2.10"]
    assert "link button" in output.err


def test_setup_asks_for_a_choice_between_bridges(bridges, capsys) -> None:
    bridges.append(DiscoveredBridge(id="b", internalipaddress="192.0.2.11"))

    assert server.main(["setup"]) == 1
    output = capsys.readouterr()
    assert not output.out
    assert "--bridge: 192.0.2.10, 192.0.2.11" in output.err

    assert server.main(["setup", "--bridge", "192.0.2.11"]) == 0
    assert "HUE_BRIDGE_IP=192.0.2.11" in capsys.readouterr().out


@pytest.mark.parametrize(
    "error", [TimeoutError("not pressed"), httpx2.ConnectError("")]
)
def test_failed_pairing_prints_no_settings(bridges, monkeypatch, capsys, error) -> None:
    async def fail(bridge_ip, device_type):
        raise error

    monkeypatch.setattr(pairing, "register_app_key", fail)

    assert server.main(["setup"]) == 1
    output = capsys.readouterr()
    assert not output.out
    assert "Pairing failed: " + (str(error) or "ConnectError") in output.err
