import type { AlarmResponse, Weekday } from "@huerise/api";
import { Temporal } from "@js-temporal/polyfill";

export const weekdays: Weekday[] = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
export const dayNames = {
  mon: "Mo",
  tue: "Di",
  wed: "Mi",
  thu: "Do",
  fri: "Fr",
  sat: "Sa",
  sun: "So",
};
export const localZone = Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";

export function pad(n: number) {
  return String(n).padStart(2, "0");
}

export function asClock(seconds: number, precise = false) {
  const value = ((Math.floor(seconds) % 86400) + 86400) % 86400;
  const time = `${pad(Math.floor(value / 3600))}:${pad(Math.floor(value / 60) % 60)}`;
  return precise ? `${time}:${pad(value % 60)}` : time;
}

export function secondsOf(time: string) {
  const value = Temporal.PlainTime.from(time);
  return value.hour * 3600 + value.minute * 60 + value.second;
}

export function durationLabel(seconds: number) {
  const minutes = Math.floor(seconds / 60);
  const rest = seconds % 60;
  return [minutes && `${minutes} Min.`, rest && `${rest} Sek.`].filter(Boolean).join(" ");
}

export function zoned(instant: string | number, timezone: string) {
  const value =
    typeof instant === "string"
      ? Temporal.Instant.from(instant)
      : Temporal.Instant.fromEpochMilliseconds(instant);
  return value.toZonedDateTimeISO(timezone);
}

export function instantTime(instant: string, timezone = localZone, precise = false) {
  return zoned(instant, timezone)
    .toPlainTime()
    .toString({ smallestUnit: precise ? "second" : "minute" });
}

export function onDay(day: string, wakeTime: string, timezone: string) {
  return Temporal.PlainDate.from(day).toZonedDateTime({ timeZone: timezone, plainTime: wakeTime });
}

export function earliestDay(wakeTime: string, timezone: string, now: number) {
  const today = zoned(now, timezone).toPlainDate();
  return onDay(today.toString(), wakeTime, timezone).epochMilliseconds > now
    ? today.toString()
    : today.add({ days: 1 }).toString();
}

function relativeDay(date: Temporal.PlainDate, today: Temporal.PlainDate) {
  if (date.equals(today)) return "Heute";
  if (date.equals(today.add({ days: 1 }))) return "Morgen";
}

export function dateLabel(date: string, timezone: string, now: number) {
  const day = Temporal.PlainDate.from(date);
  const today = zoned(now, timezone).toPlainDate();
  const prefix = relativeDay(day, today) || day.toLocaleString("de-DE", { weekday: "short" });
  const suffix = day.toLocaleString("de-DE", {
    day: "numeric",
    month: "long",
    year: day.year === today.year ? undefined : "numeric",
  });
  return `${prefix}, ${suffix}`;
}

export function countdown(instant: string, timezone: string, now: number) {
  const wake = zoned(instant, timezone);
  const date = wake.toPlainDate();
  const today = zoned(now, timezone).toPlainDate();
  const day =
    relativeDay(date, today) ||
    date.toLocaleString(
      "de-DE",
      today.until(date).days < 7 ? { weekday: "long" } : { day: "numeric", month: "long" },
    );
  const total = Math.max(0, Math.ceil((wake.epochMilliseconds - now) / 60000));
  const days = Math.floor(total / 1440);
  const hours = Math.floor(total / 60) % 24;
  const minutes = total % 60;
  const parts = [
    days && `${days} ${days === 1 ? "Tag" : "Tagen"}`,
    hours && `${hours} Std.`,
    minutes && !days && `${minutes} Min.`,
  ];
  return { day, remaining: total ? `in ${parts.filter(Boolean).join(" ")}` : "Jetzt" };
}

export function repeatLabel(days: Weekday[], date: string | null) {
  if (date)
    return Temporal.PlainDate.from(date).toLocaleString("de-DE", {
      day: "numeric",
      month: "short",
    });
  if (days.length === 7) return "Täglich";
  if (days.join() === "mon,tue,wed,thu,fri") return "Mo – Fr";
  return days.map((d) => dayNames[d]).join(", ") || "Tage auswählen";
}

export function upcoming(alarms: AlarmResponse[], now: number) {
  let nearest: AlarmResponse | undefined;
  let earliest = Infinity;
  for (const alarm of alarms) {
    if (!alarm.enabled || !alarm.nextWakeAt) continue;
    const wake = Date.parse(alarm.nextWakeAt);
    if (wake > now && wake < earliest) {
      nearest = alarm;
      earliest = wake;
    }
  }
  return nearest;
}
