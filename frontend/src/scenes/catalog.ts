import type {
  AlarmResponse,
  ProfileResponse,
  SceneLightResponse,
  SceneResponse,
} from "@huerise/api/huerise";

export const artwork = {
  dawn: { glow: "#ffe799", filter: "none" },
  honey: { glow: "#ffd572", filter: "sepia(.32) saturate(1.45)" },
  mist: { glow: "#e5b3ff", filter: "hue-rotate(-82deg) saturate(.85)" },
  blue: { glow: "#ace0ff", filter: "hue-rotate(186deg) saturate(.7)" },
};

export type Art = keyof typeof artwork;
export type LightPlan = Pick<AlarmResponse, "profile" | "scene" | "durationSeconds">;
export type Choice = LightPlan & {
  key: string;
  title: string;
  subtitle: string;
  art: Art;
  brightness: number | null;
  available: boolean;
};

function palette(title: string, light?: SceneLightResponse): Art {
  if (light?.colorX != null && light.colorY != null) {
    if (light.colorY < 0.26) return light.colorX < 0.26 ? "blue" : "mist";
    return light.colorX < 0.31 ? "blue" : light.colorY >= 0.38 ? "honey" : "dawn";
  }
  if (light?.mirek) return light.mirek < 220 ? "blue" : light.mirek > 330 ? "honey" : "dawn";
  if (/blau|blue|kühl|cool|ocean|meer|focus|energie|energize/i.test(title)) return "blue";
  if (/violett|lila|lavend|mist|purple|twilight|dämmer/i.test(title)) return "mist";
  if (/gold|honey|warm|relax|kerze|candle|abend/i.test(title)) return "honey";
  return "dawn";
}

function resolve(ref: string, scenes: SceneResponse[]) {
  const value = ref.trim().toLowerCase();
  const exact = scenes.find((s) => s.id.toLowerCase() === value);
  if (exact) return exact;
  const matches = scenes.filter(
    (s) => (value.includes("/") ? `${s.group}/${s.name}` : s.name).toLowerCase() === value,
  );
  return matches.length === 1 ? matches[0] : undefined;
}

export function describeScene(plan: LightPlan, scenes: SceneResponse[]): Choice {
  const scene = resolve(plan.scene, scenes);
  const id = /^[\da-f]{8}(?:-[\da-f]{4}){3}-[\da-f]{12}$/i.test(plan.scene);
  const title =
    scene?.name || (id ? "Gespeicherte Szene" : plan.scene.split("/").at(-1)) || "Szene wählen";
  const group = scene?.group || (plan.scene.includes("/") ? plan.scene.split("/")[0] : null);
  const lights = scene?.lights ?? [];
  const levels = lights.flatMap((l) => (l.brightness === null ? [] : [l.brightness]));
  const brightness = levels.length
    ? Math.round(levels.reduce((sum, level) => sum + level, 0) / levels.length)
    : null;
  const subtitle = [group, plan.profile && `Profil ${plan.profile}`].filter(Boolean).join(" · ");
  return {
    ...plan,
    key: plan.profile ? `profile:${plan.profile}` : `scene:${scene?.id ?? plan.scene}`,
    title,
    subtitle,
    art: palette(
      title,
      lights.find((l) => l.colorX !== null || l.mirek !== null),
    ),
    brightness,
    available: scene ? lights.length > 0 : Boolean(plan.scene.trim()),
  };
}

export function catalog(scenes: SceneResponse[], profiles: ProfileResponse[]) {
  const options = profiles.map((p) =>
    describeScene({ scene: p.scene, profile: p.name, durationSeconds: p.durationSeconds }, scenes),
  );
  const direct = scenes.map((s) =>
    describeScene({ scene: s.id, profile: null, durationSeconds: 1800 }, [s]),
  );
  const choices = [...options, ...direct];
  const defaultName = profiles.find((p) => p.default)?.name;
  const available = choices.filter((o) => o.available);
  const singleRoom = new Set(available.map((o) => o.subtitle)).size === 1;
  const preferred =
    options.find((o) => o.profile === defaultName && o.available) ??
    (singleRoom ? available[0] : undefined);
  return { scenes, choices, preferred };
}

export type Catalog = ReturnType<typeof catalog>;

export function sceneLabel(choice: Choice) {
  return [choice.title, choice.subtitle].filter(Boolean).join(" · ");
}

export function compactSceneLabel(choice: Choice, library: Catalog) {
  const ambiguous = library.choices.some(
    (c) => c.title === choice.title && c.subtitle !== choice.subtitle,
  );
  return ambiguous ? sceneLabel(choice) : choice.title;
}
