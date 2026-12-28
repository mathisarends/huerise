import type { AlarmResponse } from "@huerise/api/huerise";
import { useEffect, useState } from "react";
import { ArtImage, Dot, Icon, IconButton, Sheet, SheetTitle } from "../components/ui";
import { type Catalog, compactSceneLabel, describeScene } from "../scenes/catalog";
import { countdown, durationLabel, instantTime, localZone, repeatLabel, upcoming } from "../time";
import type { EditorRequest } from "./draft";

export type AlarmAction = "toggle" | "skip" | "undo" | "options" | "remove" | "preview";
export type Act = (action: AlarmAction, alarm: AlarmResponse) => void;

interface AlarmProps {
  library: Catalog;
  edit: (request: EditorRequest) => void;
  act: Act;
  pending?: string;
}

export function skipped(alarm: AlarmResponse, now: number) {
  return alarm.skippedWakeAt && Date.parse(alarm.skippedWakeAt) > now ? alarm.skippedWakeAt : null;
}

function alarmDay(alarm: AlarmResponse, now: number) {
  const skip = skipped(alarm, now);
  if (!skip) return repeatLabel(alarm.weekdays, alarm.onDate);
  const label = new Date(skip).toLocaleDateString("de-DE", {
    weekday: "short",
    timeZone: alarm.timezone,
  });
  return `${label} übersprungen`;
}

function Hero({
  alarm,
  now,
  library,
  edit,
  act,
  pending,
}: AlarmProps & { alarm?: AlarmResponse; now: number }) {
  if (!alarm?.nextWakeAt || !alarm.nextStartAt)
    return (
      <div className="hero empty">
        <ArtImage art="blue" />
        <h2>Kein aktiver Wecker</h2>
        <div className="hero-actions">
          <button type="button" className="glass" onClick={() => edit({})}>
            <Icon name="plus" />
            Wecker stellen
          </button>
        </div>
      </div>
    );
  const light = describeScene(alarm, library.scenes);
  const { day, remaining } = countdown(alarm.nextWakeAt, alarm.timezone, now);
  const time = instantTime(alarm.nextWakeAt, alarm.timezone);
  const undo = skipped(alarm, now);
  return (
    <div className="hero">
      <ArtImage art={light.art} />
      <div className="hero-label">
        <Icon name="alarm" />
        Nächster Wecker
      </div>
      <button
        className="hero-time"
        type="button"
        onClick={() => edit({ alarm, shortcut: "time" })}
        aria-label={`Weckzeit ${time} ändern`}
      >
        {time}
      </button>
      <p>
        {day}
        <Dot />
        {remaining}
        {alarm.timezone !== localZone && (
          <>
            <Dot />
            {alarm.timezone}
          </>
        )}
      </p>
      <div className="hero-actions">
        <button className="glass" type="button" onClick={() => act("preview", alarm)}>
          <Icon name="play" />
          Lichtvorschau
        </button>
        {!alarm.onDate && (
          <button
            className="quiet"
            type="button"
            disabled={pending === alarm.id}
            onClick={() => act(undo ? "undo" : "skip", alarm)}
          >
            <Icon name={undo ? "history" : "skip"} />
            {undo ? "Zurücknehmen" : "Überspringen"}
          </button>
        )}
      </div>
      <div className="light-start">
        <Icon name="sunrise" />
        Licht ab {instantTime(alarm.nextStartAt, alarm.timezone, alarm.durationSeconds % 60 !== 0)}
      </div>
    </div>
  );
}

function AlarmRow({
  alarm,
  now,
  library,
  edit,
  act,
  pending,
}: AlarmProps & { alarm: AlarmResponse; now: number }) {
  const time = alarm.wakeTime.slice(0, 5);
  const light = describeScene(alarm, library.scenes);
  const sceneName = compactSceneLabel(light, library);
  const duration = durationLabel(alarm.durationSeconds);
  const hint = alarm.timezone === localZone ? "" : ` · ${alarm.timezone}`;
  const name = alarm.name || "Wecker";
  return (
    <article
      className={`alarm-row${alarm.enabled ? "" : " inactive"}`}
      aria-label={`${name} · ${time}`}
    >
      <div className="alarm-info">
        <button
          type="button"
          data-action="time"
          aria-label={`Uhrzeit ${time} ändern${hint}`}
          title="Uhrzeit ändern"
          onClick={() => edit({ alarm, shortcut: "time" })}
        >
          <time>{time}</time>
        </button>
        <button
          type="button"
          className="details"
          title={`${name} bearbeiten${hint}`}
          onClick={() => edit({ alarm })}
        >
          <span>{name}</span>
          <small>
            {alarmDay(alarm, now)}
            {hint}
          </small>
        </button>
        <button
          type="button"
          className="scene-control"
          title="Licht bearbeiten"
          aria-label={`${sceneName}, ${duration} bearbeiten`}
          onClick={() => edit({ alarm, shortcut: "light" })}
        >
          <ArtImage art={light.art} className="swatch" />
          <span className="details">
            <span>{sceneName}</span>
            <small>{duration}</small>
          </span>
        </button>
      </div>
      <button
        type="button"
        className="switch"
        role="switch"
        aria-checked={alarm.enabled}
        aria-label={`Wecker um ${time}`}
        disabled={pending === alarm.id}
        onClick={() => act("toggle", alarm)}
      />
      <IconButton
        icon="more"
        label={`Optionen für ${time}`}
        onClick={() => act("options", alarm)}
      />
    </article>
  );
}

export function Alarms({
  alarms,
  live,
  ...props
}: AlarmProps & { alarms: AlarmResponse[]; live: boolean }) {
  const [now, setNow] = useState(Date.now);
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 15000);
    return () => clearInterval(id);
  }, []);
  return (
    <section id="alarms">
      {!live && <Hero {...props} alarm={upcoming(alarms, now)} now={now} />}
      <div className="section-title">
        <h1>Meine Wecker</h1>
        <button className="primary" type="button" onClick={() => props.edit({})}>
          <Icon name="plus" />
          Neuer Wecker
        </button>
      </div>
      <div className="stack">
        {alarms.map((alarm) => (
          <AlarmRow {...props} key={alarm.id} alarm={alarm} now={now} />
        ))}
        {!alarms.length && (
          <p className="empty-list">Stelle deinen ersten Lichtwecker mit „Neuer Wecker“.</p>
        )}
      </div>
    </section>
  );
}

export function Options({
  alarm,
  act,
  edit,
  onClose,
}: Pick<AlarmProps, "act" | "edit"> & { alarm: AlarmResponse; onClose: () => void }) {
  const undo = skipped(alarm, Date.now());
  return (
    <Sheet id="options" titleId="optionsTitle" onClose={onClose}>
      <SheetTitle id="optionsTitle" onClose={onClose}>
        {alarm.wakeTime.slice(0, 5)} · {alarm.name || "Wecker"}
      </SheetTitle>
      <div id="actions">
        <button type="button" onClick={() => edit({ alarm })}>
          <Icon name="edit" />
          Bearbeiten
        </button>
        <button type="button" onClick={() => act("preview", alarm)}>
          <Icon name="play" />
          Lichtvorschau
        </button>
        {(undo || (alarm.enabled && !alarm.onDate)) && (
          <button type="button" onClick={() => act(undo ? "undo" : "skip", alarm)}>
            <Icon name={undo ? "history" : "skip"} />
            {undo ? "Überspringen aufheben" : "Nächstes Mal überspringen"}
          </button>
        )}
        <button type="button" className="danger" onClick={() => act("remove", alarm)}>
          <Icon name="trash" />
          Wecker löschen
        </button>
      </div>
    </Sheet>
  );
}
