import { expect, it } from "vitest";
import { center, handFor, point, readDial, turn } from "./geometry";

it("maps both hour rings and all sixty minute positions, including midnight", () => {
  for (const unit of ["hour", "minute"] as const) {
    for (let i = 0; i < (unit === "hour" ? 24 : 60); i++) {
      const { x, y } = point(handFor(unit, i));
      expect(readDial(unit, x - center, y - center, true)?.value).toBe(i);
      if (unit === "hour" || i % 5 === 0)
        expect(readDial(unit, x - center, y - center, false)?.value).toBe(i);
    }
  }
});

it("glides the short way around midnight and ignores the central hub", () => {
  expect(turn(59, 1)).toBe(2);
  expect(turn(0, 55)).toBe(-5);
  expect(readDial("hour", 2, 4, false)).toBeNull();
});
