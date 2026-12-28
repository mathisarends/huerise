import type { Failure, RunResponse, RunStatus, StopMode } from "@huerise/api/huerise";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { messageFor, useApi } from "./api";
import { ArtImage, Dot, Feedback, Icon, IconButton, Sheet, SheetTitle } from "./components/ui";
import { type Catalog, describeScene } from "./scenes/catalog";
import { instantTime } from "./time";

const statuses: Record<RunStatus, string> = {
  pending: "Wartet",
  starting: "Licht startet",
  dimmed: "Licht gedimmt",
  fading: "Licht wird heller",
  running: "Licht wird heller",
  completed: "Abgeschlossen",
  missed: "Verpasst",
  failed: "Fehlgeschlagen",
  interrupted: "Unterbrochen",
  cancelled: "Beendet",
  snoozed: "Geschlummert",
  skipped: "Übersprungen",
  restored: "Überspringen aufgehoben",
};

const failures: Record<Failure, string> = {
  bridge_unavailable: "Die Hue Bridge ist nicht erreichbar.",
  bridge_not_configured: "Die Hue Bridge ist nicht verbunden.",
  scene_not_found: "Die Szene ist nicht verfügbar.",
  ambiguous_scene: "Die Szene ist nicht eindeutig.",
  light_unreachable: "Eine Lampe ist nicht erreichbar.",
  unconfirmed: "Die Zielhelligkeit konnte nicht bestätigt werden.",
  light_changed: "Das Licht wurde manuell geändert.",
  superseded: "Ein anderer Sonnenaufgang hat übernommen.",
  stop_unconfirmed: "Stopp nicht bestätigt. Bitte prüfe die Lampen.",
};

function statusLabel(run: RunResponse) {
  return run.status === "pending" && run.parentId ? "Schlummert" : statuses[run.status];
}

interface LiveProps {
  library: Catalog;
  snooze: number;
  notify: (text: string) => void;
  run: RunResponse;
}

export function LiveRun({ run, library, snooze, notify }: LiveProps) {
  const api = useApi();
  const [more, setMore] = useState(false);
  const [now, setNow] = useState(Date.now);
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);
  const action = useMutation({
    mutationFn: (mode: StopMode | "snooze") =>
      mode === "snooze"
        ? api.snooze({ runId: run.id, body: { minutes: snooze } })
        : api.cancelRun({ runId: run.id, body: { mode } }),
    onSuccess: (result, mode) => {
      setMore(false);
      notify(
        mode === "snooze"
          ? `Schlummern bis ${instantTime(result.wakeAt)} Uhr`
          : "Lichtverlauf beendet",
      );
    },
    onError: (error) => {
      setMore(false);
      notify(messageFor(error));
    },
  });
  const scene = describeScene(run, library.scenes);
  const target = Date.parse(run.wakeAt);
  const start = Date.parse(run.scheduledAt);
  const elapsed = Math.max(0, Math.min(1, (now - start) / (target - start)));
  const seconds = Math.max(0, Math.ceil((target - now) / 1000));
  const pending = run.status === "pending";
  const active = !action.isPending && seconds > 0;
  return (
    <article className="hero live" aria-label="Aktiver Lichtverlauf">
      <ArtImage art={scene.art} />
      <div className="hero-label">
        <Icon name="sunrise" />
        {!seconds ? "Prüfe Lampen …" : statusLabel(run)}
      </div>
      <time className="hero-time">{instantTime(run.wakeAt)}</time>
      <p>
        {run.alarmName || scene.title}
        {seconds > 0 && (
          <>
            <Dot />
            {seconds > 59 ? `noch ${Math.ceil(seconds / 60)} Min.` : `noch ${seconds} Sek.`}
          </>
        )}
      </p>
      {run.lastError && <p className="run-error">{failures[run.lastError]}</p>}
      <div className="hero-actions">
        {!pending && (
          <button
            type="button"
            className="primary"
            disabled={!active}
            onClick={() => action.mutate("snooze")}
          >
            {snooze} Min. schlummern
          </button>
        )}
        <button
          type="button"
          className="glass"
          disabled={!active}
          onClick={() => action.mutate("off")}
        >
          <Icon name="stop" />
          {pending ? (run.parentId ? "Schlummern beenden" : "Abbrechen") : "Licht aus"}
        </button>
        {!pending && (
          <IconButton
            className="glass"
            label="Weitere Lichtaktionen"
            icon="more"
            disabled={!active}
            onClick={() => setMore(true)}
          />
        )}
      </div>
      {!pending && (
        <div className="live-progress">
          <div style={{ width: `${elapsed * 100}%` }} />
        </div>
      )}
      {more && (
        <Sheet id="options" titleId="liveTitle" onClose={() => setMore(false)}>
          <SheetTitle id="liveTitle" onClose={() => setMore(false)}>
            Lichtverlauf beenden
          </SheetTitle>
          <div id="actions">
            <button type="button" disabled={!active} onClick={() => action.mutate("hold")}>
              <Icon name="pause" />
              Aktuelle Helligkeit halten
            </button>
            <button type="button" disabled={!active} onClick={() => action.mutate("finish")}>
              <Icon name="sun" />
              Sofort auf Zielhelligkeit
            </button>
          </div>
        </Sheet>
      )}
    </article>
  );
}

export function History({ library }: { library: Catalog }) {
  const api = useApi();
  const [limit, setLimit] = useState(50);
  const history = useQuery({
    queryKey: ["schedule", "history", limit],
    queryFn: ({ signal }) => api.listRuns({ limit }, { signal }),
    refetchInterval: 15000,
    placeholderData: (previous) => previous,
  });
  return (
    <section aria-label="Verlauf">
      <div className="section-title">
        <h1>Verlauf</h1>
        <IconButton
          icon="repeat"
          disabled={history.isFetching}
          label="Verlauf aktualisieren"
          onClick={() => void history.refetch()}
        />
      </div>
      {history.error && <Feedback>{messageFor(history.error)}</Feedback>}
      {history.isPending && <p className="empty-list">Verlauf wird geladen …</p>}
      {history.data?.length === 0 && (
        <p className="empty-list">
          Hier erscheinen deine Sonnenaufgänge, Schlummerpausen und übersprungenen Termine.
        </p>
      )}
      <div className="stack" id="events">
        {history.data?.map((run) => {
          const scene = describeScene(run, library.scenes);
          return (
            <article className="event" key={run.id}>
              <div>
                <ArtImage art={scene.art} className="swatch" />
                <div className="details">
                  <span>{statusLabel(run)}</span>
                  <small>
                    {run.alarmName || (run.alarmId ? "Wecker" : "Sofortstart")}
                    <Dot />
                    {scene.title}
                  </small>
                  {run.lastError && <small className="danger">{failures[run.lastError]}</small>}
                </div>
              </div>
              <time dateTime={run.wakeAt}>
                {new Date(run.wakeAt).toLocaleString("de-DE", {
                  day: "numeric",
                  month: "short",
                  hour: "2-digit",
                  minute: "2-digit",
                })}
              </time>
            </article>
          );
        })}
      </div>
      {history.data?.length === limit && limit < 200 && (
        <button
          className="secondary load-more"
          type="button"
          disabled={history.isFetching}
          onClick={() => setLimit((n) => n + 50)}
        >
          Mehr anzeigen
        </button>
      )}
    </section>
  );
}
