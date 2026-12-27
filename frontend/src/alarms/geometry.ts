export type Unit = "hour" | "minute";
export type Hand = { step: number; radius: number };

const inner = 78;
const outer = 125;
export const center = 160;

export function point({ step, radius }: Hand) {
  const angle = (step * Math.PI) / 30;
  return { x: center + Math.sin(angle) * radius, y: center - Math.cos(angle) * radius };
}

export function handFor(unit: Unit, value: number): Hand {
  if (unit === "minute") return { step: value, radius: outer };
  return { step: (value % 12) * 5, radius: value === 0 || value > 12 ? inner : outer };
}

export function turn(from: number, to: number) {
  return ((((to - from) % 60) + 90) % 60) - 30;
}

export function readDial(unit: Unit, x: number, y: number, dragging: boolean) {
  const radius = Math.hypot(x, y);
  if (radius < 36) return null;
  const step = (Math.atan2(x, -y) * 30) / Math.PI;
  const nearest = Math.round(step / 5) * 5;
  const hour = (nearest / 5 + 12) % 12;
  const small = radius < (inner + outer) / 2;
  const label = point({ step: nearest, radius: outer });
  const snap = !dragging && Math.hypot(x + center - label.x, y + center - label.y) < 22;
  const value =
    unit === "hour"
      ? small
        ? hour
          ? hour + 12
          : 0
        : hour || 12
      : ((snap ? nearest : Math.round(step)) + 60) % 60;
  const hand = {
    step: (step + 60) % 60,
    radius: unit === "hour" ? Math.max(inner, Math.min(outer, radius)) : outer,
  };
  return { value, hand };
}
