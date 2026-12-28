import type { AlarmResponse, CreateAlarm, UpdateAlarm, Weekday } from "@huerise/api/huerise";
import { Temporal } from "@js-temporal/polyfill";
import type { Choice, LightPlan } from "../scenes/catalog";
import { earliestDay, localZone, onDay, weekdays, zoned } from "../time";

export type EditorRequest = {
  alarm?: AlarmResponse;
  copy?: AlarmResponse;
  shortcut?: "time" | "light" | "reactivate";
  choice?: Choice;
};

export type Draft = LightPlan & {
  name: string;
  wakeTime: string;
  timezone: string;
  mode: "weekly" | "once";
  date: string | null;
  weekdays: Weekday[];
  enabled: boolean;
  applyProfile: boolean;
};

export function initialDraft(
  { alarm: existing, copy, shortcut, choice }: EditorRequest,
  now = Date.now(),
): Draft {
  const alarm = existing ?? copy;
  const reactivating = shortcut === "reactivate";
  const expiredCopy = copy?.onDate && copy.onDate < earliestDay(copy.wakeTime, copy.timezone, now);
  return {
    name: alarm?.name ?? "",
    wakeTime: alarm?.wakeTime ?? "07:30",
    timezone: alarm?.timezone ?? localZone,
    mode: alarm?.onDate ? "once" : "weekly",
    date: reactivating || expiredCopy ? null : (alarm?.onDate ?? null),
    weekdays: alarm?.weekdays.length ? alarm.weekdays : weekdays.slice(0, 5),
    scene: alarm?.scene ?? choice?.scene ?? "",
    profile: copy ? null : alarm ? alarm.profile : (choice?.profile ?? null),
    durationSeconds: alarm?.durationSeconds ?? choice?.durationSeconds ?? 1800,
    enabled: reactivating || (alarm?.enabled ?? true),
    applyProfile: false,
  };
}

export function selectLight(draft: Draft, choice: Choice): Draft {
  return {
    ...draft,
    profile: choice.profile,
    scene: choice.scene,
    applyProfile: Boolean(choice.profile),
    durationSeconds: choice.profile ? choice.durationSeconds : draft.durationSeconds,
  };
}

export function selectedDate(draft: Draft, now: number) {
  return draft.date ?? earliestDay(draft.wakeTime, draft.timezone, now);
}

export function scheduleIssue(draft: Draft, now: number) {
  if (draft.mode === "weekly")
    return draft.weekdays.length ? null : "Wähle mindestens einen Wochentag.";
  if (
    draft.enabled &&
    selectedDate(draft, now) < earliestDay(draft.wakeTime, draft.timezone, now)
  ) {
    return "Wähle eine Weckzeit in der Zukunft.";
  }
  return null;
}

function schedule(draft: Draft, now: number) {
  return draft.mode === "once"
    ? { onDate: selectedDate(draft, now) }
    : { weekdays: draft.weekdays };
}

function sameDays(draft: Draft, alarm: AlarmResponse, now: number) {
  return draft.mode === "once"
    ? selectedDate(draft, now) === alarm.onDate
    : !alarm.onDate && draft.weekdays.join() === alarm.weekdays.join();
}

function source(draft: Draft) {
  return draft.profile ? { profile: draft.profile } : { scene: draft.scene.trim() };
}

export function createBody(draft: Draft, now: number): CreateAlarm {
  return {
    name: draft.name.trim() || null,
    wakeTime: draft.wakeTime,
    timezone: draft.timezone,
    durationSeconds: draft.durationSeconds,
    enabled: draft.enabled,
    ...source(draft),
    ...schedule(draft, now),
  };
}

export function updateBody(draft: Draft, alarm: AlarmResponse, now: number): UpdateAlarm {
  const changes: UpdateAlarm = {};
  if (draft.name.trim() !== (alarm.name ?? "")) changes.name = draft.name.trim();
  if (draft.enabled !== alarm.enabled) changes.enabled = draft.enabled;
  if (!Temporal.PlainTime.from(draft.wakeTime).equals(alarm.wakeTime))
    changes.wakeTime = draft.wakeTime;
  if (!sameDays(draft, alarm, now)) Object.assign(changes, schedule(draft, now));
  if (draft.applyProfile || draft.profile !== alarm.profile || draft.scene !== alarm.scene) {
    Object.assign(changes, source(draft));
  }
  if (draft.applyProfile || draft.durationSeconds !== alarm.durationSeconds)
    changes.durationSeconds = draft.durationSeconds;
  return changes;
}

function draftWake(draft: Draft, now: number, original?: AlarmResponse) {
  const { wakeTime, timezone } = draft;
  if (
    original?.nextWakeAt &&
    sameDays(draft, original, now) &&
    Temporal.PlainTime.from(wakeTime).equals(original.wakeTime)
  ) {
    return zoned(original.nextWakeAt, timezone);
  }
  if (draft.mode === "once") return onDay(selectedDate(draft, now), wakeTime, timezone);
  let day = Temporal.PlainDate.from(earliestDay(wakeTime, timezone, now));
  if (draft.weekdays.length) {
    for (let i = 0; i < 7; i++) {
      if (draft.weekdays.some((d) => weekdays.indexOf(d) + 1 === day.dayOfWeek)) break;
      day = day.add({ days: 1 });
    }
  }
  return onDay(day.toString(), wakeTime, timezone);
}

export function timeline(draft: Draft, now: number, original?: AlarmResponse) {
  const wake = draftWake(draft, now, original);
  const start = wake.subtract({ seconds: draft.durationSeconds });
  return { wake, start, previousDay: !wake.toPlainDate().equals(start.toPlainDate()) };
}
