import { AlarmId, type AlarmResponse } from "@huerise/api/huerise";
import { describe, expect, it } from "vitest";
import { catalog } from "../scenes/catalog";
import { countdown, earliestDay, upcoming } from "../time";
import {
  createBody,
  initialDraft,
  scheduleIssue,
  selectLight,
  timeline,
  updateBody,
} from "./draft";

const now = Date.parse("2026-12-27T21:00:00Z");
const alarm: AlarmResponse = {
  id: AlarmId.parse("00000000-0000-0000-0000-000000000001"),
  name: "Arbeit",
  enabled: true,
  wakeTime: "07:30:00",
  timezone: "Europe/Berlin",
  onDate: null,
  weekdays: ["mon", "fri"],
  scene: "Schlafzimmer/Morgenrot",
  profile: "default",
  durationSeconds: 95,
  revision: 1,
  nextWakeAt: "2026-12-28T06:30:00Z",
  nextStartAt: "2026-12-28T06:28:25Z",
  lastResult: null,
  lastWakeAt: null,
  skippedWakeAt: null,
};

describe("editor requests", () => {
  it("only patches changes and preserves a saved profile snapshot and seconds", () => {
    const draft = initialDraft({ alarm });
    expect(updateBody({ ...draft, wakeTime: "07:30" }, alarm, now)).toEqual({});
    expect(updateBody({ ...draft, wakeTime: "06:10" }, alarm, now)).toEqual({ wakeTime: "06:10" });
    expect(updateBody({ ...draft, name: "  " }, alarm, now)).toEqual({ name: "" });
    const custom = initialDraft({ alarm: { ...alarm, wakeTime: "07:30:53" } });
    expect(
      updateBody({ ...custom, name: " Neu " }, { ...alarm, wakeTime: "07:30:53" }, now),
    ).toEqual({ name: "Neu" });
  });

  it("keeps dates, weekdays and lighting references mutually exclusive", () => {
    const draft = initialDraft({ alarm });
    const once = { ...draft, mode: "once" as const };
    expect(updateBody(once, alarm, now)).toEqual({ onDate: "2026-12-28" });
    expect(createBody(once, now)).toEqual({
      name: alarm.name,
      timezone: alarm.timezone,
      wakeTime: alarm.wakeTime,
      enabled: true,
      durationSeconds: 95,
      profile: "default",
      onDate: "2026-12-28",
    });
    expect(updateBody({ ...draft, profile: null, scene: "New" }, alarm, now)).toEqual({
      scene: "New",
    });
    expect(scheduleIssue({ ...draft, weekdays: [] }, now)).toBeTruthy();
    expect(scheduleIssue({ ...once, date: "2026-12-26" }, now)).toBeTruthy();
    expect(scheduleIssue(once, now)).toBeNull();
  });

  it("can reapply a changed profile without also sending its scene", () => {
    const draft = initialDraft({ alarm });
    const { preferred } = catalog(
      [],
      [{ name: "default", default: true, scene: "Bedroom/Updated", durationSeconds: 600 }],
    );
    if (!preferred) throw new Error("Missing test profile");
    expect(updateBody(selectLight(draft, preferred), alarm, now)).toEqual({
      profile: "default",
      durationSeconds: 600,
    });
  });

  it("reactivates an expired one-off on the next possible day in its own time zone", () => {
    const expired = {
      ...alarm,
      weekdays: [],
      onDate: "2025-01-03",
      enabled: false,
      nextWakeAt: null,
      nextStartAt: null,
    };
    const draft = initialDraft({ alarm: expired, shortcut: "reactivate" });
    expect(updateBody(draft, expired, now)).toEqual({ enabled: true, onDate: "2026-12-28" });
    const copy = initialDraft({ copy: expired }, now);
    expect(createBody(copy, now)).toMatchObject({
      enabled: false,
      onDate: "2026-12-28",
      scene: alarm.scene,
    });
    expect(earliestDay("07:30", "Pacific/Honolulu", now)).toBe("2026-12-28");
    expect(earliestDay("18:30", "Pacific/Honolulu", now)).toBe("2026-12-27");
  });
});

describe("wake times", () => {
  it("uses the next instant from the server including skipped dates", () => {
    const skipped = { ...alarm, nextWakeAt: "2027-01-01T06:30:00Z" };
    expect(upcoming([skipped, alarm], now)).toBe(alarm);
    expect(upcoming([{ ...alarm, enabled: false }], now)).toBeUndefined();
    expect(
      timeline(initialDraft({ alarm: skipped }), now, skipped)
        .wake.toInstant()
        .toString(),
    ).toBe(skipped.nextWakeAt);
    expect(countdown(alarm.nextWakeAt ?? "", alarm.timezone, now)).toEqual({
      day: "Morgen",
      remaining: "in 9 Std. 30 Min.",
    });
  });
  it("subtracts real seconds across a spring jump and uses the first folded hour in autumn", () => {
    const draft = {
      ...initialDraft({ alarm }),
      mode: "once" as const,
      date: "2027-03-28",
      wakeTime: "02:15",
      durationSeconds: 1800,
    };
    const { start, wake } = timeline(draft, now);
    expect(wake.hour).toBe(3);
    expect(start.toPlainTime().toString()).toBe("01:45:00");
    expect(timeline({ ...draft, date: "2027-10-31" }, now).wake.offset).toBe("+02:00");
    expect(timeline({ ...draft, wakeTime: "00:15" }, now).previousDay).toBe(true);
  });
});
