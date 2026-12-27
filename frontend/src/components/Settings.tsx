import { useEffect, useLayoutEffect, useState } from "react";
import { messageFor, useStatus } from "../api";
import { localZone } from "../time";
import { Feedback, Icon, IconButton, Sheet, SheetTitle } from "./ui";

const storage = "huerise.preferences";
const snoozeTimes = [5, 9, 10, 15];
const speeds = [6, 12, 20];

function load() {
  const defaults = { dark: true, snooze: 5, speed: 12 };
  try {
    const saved = JSON.parse(localStorage.getItem(storage) || "{}");
    return {
      dark: typeof saved.dark === "boolean" ? Boolean(saved.dark) : defaults.dark,
      snooze: snoozeTimes.includes(saved.snooze) ? Number(saved.snooze) : defaults.snooze,
      speed: speeds.includes(saved.speed) ? Number(saved.speed) : defaults.speed,
    };
  } catch {
    return defaults;
  }
}

export function usePreferences() {
  const [values, set] = useState(load);
  useLayoutEffect(() => {
    document.documentElement.dataset.theme = values.dark ? "dark" : "light";
    document
      .querySelector('meta[name="theme-color"]')
      ?.setAttribute("content", values.dark ? "#101014" : "#f7f6f5");
  }, [values.dark]);
  useEffect(() => {
    try {
      localStorage.setItem(storage, JSON.stringify(values));
    } catch {}
  }, [values]);
  return { ...values, set, toggle: () => set({ ...values, dark: !values.dark }) };
}

export type Preferences = ReturnType<typeof usePreferences>;

export function ThemeButton({ prefs }: { prefs: Preferences }) {
  return (
    <IconButton
      icon={prefs.dark ? "sun" : "moon"}
      label={prefs.dark ? "Hellen Modus einschalten" : "Dunklen Modus einschalten"}
      onClick={prefs.toggle}
    />
  );
}

function Presets({
  label,
  unit,
  values,
  current,
  onChange,
}: {
  label: string;
  unit: string;
  values: number[];
  current: number;
  onChange: (value: number) => void;
}) {
  return (
    <fieldset className="presets">
      <legend>{label}</legend>
      <div className="segments">
        {values.map((n) => (
          <label key={n}>
            <input type="radio" name={label} checked={n === current} onChange={() => onChange(n)} />
            {n} {unit}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

export function Settings({
  prefs,
  onClose,
  disconnect,
}: {
  prefs: Preferences;
  onClose: () => void;
  disconnect: () => void;
}) {
  const status = useStatus();
  const checks = [
    { label: "Zeitplanung", ready: status.data?.scheduler },
    { label: "Datenbank", ready: status.data?.database },
    { label: "Hue Bridge", ready: status.data?.bridge },
  ];
  return (
    <Sheet id="prefs" titleId="prefsTitle" onClose={onClose}>
      <SheetTitle id="prefsTitle" onClose={onClose}>
        Einstellungen
      </SheetTitle>
      <div className="inline">
        Dunkler Modus
        <button
          type="button"
          className="switch"
          role="switch"
          aria-checked={prefs.dark}
          aria-label="Dunkler Modus"
          onClick={prefs.toggle}
        />
      </div>
      <Presets
        label="Schlummerdauer"
        unit="Min."
        values={snoozeTimes}
        current={prefs.snooze}
        onChange={(snooze) => prefs.set((v) => ({ ...v, snooze }))}
      />
      <Presets
        label="Dauer der Vorschau"
        unit="Sek."
        values={speeds}
        current={prefs.speed}
        onChange={(speed) => prefs.set((v) => ({ ...v, speed }))}
      />
      <div className="inline">
        Zeitzone für neue Wecker<small>{localZone}</small>
      </div>
      <div className="inline">
        <strong>Verbindung</strong>
        <IconButton
          icon="repeat"
          label="Verbindung prüfen"
          disabled={status.isFetching}
          onClick={() => void status.refetch()}
        />
      </div>
      {status.error ? (
        <Feedback>{messageFor(status.error)}</Feedback>
      ) : (
        <div className="checks">
          {checks.map((c) => (
            <small key={c.label}>
              <Icon name={c.ready ? "check" : c.ready === false ? "warning" : "more"} />
              {c.label}
              <span className="sr-only">
                {c.ready ? " bereit" : c.ready === false ? " nicht bereit" : " wird geprüft"}
              </span>
            </small>
          ))}
        </div>
      )}
      <p className="note">
        Darstellung, Vorschau und Schlummerdauer gelten auf diesem Gerät. Deine Wecker laufen auf
        dem Server weiter, auch wenn du die Verbindung trennst.
      </p>
      <button className="secondary disconnect" type="button" onClick={disconnect}>
        Verbindung trennen
      </button>
    </Sheet>
  );
}
