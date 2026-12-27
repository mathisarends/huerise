import type { Temporal } from "@js-temporal/polyfill";
import { type CSSProperties, useEffect, useMemo, useState } from "react";
import type { Preferences } from "../components/Settings";
import { Icon, IconButton, Sheet } from "../components/ui";
import { durationLabel } from "../time";
import { artwork, type Choice, sceneLabel } from "./catalog";

export type PreviewPlan = { choice: Choice; wake: Temporal.ZonedDateTime };

export function Preview({
  plan,
  prefs,
  onClose,
}: {
  plan: PreviewPlan;
  prefs: Preferences;
  onClose: () => void;
}) {
  const { choice, wake } = plan;
  const [position, setPosition] = useState(0);
  const [started, setStarted] = useState<number | null>(() => performance.now());
  const [snoozeAt, setSnoozeAt] = useState<number | null>(null);
  const snoozing = snoozeAt !== null;
  const duration = snoozing ? prefs.snooze * 60 : choice.durationSeconds;
  const speed = snoozing ? 5 : prefs.speed;
  const start = snoozeAt ?? wake.epochMilliseconds - duration * 1000;
  const current = start + duration * 1000 * position;
  const fade = snoozing
    ? Math.max(0, 1 - ((1 - position) * duration) / Math.min(30, choice.durationSeconds))
    : position;
  const brightness = choice.brightness ?? 100;
  const level = snoozing && !fade ? 0 : Math.round(1 + fade * (brightness - 1));
  const art = artwork[choice.art];
  const done = position >= 1;
  const label = done ? "Erneut abspielen" : started !== null ? "Pause" : "Fortsetzen";
  const format = useMemo(
    () =>
      new Intl.DateTimeFormat("de-DE", {
        timeZone: wake.timeZoneId,
        hour: "2-digit",
        minute: "2-digit",
        second: duration % 60 || duration < 300 ? "2-digit" : undefined,
      }),
    [duration, wake.timeZoneId],
  );

  useEffect(() => {
    if (started === null) return;
    let frame: number;
    function tick(now: number) {
      if (started === null) return;
      const progress = Math.min(1, Math.max(0, (now - started) / (speed * 1000)));
      setPosition(progress);
      if (progress === 1) setStarted(null);
      else frame = requestAnimationFrame(tick);
    }
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [speed, started]);

  function playPause() {
    if (done) {
      setSnoozeAt(null);
      setPosition(0);
      setStarted(performance.now());
    } else setStarted(started === null ? performance.now() - position * speed * 1000 : null);
  }

  return (
    <Sheet id="player" titleId="playerTitle" onClose={onClose}>
      <div className="dialog-head">
        <div>
          <h2 id="playerTitle">
            {done ? "Guten Morgen!" : snoozing ? "Schlummern" : "Lichtvorschau"}
          </h2>
          <p id="playerInfo">Simulation · {sceneLabel(choice)}</p>
        </div>
        <IconButton label="Vorschau schließen" icon="close" onClick={onClose} />
      </div>
      <div
        className="room"
        role="img"
        aria-label="Schlafzimmer mit zwei dimmbaren Nachttischlampen"
      >
        <div
          id="bedroom"
          style={{ "--light": art.glow, "--glow": (level / 100) ** 0.48 } as CSSProperties}
        >
          <img src="/assets/room-night.webp" alt="" />
          <img
            src="/assets/room-lit.webp"
            alt=""
            id="lamps"
            style={{ opacity: (fade ** 0.78 * brightness) / 100, filter: art.filter }}
          />
        </div>
      </div>
      <div className="readout">
        <time>{format.format(current)}</time>
        <span>
          {choice.brightness === null ? <small>Verlauf</small> : <Icon name="sun" />}
          {choice.brightness === null ? Math.round(position * 100) : level} %
        </span>
      </div>
      <input
        id="seek"
        type="range"
        min="0"
        max="1000"
        value={Math.round(position * 1000)}
        aria-label="Zeit im Lichtverlauf"
        aria-valuetext={`${format.format(current)} Uhr`}
        style={{ "--progress": `${position * 100}%` } as CSSProperties}
        onChange={(event) => {
          setStarted(null);
          setPosition(Number(event.target.value) / 1000);
        }}
      />
      <div className="ticks">
        <span>{format.format(start)}</span>
        <span>
          {durationLabel(duration)} in {speed} Sek.
        </span>
        <span>{format.format(start + duration * 1000)}</span>
      </div>
      <div className="controls">
        <IconButton
          className="secondary"
          id="playPause"
          icon={done ? "history" : started !== null ? "pause" : "play"}
          label={label}
          onClick={playPause}
        />
        {(!snoozing || done) && (
          <button
            className="secondary"
            type="button"
            id="snooze"
            onClick={() => {
              setSnoozeAt(current);
              setPosition(0);
              setStarted(performance.now());
            }}
          >
            {prefs.snooze} Min. schlummern
          </button>
        )}
        <button className="primary" type="button" onClick={onClose}>
          Beenden
        </button>
      </div>
    </Sheet>
  );
}
