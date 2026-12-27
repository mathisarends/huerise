import { type KeyboardEvent, type PointerEvent, useLayoutEffect, useRef, useState } from "react";
import { IconButton } from "../components/ui";
import { pad } from "../time";
import { center, type Hand, handFor, point, readDial, turn, type Unit } from "./geometry";

interface Props {
  unit: Unit;
  value: number;
  setUnit: (unit: Unit) => void;
  onChange: (value: number) => void;
  onAccept: () => void;
}

const ticks = Array.from({ length: 60 }, (_, step) => step);
const hours = [
  12, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 0, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23,
];
const minutes = ticks.filter((step) => !(step % 5));
const motion = matchMedia("(prefers-reduced-motion: reduce)");

type Gesture = { id: number; x: number; y: number; before: number; dragged: boolean };

export function Dial({ unit, value, setUnit, onChange, onAccept }: Props) {
  const hour = unit === "hour";
  const label = hour ? "Stunde" : "Minute";
  const limit = hour ? 24 : 60;
  const hand = useRef<SVGLineElement>(null);
  const marker = useRef<SVGGElement>(null);
  const echo = useRef<SVGCircleElement>(null);
  const numbers = useRef<SVGGElement>(null);
  const pointer = useRef<Gesture | null>(null);
  const previous = useRef(unit);
  const position = useRef(handFor(unit, value));
  const [drag, setDrag] = useState<Hand | null>(null);
  const [advancing, setAdvancing] = useState(false);

  useLayoutEffect(() => {
    const line = hand.current,
      tip = marker.current;
    if (!line || !tip) return;
    const switching = previous.current !== unit;
    previous.current = unit;
    const from = position.current;
    const to = handFor(unit, value);
    const delta = turn(from.step, to.step);
    const reach = to.radius - from.radius;
    let frame: number;
    function paint(next: Hand) {
      position.current = next;
      const { x, y } = point(next);
      line?.setAttribute("x2", String(x));
      line?.setAttribute("y2", String(y));
      tip?.setAttribute("transform", `translate(${x} ${y})`);
    }
    function finish() {
      paint(to);
      if (advancing) {
        setAdvancing(false);
        if (unit === "hour") setUnit("minute");
      }
    }
    if (drag) {
      paint(drag);
      return;
    }
    if (motion.matches) {
      finish();
      return;
    }
    if (switching) {
      const { x, y } = point(from);
      echo.current?.setAttribute("cx", String(x));
      echo.current?.setAttribute("cy", String(y));
      echo.current?.animate(
        [
          { opacity: 0.48, scale: 1 },
          { opacity: 0, scale: 1.55 },
        ],
        { duration: 300, easing: "ease-out" },
      );
      numbers.current?.animate(
        [
          { opacity: 0, transform: unit === "hour" ? "scale(1.09)" : "scale(.91)" },
          { opacity: 1, transform: "scale(1)" },
        ],
        { duration: 280, easing: "cubic-bezier(.2,.8,.25,1)" },
      );
    }
    if (Math.abs(delta) < 0.12 && Math.abs(reach) < 1) {
      finish();
      return;
    }
    const start = performance.now();
    const length = switching ? 340 : 130 + Math.abs(delta) * 2;
    function tick(now: number) {
      const t = Math.max(0, Math.min(1, (now - start) / length));
      const ease = switching ? t * t * (3 - 2 * t) : 1 - (1 - t) ** 3;
      paint({ step: from.step + delta * ease, radius: from.radius + reach * ease });
      if (t < 1) frame = requestAnimationFrame(tick);
      else finish();
    }
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [unit, value, advancing, drag, setUnit]);

  function select(event: PointerEvent<HTMLDivElement>, dragged: boolean) {
    const rect = event.currentTarget.getBoundingClientRect();
    const x = ((event.clientX - rect.left) * center * 2) / rect.width - center;
    const y = ((event.clientY - rect.top) * center * 2) / rect.height - center;
    const result = readDial(unit, x, y, dragged);
    if (!result) return false;
    if (result.value !== value) onChange(result.value);
    if (dragged) setDrag(result.hand);
    return true;
  }

  function begin(event: PointerEvent<HTMLDivElement>) {
    if (!event.isPrimary || event.button !== 0 || pointer.current || !select(event, false)) return;
    setAdvancing(false);
    pointer.current = {
      id: event.pointerId,
      x: event.clientX,
      y: event.clientY,
      before: value,
      dragged: false,
    };
    event.currentTarget.setPointerCapture(event.pointerId);
  }
  function move(event: PointerEvent<HTMLDivElement>) {
    const gesture = pointer.current;
    if (!gesture || gesture.id !== event.pointerId) return;
    if (Math.hypot(event.clientX - gesture.x, event.clientY - gesture.y) > 5)
      gesture.dragged = true;
    select(event, gesture.dragged);
  }
  function release(event: PointerEvent<HTMLDivElement>) {
    if (pointer.current?.id !== event.pointerId) return;
    move(event);
    pointer.current = null;
    event.currentTarget.releasePointerCapture(event.pointerId);
    setDrag(null);
    if (hour) setAdvancing(true);
  }
  function cancel(event: PointerEvent<HTMLDivElement>) {
    if (pointer.current?.id !== event.pointerId) return;
    onChange(pointer.current.before);
    pointer.current = null;
    setDrag(null);
  }
  function shift(delta: number) {
    setAdvancing(false);
    onChange((value + delta + limit) % limit);
  }
  function keyboard(event: KeyboardEvent<HTMLDivElement>) {
    const deltas: Record<string, number> = {
      ArrowUp: 1,
      ArrowRight: 1,
      ArrowDown: -1,
      ArrowLeft: -1,
      Home: -value,
      End: limit - 1 - value,
    };
    const delta = deltas[event.key];
    if (delta !== undefined) shift(delta);
    else if (event.key === "Enter" || event.key === " ") onAccept();
    else return;
    event.preventDefault();
  }
  return (
    <div id="timePicker">
      <div
        id="dial"
        role="slider"
        tabIndex={0}
        aria-valuemin={0}
        aria-valuemax={limit - 1}
        aria-label={label}
        aria-valuenow={value}
        data-initial
        onPointerDown={begin}
        onPointerMove={move}
        onPointerUp={release}
        onLostPointerCapture={cancel}
        onKeyDown={keyboard}
      >
        <svg viewBox="0 0 320 320" aria-hidden="true">
          <g id="ticks">
            {ticks.map((i) => (
              <path
                key={i}
                transform={`rotate(${6 * i} 160 160)`}
                d={`M160 6v${i % 5 ? 3 : 7}`}
                className={i % 5 ? "" : "major"}
              />
            ))}
          </g>
          <line id="hand" ref={hand} x1={center} y1={center} />
          <circle className="hub" cx={center} cy={center} r="5" />
          <g id="numbers" ref={numbers}>
            {(hour ? hours : minutes).map((n) => {
              const target = handFor(unit, n);
              const covered = !hour && value % 5 !== 0 && Math.abs(turn(value, n)) < 3;
              return (
                <text
                  key={n}
                  {...point(target)}
                  visibility={covered ? "hidden" : undefined}
                  className={target.radius < 100 ? "inner" : ""}
                >
                  {hour && n ? n : pad(n)}
                </text>
              );
            })}
          </g>
          <circle className="hub" ref={echo} r="21" opacity="0" />
          <g ref={marker}>
            <circle className="hub" id="tip" r="21" />
            <text id="picked">{hour && value ? value : pad(value)}</text>
          </g>
        </svg>
      </div>
      <IconButton
        id="earlier"
        icon="minus"
        label={`Eine ${label} früher`}
        onClick={() => shift(-1)}
      />
      <IconButton id="later" icon="plus" label={`Eine ${label} später`} onClick={() => shift(1)} />
    </div>
  );
}
