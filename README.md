# Huerise

Wake up with a sunrise from your Philips Hue lights. Huerise dims a scene down
to 1% and lets the Hue Bridge fade it back up to its full colors and
brightness over the minutes you choose. It uses
[huego](https://github.com/mathisarends/huego) to talk to the bridge, so there
is no server to keep running: start it from cron, a task scheduler, or an
agent, and it exits right away.

## Install

Install huego v0.3.0 and huerise, then pair huego with your bridge once.

```sh
go install github.com/mathisarends/huego@v0.3.0
go install github.com/mathisarends/huerise@latest
huego setup
```

Press the link button on your Hue Bridge when `huego setup` asks for it.

## Set your alarms

Put your alarms in `~/.config/huerise/profiles.yml`
(`%AppData%\huerise\profiles.yml` on Windows):

```yaml
profiles:
  default:
    scene: Bedroom/Energize
    duration: 30m
  weekend:
    scene: Bedroom/Relax
    duration: 45m
```

`huego scene list` shows the scene names you can use.

## Wake up

| To | Run |
| --- | --- |
| Start the default sunrise | `huerise start` |
| Start another profile | `huerise start weekend` |
| Fade faster or slower this once | `huerise start --duration 20m` |
| See your profiles | `huerise profiles` |
| Stop a sunrise | Touch the lights: a switch, the Hue app, or `huego room update Bedroom --off` |

To wake up at a fixed time, schedule `huerise start`, for example with cron:

```cron
30 6 * * 1-5  huerise start
0  8 * * 6,0  huerise start weekend
```

[Profiles, JSON output and exit codes](docs/configuration.md) · [Development](docs/development.md) · [MIT license](LICENSE)
