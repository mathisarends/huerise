import type { AlarmResponse } from "@huerise/api/huerise";
import { useMutation } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { type Act, Alarms, Options, skipped } from "./alarms/Alarms";
import { ConfirmDelete } from "./alarms/ConfirmDelete";
import { type EditorRequest, initialDraft, timeline } from "./alarms/draft";
import { Editor } from "./alarms/Editor";
import { messageFor, useApi, useCatalog, useSchedules, useStatus } from "./api";
import { type Preferences, Settings, ThemeButton } from "./components/Settings";
import { ArtImage, Brand, Feedback, Icon, IconButton } from "./components/ui";
import { History, LiveRun } from "./Runs";
import { type Choice, describeScene } from "./scenes/catalog";
import { Preview, type PreviewPlan } from "./scenes/Preview";
import { Scenes, StartSunrise } from "./scenes/Scenes";
import { onDay } from "./time";

const pages = [
  { id: "alarms", label: "Wecker", icon: "alarm" },
  { id: "scenes", label: "Lichtszenen", icon: "layers" },
  { id: "history", label: "Verlauf", icon: "history" },
] as const;
type Page = (typeof pages)[number]["id"];
type Panel =
  | { kind: "settings" }
  | { kind: "options"; alarm: AlarmResponse }
  | { kind: "editor"; request: EditorRequest }
  | { kind: "start"; choice: Choice };
type Notice = { text: string; action?: () => void; label?: string };
type Change = { mode: "skip" | "undo" | "toggle"; alarm: AlarmResponse };

export function Dashboard({ prefs, disconnect }: { prefs: Preferences; disconnect: () => void }) {
  const api = useApi();
  const { library, scenes, profiles } = useCatalog();
  const status = useStatus();
  const { alarms, active } = useSchedules();
  const [page, setPage] = useState<Page>("alarms");
  const [panel, setPanel] = useState<Panel | null>(null);
  const [remove, setRemove] = useState<AlarmResponse | null>(null);
  const [preview, setPreview] = useState<PreviewPlan | null>(null);
  const [notice, setNotice] = useState<Notice | null>(null);
  useEffect(() => {
    if (!notice) return;
    const id = setTimeout(() => setNotice(null), 6500);
    return () => clearTimeout(id);
  }, [notice]);

  function notify(text: string) {
    setNotice({ text });
  }
  function show(next: Page) {
    setPanel(null);
    setPage(next);
    window.scrollTo(0, 0);
  }
  function edit(request: EditorRequest) {
    setPanel({ kind: "editor", request: { choice: library.preferred, ...request } });
  }
  function play(choice: Choice, alarm?: AlarmResponse) {
    const { wake } = timeline(initialDraft({ alarm, choice }), Date.now(), alarm);
    setPreview({ choice, wake });
  }

  const change = useMutation({
    mutationFn: ({ mode, alarm }: Change) => {
      const args = { alarmId: alarm.id, expectedRevision: alarm.revision };
      if (mode === "skip") return api.skipNext(args);
      if (mode === "undo") return api.undoSkip(args);
      return api.updateAlarm({ ...args, body: { enabled: !alarm.enabled } });
    },
    onSuccess: (alarm, { mode }) => {
      if (mode === "skip") {
        setNotice({
          text: `${alarm.wakeTime.slice(0, 5)} einmal übersprungen`,
          label: "Rückgängig",
          action: () => change.mutate({ mode: "undo", alarm }),
        });
      } else if (mode === "undo") notify("Überspringen aufgehoben");
      else notify(alarm.enabled ? "Wecker aktiviert" : "Wecker deaktiviert");
    },
    onError: (error) => notify(messageFor(error)),
  });

  const act: Act = (action, alarm) => {
    setPanel(null);
    if (action === "preview") return play(describeScene(alarm, library.scenes), alarm);
    if (action === "options") return setPanel({ kind: "options", alarm });
    if (action === "remove") return setRemove(alarm);
    if (action === "toggle" && !alarm.enabled && alarm.onDate) {
      if (onDay(alarm.onDate, alarm.wakeTime, alarm.timezone).epochMilliseconds <= Date.now())
        return edit({ alarm, shortcut: "reactivate" });
      if (skipped(alarm, Date.now())) return change.mutate({ mode: "undo", alarm });
    }
    change.mutate({ mode: action, alarm });
  };

  function refresh() {
    void scenes.refetch();
    void profiles.refetch();
    void status.refetch();
    void alarms.refetch();
    void active.refetch();
  }

  const runs = active.data ?? [];
  const connectionError = alarms.error || active.error;
  const warning = connectionError
    ? messageFor(connectionError)
    : status.data && (!status.data.database || !status.data.scheduler)
      ? "Zeitplanung nicht bereit. Prüfe den Server."
      : scenes.error
        ? `${messageFor(scenes.error)} Du kannst Wecker weiter bearbeiten.`
        : profiles.error
          ? messageFor(profiles.error)
          : null;

  return (
    <div className="app">
      <header className="topbar">
        <Brand onHome={() => show("alarms")} />
        <nav aria-label="Hauptnavigation">
          {pages.map((link) => (
            <button
              type="button"
              key={link.id}
              onClick={() => show(link.id)}
              aria-current={page === link.id ? "page" : undefined}
            >
              <Icon name={link.icon} />
              {link.label}
              {link.id === "alarms" && !!runs.length && page !== "alarms" && (
                <span className="live-dot">
                  <span className="sr-only">Licht aktiv</span>
                </span>
              )}
            </button>
          ))}
        </nav>
        <div className="tools">
          <ThemeButton prefs={prefs} />
          <IconButton
            label="Einstellungen"
            icon="settings"
            onClick={() => setPanel({ kind: "settings" })}
          />
        </div>
      </header>
      <main>
        {warning && (
          <div className="banner">
            <Feedback>{warning}</Feedback>
            <IconButton icon="repeat" label="Erneut versuchen" onClick={refresh} />
          </div>
        )}
        {page === "alarms" && (
          <>
            {runs.map((run) => (
              <LiveRun
                key={run.id}
                run={run}
                library={library}
                snooze={prefs.snooze}
                notify={notify}
              />
            ))}
            {alarms.data ? (
              <Alarms
                alarms={alarms.data}
                live={runs.length > 0}
                library={library}
                act={act}
                edit={edit}
                pending={change.isPending ? change.variables.alarm.id : undefined}
              />
            ) : (
              alarms.isPending && (
                <div className="hero empty">
                  <ArtImage art="dawn" />
                  <p role="status">Wecker werden geladen …</p>
                </div>
              )
            )}
          </>
        )}
        {page === "scenes" && (
          <Scenes
            choices={library.choices}
            loading={scenes.isFetching || profiles.isFetching}
            refresh={refresh}
            onNew={(choice) => edit({ choice: choice ?? library.preferred })}
            onPreview={(choice) => play(choice)}
            onStart={(choice) => setPanel({ kind: "start", choice })}
          />
        )}
        {page === "history" && <History library={library} />}
      </main>
      {notice && (
        <div id="toast" role="status">
          {notice.text}
          {notice.action && (
            <button
              type="button"
              onClick={() => {
                setNotice(null);
                notice.action?.();
              }}
            >
              {notice.label}
            </button>
          )}
        </div>
      )}
      {panel?.kind === "settings" && (
        <Settings prefs={prefs} onClose={() => setPanel(null)} disconnect={disconnect} />
      )}
      {panel?.kind === "options" && (
        <Options alarm={panel.alarm} act={act} edit={edit} onClose={() => setPanel(null)} />
      )}
      {panel?.kind === "start" && (
        <StartSunrise
          choice={panel.choice}
          onClose={() => setPanel(null)}
          onStarted={() => {
            show("alarms");
            notify("Lichtverlauf gestartet");
          }}
        />
      )}
      {panel?.kind === "editor" && (
        <Editor
          request={panel.request}
          library={library}
          onClose={() => setPanel(null)}
          onDelete={setRemove}
          onPreview={setPreview}
          onSaved={() => {
            show("alarms");
            notify(panel.request.alarm ? "Wecker gespeichert" : "Wecker erstellt");
          }}
        />
      )}
      {remove && (
        <ConfirmDelete
          alarm={remove}
          art={describeScene(remove, library.scenes).art}
          onClose={() => setRemove(null)}
          onDeleted={() => {
            setRemove(null);
            setPanel(null);
            setNotice({
              text: "Wecker gelöscht",
              label: "Neu anlegen",
              action: () => edit({ copy: remove }),
            });
          }}
        />
      )}
      {preview && <Preview plan={preview} prefs={prefs} onClose={() => setPreview(null)} />}
    </div>
  );
}
