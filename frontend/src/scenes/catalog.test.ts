import type { SceneResponse } from "@huerise/api/huerise";
import { expect, it } from "vitest";
import { catalog, compactSceneLabel, describeScene } from "./catalog";

const scene: SceneResponse = {
  id: "id-1",
  name: "Dawn",
  group: "Bed",
  kind: "room",
  lights: [
    { brightness: 40, colorX: 0.21, colorY: 0.17, mirek: null },
    { brightness: 80, colorX: null, colorY: null, mirek: 240 },
  ],
};
const plan = { scene: "Dawn", profile: null, durationSeconds: 1800 };

it("resolves the group or a UUID without guessing between ambiguous scene names", () => {
  const scenes = [scene, { ...scene, id: "id-2", group: "Hall", lights: [] }];
  expect(describeScene(plan, scenes).brightness).toBeNull();
  expect(describeScene({ ...plan, scene: "bed/dawn" }, scenes)).toMatchObject({
    brightness: 60,
    art: "blue",
    title: "Dawn",
    subtitle: "Bed",
  });
  expect(describeScene({ ...plan, scene: "id-2" }, scenes).available).toBe(false);
  expect(catalog(scenes, []).preferred?.scene).toBe("id-1");
});
it("keeps a configured profile selectable if the bridge is offline", () => {
  const profiles = [{ name: "default", scene: "Bedroom/Sun", durationSeconds: 600, default: true }];
  expect(catalog([], profiles).preferred).toMatchObject({
    profile: "default",
    title: "Sun",
    brightness: null,
    available: true,
  });
});

it("requires a room choice when there is no default profile for a multi-room bridge", () => {
  const rooms = [scene, { ...scene, id: "id-2", group: "Hall" }];
  expect(catalog(rooms, []).preferred).toBeUndefined();
  const selected = describeScene({ ...plan, scene: "id-2" }, rooms);
  expect(compactSceneLabel(selected, catalog(rooms, []))).toBe("Dawn · Hall");
  expect(compactSceneLabel(selected, catalog(rooms.slice(1), []))).toBe("Dawn");
  const profiles = [{ name: "work", scene: "Bed/Dawn", default: true, durationSeconds: 900 }];
  expect(catalog(rooms, profiles).preferred?.profile).toBe("work");
});
