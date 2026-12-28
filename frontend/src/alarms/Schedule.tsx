import type { Weekday } from "@huerise/api/huerise";
import { Temporal } from "@js-temporal/polyfill";
import { useLayoutEffect, useRef, useState } from "react";
import { Icon, IconButton } from "../components/ui";
import { dateLabel, dayNames, earliestDay, repeatLabel, weekdays } from "../time";
import { type Draft, scheduleIssue, selectedDate } from "./draft";

interface Props {
  draft: Draft;
  change: (changes: Partial<Draft>) => void;
  now: number;
  calendar: boolean;
  showCalendar: (show: boolean) => void;
}

function Calendar({
  draft,
  now,
  choose,
}: Pick<Props, "draft" | "now"> & { choose: (date: string) => void }) {
  const selected = selectedDate(draft, now);
  const minimum = earliestDay(draft.wakeTime, draft.timezone, now);
  const [month, setMonth] = useState(() =>
    Temporal.PlainDate.from(
      Temporal.PlainDate.compare(selected, minimum) < 0 ? minimum : selected,
    ).with({ day: 1 }),
  );
  const grid = useRef<HTMLDivElement>(null);
  const days = Array.from({ length: month.daysInMonth }, (_, index) =>
    month.with({ day: index + 1 }),
  );
  useLayoutEffect(() => {
    grid.current?.scrollIntoView({ block: "nearest" });
  }, []);
  return (
    <div id="calendarGrid" ref={grid}>
      <div className="month-nav">
        <IconButton
          icon="down"
          id="prevMonth"
          label="Voriger Monat"
          disabled={month.toString().slice(0, 7) <= minimum.slice(0, 7)}
          onClick={() => setMonth(month.subtract({ months: 1 }))}
        />
        <strong id="month" aria-live="polite">
          {month.toLocaleString("de-DE", { month: "long", year: "numeric" })}
        </strong>
        <IconButton
          icon="down"
          id="nextMonth"
          label="Nächster Monat"
          disabled={month.year >= 9998 && month.month === 12}
          onClick={() => setMonth(month.add({ months: 1 }))}
        />
      </div>
      <div id="dates">
        {weekdays.map((d) => (
          <span key={d}>{dayNames[d]}</span>
        ))}
        {days.map((day) => {
          const date = day.toString();
          return (
            <button
              type="button"
              key={date}
              style={day.day === 1 ? { gridColumn: day.dayOfWeek } : undefined}
              disabled={date < minimum}
              aria-pressed={selected === date}
              aria-label={dateLabel(date, draft.timezone, now)}
              onClick={() => choose(date)}
            >
              {day.day}
            </button>
          );
        })}
      </div>
    </div>
  );
}

export function scheduleLabel(draft: Draft, now: number) {
  return draft.mode === "once"
    ? dateLabel(selectedDate(draft, now), draft.timezone, now)
    : repeatLabel(draft.weekdays, null);
}

export function Schedule({ draft, change, now, calendar, showCalendar }: Props) {
  const once = draft.mode === "once";
  const issue = scheduleIssue(draft, now);
  const button = useRef<HTMLButtonElement>(null);
  function toggle(day: Weekday) {
    const current = draft.weekdays;
    change({
      weekdays: weekdays.filter((d) => (d === day ? !current.includes(d) : current.includes(d))),
    });
  }
  return (
    <fieldset aria-label="Wiederholung">
      <div className="segments">
        <label>
          <input
            type="radio"
            name="mode"
            value="weekly"
            checked={!once}
            onChange={() => {
              change({ mode: "weekly" });
              showCalendar(false);
            }}
          />
          <Icon name="repeat" />
          Wöchentlich
        </label>
        <label>
          <input
            type="radio"
            name="mode"
            value="once"
            checked={once}
            onChange={() => change({ mode: "once" })}
          />
          <Icon name="calendar" />
          Einmalig
        </label>
      </div>
      {once ? (
        <>
          <button
            type="button"
            id="dateField"
            ref={button}
            aria-expanded={calendar}
            aria-controls={calendar ? "calendarGrid" : undefined}
            onClick={() => showCalendar(!calendar)}
          >
            <Icon name="calendar" />
            <span>{scheduleLabel(draft, now)}</span>
            <Icon name="down" />
          </button>
          {calendar && (
            <Calendar
              draft={draft}
              now={now}
              choose={(date) => {
                change({ date });
                showCalendar(false);
                button.current?.focus();
              }}
            />
          )}
        </>
      ) : (
        <div className="days">
          {weekdays.map((d) => (
            <button
              type="button"
              key={d}
              aria-pressed={draft.weekdays.includes(d)}
              onClick={() => toggle(d)}
            >
              {dayNames[d]}
            </button>
          ))}
        </div>
      )}
      {issue && (
        <p id={once ? "dateError" : "dayError"} role="alert">
          {issue}
        </p>
      )}
    </fieldset>
  );
}
