import type { CSSProperties } from "react";
import { useId, useState } from "react";
import { Icon } from "../components/ui";
import { durationLabel } from "../time";

interface Props {
  value: number;
  onChange: (value: number) => void;
}

export function Duration({ value, onChange }: Props) {
  const id = useId();
  const [precise, setPrecise] = useState<boolean>();
  const minutes = Math.floor(value / 60);
  const seconds = value % 60;
  const position = (n: number) => `${(100 * (n - 5)) / 55}%`;
  const regular = value >= 300 && value <= 3600 && value % 300 === 0;
  const exact = precise ?? !regular;
  const slider = Math.max(5, Math.min(60, Math.round(value / 300) * 5));
  return (
    <div className="duration">
      <div className="duration-head">
        <label htmlFor={id}>Lichtdauer</label>
        <button
          type="button"
          className="duration-value"
          aria-label={exact ? "Zum Regler" : "Lichtdauer genau einstellen"}
          aria-expanded={exact}
          onClick={() => setPrecise(!exact)}
        >
          {exact ? "Zum Regler" : durationLabel(value) || "0 Sek."}
          <Icon name={exact ? "repeat" : "edit"} />
        </button>
      </div>
      {exact ? (
        <div className="exact-duration">
          <label>
            <input
              id={id}
              type="number"
              inputMode="numeric"
              min={0}
              max={100}
              value={minutes}
              onFocus={(event) => event.target.select()}
              onChange={(event) => {
                setPrecise(true);
                onChange(
                  Math.min(
                    6000,
                    Math.max(0, Math.floor(Number(event.target.value))) * 60 + seconds,
                  ),
                );
              }}
            />
            Min.
          </label>
          <label>
            <input
              type="number"
              inputMode="numeric"
              min={0}
              max={minutes === 100 ? 0 : 59}
              value={seconds}
              onFocus={(event) => event.target.select()}
              onChange={(event) => {
                setPrecise(true);
                onChange(
                  minutes * 60 +
                    Math.min(
                      minutes === 100 ? 0 : 59,
                      Math.max(0, Math.floor(Number(event.target.value))),
                    ),
                );
              }}
            />
            Sek.
          </label>
        </div>
      ) : (
        <>
          <div
            className="duration-control"
            style={
              {
                "--progress": position(slider),
                "--turn": `${(slider - 30) * 3}deg`,
              } as CSSProperties
            }
          >
            <div className="duration-track" aria-hidden="true">
              <span className="duration-sun">
                <Icon name="sun" />
              </span>
            </div>
            <input
              type="range"
              id={id}
              className="duration-input"
              min="5"
              max="60"
              step="5"
              value={slider}
              aria-valuetext={durationLabel(value) || "0 Sek."}
              onChange={(event) => onChange(Number(event.target.value) * 60)}
            />
          </div>
          <div className="duration-marks">
            {[5, 15, 30, 45, 60].map((n) => (
              <button
                type="button"
                aria-label={`${n} Minuten`}
                key={n}
                aria-pressed={value === n * 60}
                style={{ "--position": position(n) } as CSSProperties}
                onClick={() => onChange(n * 60)}
              >
                {n}
              </button>
            ))}
          </div>
        </>
      )}
      {value === 0 && <p className="danger">Mindestens eine Sekunde.</p>}
    </div>
  );
}
