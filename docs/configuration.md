# Configuration

## How a sunrise works

`huerise start` makes two calls to huego:

1. `huego scene activate <scene> --brightness 1 --transition 0` shows the
   scene's colors at 1%.
2. One second later, `huego scene activate <scene> --transition <duration>`
   recalls the scene again. The bridge fades every light to the brightness and
   color stored in the scene.

Huerise exits after the second call. The brightness rises linearly. Any other
command to those lights ends the fade where it is, so a wall switch or the Hue
app always wins.

Lights the bridge cannot reach miss the fade. `huego device list` shows their
connectivity.

## Profiles

```yaml
profiles:
  default:
    scene: Bedroom/Energize
    duration: 30m
  weekend:
    scene: 6f1c0e9a-1b2c-4d3e-8f90-123456789abc
    duration: 45m
```

- `scene` is anything `huego scene activate` accepts: a full name, a
  `<room or zone>/<name>`, or a UUID.
- `duration` is a duration such as `90s`, `30m`, or `1h`, at most `100m`:
  the bridge rejects longer scene transitions.
- Profile names may contain letters, digits, `-` and `_`.
- With one profile, that profile is the default. With several, one must be
  named `default`.

The file lives at `<config dir>/huerise/profiles.yml`: `~/.config/huerise` on
Linux, `~/Library/Application Support/huerise` on macOS, `%AppData%\huerise`
on Windows.

| Setting | Effect |
| --- | --- |
| `--config <file>` | Read profiles from another file for this run |
| `HUERISE_CONFIG` | Read profiles from another file |
| `HUERISE_HUEGO` | Use this huego binary instead of the one on `PATH` |

The bridge address and key belong to huego: see `huego setup` and its
`HUEGO_*` variables.

## Scripts and agents

`--json` works on every command.

- `huerise start --json` prints
  `{"profile", "scene", "duration_seconds", "ends_at"}`.
- `huerise profiles --json` prints an array of
  `{"name", "scene", "duration_seconds", "default"}`.

Errors go to stderr, with `--json` as `{"error", "code"}`. An unknown profile
adds `candidates` with the profile names. Errors from huego are passed through
unchanged, with huego's exit code.

| Exit code | `code` | Meaning |
| --- | --- | --- |
| 0 | | Success |
| 1 | `error`, `bridge_error` | Another failure |
| 2 | `usage`, `config_invalid` | Bad arguments or profiles file. Nothing was sent. |
| 3 | `not_found`, `ambiguous` | Unknown profile or scene |
| 4 | `not_configured`, `huego_missing`, `unauthorized` | No profiles file, no huego, or huego is not paired |
| 5 | `unreachable` | The bridge did not answer |

## After the alarm

To switch to another scene later, schedule it separately:

```cron
30 6 * * 1-5  huerise start
15 7 * * 1-5  huego scene activate Bedroom/Concentrate
```
