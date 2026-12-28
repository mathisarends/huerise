import type { SceneResponse } from "@huerise/api/huerise";
import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { messageFor, useApi } from "../api";
import { ArtImage, Dot, Feedback, Icon, IconButton, Sheet, SheetTitle } from "../components/ui";
import { durationLabel } from "../time";
import { type Choice, describeScene, sceneLabel } from "./catalog";
import { Duration } from "./Duration";

export function SceneSearch({ term, setTerm }: { term: string; setTerm: (value: string) => void }) {
  return (
    <label className="scene-search">
      <Icon name="search" />
      <input
        type="search"
        placeholder="Szene oder Raum suchen"
        aria-label="Szene oder Raum suchen"
        value={term}
        onChange={(event) => setTerm(event.target.value)}
      />
    </label>
  );
}

export function filtered(choices: Choice[], term: string) {
  return choices.filter((choice) =>
    sceneLabel(choice).toLowerCase().includes(term.trim().toLowerCase()),
  );
}

interface Props {
  choices: Choice[];
  onNew: (choice?: Choice) => void;
  onPreview: (choice: Choice) => void;
  onStart: (choice: Choice) => void;
  loading: boolean;
  refresh: () => void;
}

export function Scenes({ choices, onNew, onPreview, onStart, loading, refresh }: Props) {
  const [term, setTerm] = useState("");
  const visible = filtered(choices, term);
  return (
    <section id="scenes">
      <div className="section-title">
        <h1>Lichtszenen</h1>
        <IconButton
          icon="repeat"
          label="Szenen aktualisieren"
          disabled={loading}
          onClick={refresh}
        />
      </div>
      {(choices.length > 6 || term) && <SceneSearch term={term} setTerm={setTerm} />}
      {!choices.length && !loading && (
        <div className="empty-list">
          <p>
            Hier erscheinen deine Hue-Szenen und Lichtprofile. Du kannst einen Wecker auch mit dem
            Namen einer Szene einrichten.
          </p>
          <button className="secondary" type="button" onClick={() => onNew()}>
            <Icon name="plus" />
            Wecker erstellen
          </button>
        </div>
      )}
      {!choices.length && loading && <p className="empty-list">Lichtszenen werden geladen …</p>}
      {!!choices.length && !visible.length && (
        <p className="empty-list">Keine passende Szene gefunden.</p>
      )}
      <div id="sceneList">
        {visible.map((choice) => (
          <article className="scene-card" key={choice.key}>
            <ArtImage art={choice.art} />
            <div>
              <h2>{choice.title}</h2>
              <p>
                {choice.subtitle}
                {choice.brightness !== null && (
                  <>
                    {choice.subtitle && <Dot />}Ø {choice.brightness} %
                  </>
                )}
                {choice.profile && (
                  <>
                    <Dot />
                    {durationLabel(choice.durationSeconds)}
                  </>
                )}
              </p>
            </div>
            {choice.available ? (
              <div className="scene-actions">
                <button type="button" className="glass" onClick={() => onPreview(choice)}>
                  <Icon name="play" />
                  Vorschau
                </button>
                <IconButton
                  className="glass"
                  icon="plus"
                  label={`Wecker mit ${choice.title} erstellen`}
                  onClick={() => onNew(choice)}
                />
                <IconButton
                  className="glass"
                  icon="sunrise"
                  label={`${choice.title} jetzt starten`}
                  onClick={() => onStart(choice)}
                />
              </div>
            ) : (
              <p>Schaltet keine Lampen ein</p>
            )}
          </article>
        ))}
      </div>
    </section>
  );
}

export function StartSunrise({
  choice,
  onClose,
  onStarted,
}: {
  choice: Choice;
  onClose: () => void;
  onStarted: () => void;
}) {
  const api = useApi();
  const [seconds, setSeconds] = useState(choice.durationSeconds);
  const start = useMutation({
    mutationFn: () => api.start({ body: { scene: choice.scene, durationSeconds: seconds } }),
    onSuccess: onStarted,
  });
  const busy = start.isPending;
  return (
    <Sheet
      id="start"
      titleId="startTitle"
      onClose={() => {
        if (!busy) onClose();
      }}
    >
      <SheetTitle
        id="startTitle"
        onClose={() => {
          if (!busy) onClose();
        }}
      >
        Licht jetzt einschalten?
      </SheetTitle>
      <div className="scene-summary">
        <ArtImage art={choice.art} className="swatch" />
        <strong>{sceneLabel(choice)}</strong>
      </div>
      <p className="note">
        Die Lampen schalten sich sofort ein und werden bis zur Helligkeit dieser Szene heller. Deine
        Wecker bleiben unverändert.
      </p>
      <fieldset disabled={busy}>
        <Duration value={seconds} onChange={setSeconds} />
      </fieldset>
      {start.error && <Feedback>{messageFor(start.error)}</Feedback>}
      <div className="confirm-actions">
        <button type="button" className="secondary" disabled={busy} onClick={onClose}>
          Abbrechen
        </button>
        <button
          type="button"
          className="primary"
          disabled={busy || !seconds}
          onClick={() => start.mutate()}
        >
          {busy ? "Starte …" : "Licht starten"}
        </button>
      </div>
    </Sheet>
  );
}

export function ScenePicker({
  choices,
  scenes,
  current,
  onSelect,
  onClose,
}: {
  choices: Choice[];
  scenes: SceneResponse[];
  current: Choice;
  onSelect: (choice: Choice) => void;
  onClose: () => void;
}) {
  const [term, setTerm] = useState("");
  const [manual, setManual] = useState(!choices.length);
  const [reference, setReference] = useState(current.scene);
  const visible = filtered(choices, term);
  return (
    <Sheet id="library" titleId="pickerTitle" onClose={onClose}>
      <SheetTitle id="pickerTitle" onClose={onClose}>
        Lichtszene wählen
      </SheetTitle>
      {manual ? (
        <form
          onSubmit={(event) => {
            event.preventDefault();
            if (reference.trim())
              onSelect(
                describeScene(
                  {
                    scene: reference.trim(),
                    profile: null,
                    durationSeconds: current.durationSeconds,
                  },
                  scenes,
                ),
              );
          }}
        >
          <label>
            Szene oder ID
            <input
              className="manual-field"
              placeholder="Raum/Szene"
              value={reference}
              onChange={(event) => setReference(event.target.value)}
            />
          </label>
          <p className="note">
            Gib den genauen Namen der Hue-Szene ein, zum Beispiel Schlafzimmer/Morgenrot. Die Bridge
            prüft den Namen beim Start.
          </p>
          <div className="confirm-actions">
            <button
              type="button"
              className="secondary"
              onClick={() => (choices.length ? setManual(false) : onClose())}
            >
              Zurück
            </button>
            <button type="submit" className="primary" disabled={!reference.trim()}>
              Übernehmen
            </button>
          </div>
        </form>
      ) : (
        <>
          <SceneSearch term={term} setTerm={setTerm} />
          <div className="picker-list">
            {visible.map((choice) => (
              <button
                type="button"
                key={choice.key}
                disabled={!choice.available}
                onClick={() => onSelect(choice)}
              >
                <ArtImage art={choice.art} className="swatch" />
                <span className="details">
                  <span>{choice.title}</span>
                  <small>
                    {choice.available ? choice.subtitle : "Keine aktiven Lampen"}
                    {choice.profile && (
                      <>
                        <Dot />
                        {durationLabel(choice.durationSeconds)}
                      </>
                    )}
                  </small>
                </span>
                {choice.key === current.key && <Icon name="check" />}
              </button>
            ))}
            {!visible.length && <p className="note">Keine passende Szene gefunden.</p>}
          </div>
          <button type="button" className="secondary manual" onClick={() => setManual(true)}>
            Name oder ID eingeben
          </button>
        </>
      )}
    </Sheet>
  );
}
