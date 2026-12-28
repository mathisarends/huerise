import type { AlarmResponse } from "@huerise/api/huerise";
import { useMutation } from "@tanstack/react-query";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { messageFor, useApi } from "../api";
import { ArtImage, Feedback, Icon, IconButton, Sheet } from "../components/ui";
import {
  type Art,
  artwork,
  type Catalog,
  type Choice,
  compactSceneLabel,
  describeScene,
  sceneLabel,
} from "../scenes/catalog";
import { Duration } from "../scenes/Duration";
import type { PreviewPlan } from "../scenes/Preview";
import { ScenePicker } from "../scenes/Scenes";
import { durationLabel, localZone, pad } from "../time";
import { Dial } from "./Dial";
import {
  createBody,
  type Draft,
  type EditorRequest,
  initialDraft,
  scheduleIssue,
  selectLight,
  timeline,
  updateBody,
} from "./draft";
import type { Unit } from "./geometry";
import { Schedule, scheduleLabel } from "./Schedule";

type Section = "schedule" | "light";
type Picker = "new" | "quick" | "nested";
interface Props {
  request: EditorRequest;
  library: Catalog;
  onClose: () => void;
  onDelete: (alarm: AlarmResponse) => void;
  onSaved: () => void;
  onPreview: (plan: PreviewPlan) => void;
}

export function Editor({ request, library, onClose, onDelete, onSaved, onPreview }: Props) {
  const { alarm, shortcut } = request;
  const api = useApi();
  const [draft, setDraft] = useState(() => initialDraft(request));
  const [picker, setPicker] = useState<Picker | null>(
    shortcut === "time" ? "quick" : !alarm && !request.copy ? "new" : null,
  );
  const [time, setTime] = useState(draft.wakeTime);
  const [unit, setUnit] = useState<Unit>("hour");
  const [panel, setPanel] = useState<Section | null>(
    shortcut === "light" ? "light" : shortcut === "reactivate" ? "schedule" : null,
  );
  const [calendar, setCalendar] = useState(false);
  const [libraryOpen, setLibraryOpen] = useState(false);
  const [invalid, setInvalid] = useState(false);
  const [now, setNow] = useState(Date.now);
  const scroll = useRef<HTMLDivElement>(null);
  const view = picker ? { ...draft, wakeTime: time } : draft;
  const { start, wake, previousDay } = timeline(view, now, alarm);
  const light = describeScene(view, library.scenes);
  const hour = unit === "hour";
  const quick = picker === "quick";
  let entries = library.choices.slice(0, 4);
  if (light.scene && !entries.some((c) => c.key === light.key && c.scene === light.scene)) {
    entries = [light, ...entries.filter((c) => c.key !== light.key).slice(0, 3)];
  }
  const commonRoom =
    entries.length && entries.every((c) => !c.profile && c.subtitle === entries[0]?.subtitle)
      ? entries[0]?.subtitle
      : null;
  const save = useMutation({
    mutationFn: async (next: Draft) => {
      const instant = Date.now();
      if (!alarm) return api.createAlarm({ body: createBody(next, instant) });
      const body = updateBody(next, alarm, instant);
      if (!Object.keys(body).length) return alarm;
      return api.updateAlarm({ alarmId: alarm.id, expectedRevision: alarm.revision, body });
    },
    onSuccess: onSaved,
  });
  const busy = save.isPending;

  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 15000);
    return () => clearInterval(timer);
  }, []);
  useLayoutEffect(() => {
    const node = scroll.current;
    if (!node) return;
    node.scrollTop = 0;
    if (picker) node.querySelector<HTMLElement>("#dial")?.focus({ preventScroll: true });
  }, [picker]);
  useEffect(() => {
    if (!panel || picker) return;
    const element = scroll.current?.querySelector("details[open]");
    if (!element) return;
    let cancelled = false;
    void Promise.allSettled(element.getAnimations({ subtree: true }).map((a) => a.finished)).then(
      () => {
        if (!cancelled) element.scrollIntoView({ block: "nearest" });
      },
    );
    return () => {
      cancelled = true;
    };
  }, [panel, picker]);

  function change(patch: Partial<Draft>) {
    setDraft((current) => ({ ...current, ...patch }));
    save.reset();
  }

  function submit(next: Draft) {
    if (busy) return;
    const instant = Date.now();
    const problem = scheduleIssue(next, instant);
    if (problem || !next.durationSeconds || !light.available) {
      setNow(instant);
      setPicker(null);
      setDraft(next);
      setPanel(problem ? "schedule" : "light");
      setInvalid(true);
      return;
    }
    save.mutate(next);
  }
  function showDetails(apply: boolean) {
    if (apply) change({ wakeTime: time });
    setPicker(null);
    requestAnimationFrame(() =>
      scroll.current?.querySelector<HTMLButtonElement>("#openTime")?.focus({ preventScroll: true }),
    );
  }
  function cancel() {
    if (busy) return;
    if (picker === "nested") return showDetails(false);
    if (calendar) {
      setCalendar(false);
      scroll.current?.querySelector<HTMLButtonElement>("#dateField")?.focus();
      return;
    }
    onClose();
  }
  function accept() {
    if (hour) {
      setUnit("minute");
      scroll.current?.querySelector<HTMLElement>("#dial")?.focus({ preventScroll: true });
    } else if (quick) submit(view);
    else showDetails(true);
  }
  function toggle(open: boolean, section: Section) {
    if (!open && section === "schedule") setCalendar(false);
    setPanel((current) => (open ? section : current === section ? null : current));
  }
  function choose(choice: Choice) {
    setDraft((current) => selectLight(current, choice));
    save.reset();
    setLibraryOpen(false);
  }
  const title = picker
    ? hour
      ? "Stunde wählen"
      : "Minute wählen"
    : alarm
      ? "Wecker bearbeiten"
      : "Neuer Wecker";
  return (
    <>
      <Sheet id="editor" titleId="editorTitle" onClose={cancel}>
        <form
          id="alarmForm"
          onSubmit={(event) => {
            event.preventDefault();
            if (!picker) submit(draft);
          }}
        >
          <div id="editorScroll" ref={scroll} inert={busy}>
            <div className="time-field">
              <div className="art-stack" aria-hidden="true">
                {(Object.keys(artwork) as Art[]).map((art) => (
                  <ArtImage
                    key={art}
                    art={art}
                    className={art === light.art ? "landscape current" : "landscape"}
                  />
                ))}
              </div>
              <div className="dialog-head">
                <h2 id="editorTitle">{title}</h2>
                {!picker && alarm && (
                  <IconButton
                    icon="trash"
                    id="remove"
                    label="Wecker löschen"
                    onClick={() => onDelete(alarm)}
                  />
                )}
                <IconButton
                  icon="close"
                  label="Schließen"
                  data-initial={!picker || undefined}
                  onClick={cancel}
                />
              </div>
              {picker ? (
                <fieldset className="time-parts" aria-label="Weckzeit">
                  <button
                    type="button"
                    aria-label="Stunde"
                    aria-pressed={hour}
                    onClick={() => setUnit("hour")}
                  >
                    {time.slice(0, 2)}
                  </button>
                  <span aria-hidden="true">:</span>
                  <button
                    type="button"
                    aria-label="Minute"
                    aria-pressed={!hour}
                    onClick={() => setUnit("minute")}
                  >
                    {time.slice(3, 5)}
                  </button>
                </fieldset>
              ) : (
                <button
                  type="button"
                  id="openTime"
                  aria-label={`Weckzeit ändern, ${draft.wakeTime.slice(0, 5)} Uhr`}
                  onClick={() => {
                    setTime(draft.wakeTime);
                    setPicker("nested");
                    setUnit("hour");
                    setCalendar(false);
                  }}
                >
                  <time>{draft.wakeTime.slice(0, 5)}</time>
                  <Icon name="edit" />
                </button>
              )}
              <div className="start-info">
                <Icon name="sunrise" />
                <span>
                  Licht ab{" "}
                  {start
                    .toPlainTime()
                    .toString({ smallestUnit: start.second ? "second" : "minute" })}{" "}
                  Uhr{previousDay ? " am Vortag" : ""}
                  {light.brightness !== null && ` · ${light.brightness} %`}
                  {draft.timezone !== localZone && ` · ${draft.timezone}`}
                </span>
              </div>
            </div>
            {picker ? (
              <Dial
                unit={unit}
                setUnit={setUnit}
                value={Number(hour ? time.slice(0, 2) : time.slice(3, 5))}
                onChange={(v) => {
                  save.reset();
                  setTime(hour ? `${pad(v)}:${time.slice(3, 5)}` : `${time.slice(0, 2)}:${pad(v)}`);
                }}
                onAccept={accept}
              />
            ) : (
              <div className="edit-body">
                <label className="name-field">
                  <Icon name="tag" />
                  Name
                  <input
                    id="alarmName"
                    placeholder="Wecker"
                    maxLength={64}
                    autoComplete="off"
                    value={draft.name}
                    onChange={(event) => change({ name: event.target.value })}
                  />
                  <Icon name="edit" />
                </label>
                <details
                  id="schedulePanel"
                  name="alarmSetting"
                  open={panel === "schedule"}
                  onToggle={(e) => toggle(e.currentTarget.open, "schedule")}
                >
                  <summary>
                    <Icon name="calendar" />
                    Zeitplan
                    <span>{scheduleLabel(draft, now)}</span>
                    <Icon name="down" />
                  </summary>
                  <Schedule
                    draft={draft}
                    change={change}
                    now={now}
                    calendar={calendar}
                    showCalendar={setCalendar}
                  />
                </details>
                <details
                  id="lightPanel"
                  name="alarmSetting"
                  open={panel === "light"}
                  onToggle={(e) => toggle(e.currentTarget.open, "light")}
                >
                  <summary>
                    <Icon name="sunrise" />
                    Licht
                    <span>
                      {light.scene
                        ? `${compactSceneLabel(light, library)} · ${durationLabel(draft.durationSeconds)}`
                        : "Szene wählen"}
                    </span>
                    <Icon name="down" />
                  </summary>
                  <fieldset aria-label="Lichtszene">
                    {commonRoom && <legend className="scene-room">{commonRoom}</legend>}
                    <div className="choices">
                      {entries.map((c) => (
                        <label key={c.key} title={sceneLabel(c)}>
                          <input
                            type="radio"
                            name="scene"
                            value={c.key}
                            disabled={!c.available}
                            aria-label={sceneLabel(c)}
                            checked={c.key === light.key}
                            onChange={() => choose(c)}
                          />
                          <ArtImage className="swatch" art={c.art} />
                          <span>{c.title}</span>
                          {!commonRoom && c.subtitle && <small>{c.subtitle}</small>}
                        </label>
                      ))}
                    </div>
                    <button
                      type="button"
                      className="all-scenes"
                      onClick={() => setLibraryOpen(true)}
                    >
                      <Icon name={library.choices.length ? "layers" : "edit"} />
                      {library.choices.length ? "Alle Szenen und Profile" : "Szene eingeben"}
                    </button>
                    {!light.available && (invalid || !!light.scene) && (
                      <Feedback>
                        {light.scene
                          ? "Diese Szene schaltet keine Lampen ein."
                          : "Wähle eine Szene oder gib ihren Namen ein."}
                      </Feedback>
                    )}
                  </fieldset>
                  <Duration
                    key={light.key}
                    value={draft.durationSeconds}
                    onChange={(durationSeconds) => change({ durationSeconds })}
                  />
                </details>
                {!draft.enabled && <p className="paused">Dieser Wecker bleibt ausgeschaltet.</p>}
                {draft.enabled &&
                  start.epochMilliseconds <= now &&
                  wake.epochMilliseconds > now && (
                    <p className="paused">Der Lichtverlauf beginnt direkt nach dem Speichern.</p>
                  )}
              </div>
            )}
          </div>
          {save.error && <Feedback>{messageFor(save.error)}</Feedback>}
          {picker ? (
            <div key="time" className="form-actions" id="timeActions">
              {quick ? (
                <button
                  type="button"
                  className="secondary"
                  disabled={busy}
                  onClick={() => showDetails(true)}
                >
                  Details
                </button>
              ) : (
                <button type="button" className="secondary" onClick={cancel}>
                  Abbrechen
                </button>
              )}
              <button type="button" className="primary" disabled={busy} onClick={accept}>
                {busy ? "Speichere …" : hour ? "Weiter" : quick ? "Speichern" : "Übernehmen"}
              </button>
            </div>
          ) : (
            <div key="alarm" className="form-actions" id="alarmActions">
              <button
                type="button"
                className="secondary"
                disabled={busy || !draft.durationSeconds || !light.available}
                onClick={() => onPreview({ choice: light, wake })}
              >
                <Icon name="play" />
                Vorschau
              </button>
              <button type="submit" className="primary" disabled={busy}>
                {busy ? "Speichere …" : "Speichern"}
              </button>
            </div>
          )}
        </form>
      </Sheet>
      {libraryOpen && (
        <ScenePicker
          choices={library.choices}
          scenes={library.scenes}
          current={light}
          onSelect={choose}
          onClose={() => setLibraryOpen(false)}
        />
      )}
    </>
  );
}
