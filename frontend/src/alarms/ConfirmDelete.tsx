import type { AlarmResponse } from "@huerise/api/huerise";
import { useMutation } from "@tanstack/react-query";
import { messageFor, useApi } from "../api";
import { ArtImage, Dot, Feedback, Icon, Sheet } from "../components/ui";
import type { Art } from "../scenes/catalog";
import { repeatLabel } from "../time";

interface Props {
  alarm: AlarmResponse;
  art: Art;
  onClose: () => void;
  onDeleted: () => void;
}

export function ConfirmDelete({ alarm, art, onClose, onDeleted }: Props) {
  const api = useApi();
  const removal = useMutation({
    mutationFn: () => api.deleteAlarm({ alarmId: alarm.id, expectedRevision: alarm.revision }),
    onSuccess: onDeleted,
  });
  const busy = removal.isPending;
  return (
    <Sheet
      id="confirmDelete"
      titleId="deleteTitle"
      describedBy="deleteSummary deleteHint"
      onClose={() => {
        if (!busy) onClose();
      }}
    >
      <div id="deleteSummary">
        <ArtImage art={art} />
        <time>{alarm.wakeTime.slice(0, 5)}</time>
        <span>
          {alarm.name || "Wecker"}
          <Dot />
          {repeatLabel(alarm.weekdays, alarm.onDate)}
        </span>
      </div>
      <div className="confirm-body">
        <h2 id="deleteTitle">Wecker löschen?</h2>
        <p id="deleteHint">
          {alarm.onDate
            ? "Dieser einmalige Wecker wird aus deiner Liste entfernt."
            : "Damit entfernst du auch alle Wiederholungen dieses Weckers."}{" "}
          Ein laufender Sonnenaufgang bleibt aktiv.
        </p>
        {removal.error && <Feedback>{messageFor(removal.error)}</Feedback>}
        <div className="confirm-actions">
          <button type="button" className="secondary" disabled={busy} onClick={onClose}>
            Abbrechen
          </button>
          <button
            type="button"
            className="primary"
            id="deleteAlarm"
            disabled={busy}
            onClick={() => removal.mutate()}
          >
            <Icon name="trash" />
            {busy ? "Lösche …" : "Löschen"}
          </button>
        </div>
      </div>
    </Sheet>
  );
}
