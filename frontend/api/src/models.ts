export type AlarmChangedProblem = {
  code: "alarm_changed";
  detail?: string;
  instance?: string;
  status: 409;
  title: string;
  type: "urn:fastapi-canon:problem/alarm_changed";
  [key: string]: unknown;
};
export type AlarmName = string;
export type AlarmNotFoundProblem = {
  code: "alarm_not_found";
  detail?: string;
  instance?: string;
  status: 404;
  title: string;
  type: "urn:fastapi-canon:problem/alarm_not_found";
  [key: string]: unknown;
};
export type AlarmResponse = {
  durationSeconds: number;
  enabled: boolean;
  id: AlarmId;
  lastResult: Outcome | null;
  lastWakeAt: string | null;
  name: string | null;
  nextStartAt: string | null;
  nextWakeAt: string | null;
  onDate: string | null;
  profile: string | null;
  revision: number;
  scene: string;
  skippedWakeAt: string | null;
  timezone: string;
  wakeTime: string;
  weekdays: Weekday[];
};
export type AuthenticationRequiredProblem = {
  code: "authentication_required";
  detail?: string;
  instance?: string;
  status: 401;
  title: string;
  type: "urn:fastapi-canon:problem/authentication_required";
  [key: string]: unknown;
};
export type BridgeNotConfiguredProblem = {
  code: "bridge_not_configured";
  detail?: string;
  instance?: string;
  status: 503;
  title: string;
  type: "urn:fastapi-canon:problem/bridge_not_configured";
  [key: string]: unknown;
};
export type BridgeUnavailableProblem = {
  code: "bridge_unavailable";
  detail?: string;
  instance?: string;
  status: 502;
  title: string;
  type: "urn:fastapi-canon:problem/bridge_unavailable";
  [key: string]: unknown;
};
export type CancelRun = {
  mode?: StopMode;
};
export type ConfigInvalidProblem = {
  code: "config_invalid";
  detail?: string;
  instance?: string;
  status: 503;
  title: string;
  type: "urn:fastapi-canon:problem/config_invalid";
  [key: string]: unknown;
};
export type CreateAlarm = {
  durationSeconds?: number | null;
  enabled?: boolean;
  name?: AlarmName | null;
  /** For a single alarm, the local wake date. */
  onDate?: string | null;
  profile?: string | null;
  /** Scene UUID, name or Room/Scene. Omit profile when setting scene. */
  scene?: string | null;
  /** IANA time zone, e.g. Europe/Berlin. */
  timezone: string;
  /** Local time when full brightness should be reached, e.g. 07:30. */
  wakeTime: string;
  /** For weekly repeats, one or more distinct weekdays. */
  weekdays?: Weekday[];
};
export type Failure = "bridge_unavailable" | "bridge_not_configured" | "scene_not_found" | "ambiguous_scene" | "light_unreachable" | "unconfirmed" | "light_changed" | "superseded" | "stop_unconfirmed";
export type Health = {
  status?: string;
};
export type InternalServerProblem = {
  code: "internal_error";
  detail?: string;
  instance?: string;
  status: 500;
  title: string;
  type: "urn:fastapi-canon:problem/internal_error";
  [key: string]: unknown;
};
export type InvalidScheduleProblem = {
  code: "invalid_schedule";
  detail?: string;
  instance?: string;
  status: 422;
  title: string;
  type: "urn:fastapi-canon:problem/invalid_schedule";
  [key: string]: unknown;
};
export type InvalidSunriseProblem = {
  code: "invalid_sunrise";
  detail?: string;
  instance?: string;
  status: 422;
  title: string;
  type: "urn:fastapi-canon:problem/invalid_sunrise";
  [key: string]: unknown;
};
export type NoNextOccurrenceProblem = {
  code: "no_next_occurrence";
  detail?: string;
  instance?: string;
  status: 409;
  title: string;
  type: "urn:fastapi-canon:problem/no_next_occurrence";
  [key: string]: unknown;
};
export type NoSkippedOccurrenceProblem = {
  code: "no_skipped_occurrence";
  detail?: string;
  instance?: string;
  status: 409;
  title: string;
  type: "urn:fastapi-canon:problem/no_skipped_occurrence";
  [key: string]: unknown;
};
export type Outcome = "claimed" | "started" | "failed" | "missed" | "skipped" | "restored" | "cancelled" | "interrupted" | "snoozed";
export type ProfileNotFoundProblem = {
  code: "profile_not_found";
  detail?: string;
  instance?: string;
  status: 404;
  title: string;
  type: "urn:fastapi-canon:problem/profile_not_found";
  [key: string]: unknown;
};
export type ProfileResponse = {
  default: boolean;
  durationSeconds: number;
  name: string;
  scene: string;
};
export type RequestValidationProblem = {
  code: "validation_error";
  detail?: string;
  instance?: string;
  issues: ({
    code: string;
    message: string;
    path: (string | number)[];
  })[];
  status: 422;
  title: string;
  type: "urn:fastapi-canon:problem/validation_error";
  [key: string]: unknown;
};
export type RunChangedProblem = {
  code: "run_changed";
  detail?: string;
  instance?: string;
  status: 409;
  title: string;
  type: "urn:fastapi-canon:problem/run_changed";
  [key: string]: unknown;
};
export type RunInactiveProblem = {
  code: "run_inactive";
  detail?: string;
  instance?: string;
  status: 409;
  title: string;
  type: "urn:fastapi-canon:problem/run_inactive";
  [key: string]: unknown;
};
export type RunNotFoundProblem = {
  code: "run_not_found";
  detail?: string;
  instance?: string;
  status: 404;
  title: string;
  type: "urn:fastapi-canon:problem/run_not_found";
  [key: string]: unknown;
};
export type RunResponse = {
  alarmId: AlarmId | null;
  alarmName: string | null;
  attempts: number;
  durationSeconds: number;
  finishedAt: string | null;
  id: RunId;
  lastError: Failure | null;
  nextCheckAt: string | null;
  parentId: RunId | null;
  profile: string | null;
  scene: string;
  scheduledAt: string;
  startedAt: string | null;
  status: RunStatus;
  updatedAt: string;
  wakeAt: string;
};
export type RunStatus = "pending" | "starting" | "dimmed" | "fading" | "running" | "completed" | "missed" | "failed" | "interrupted" | "cancelled" | "snoozed" | "skipped" | "restored";
export type SceneAmbiguousProblem = {
  code: "scene_ambiguous";
  detail?: string;
  instance?: string;
  status: 409;
  title: string;
  type: "urn:fastapi-canon:problem/scene_ambiguous";
  [key: string]: unknown;
};
export type SceneLightResponse = {
  /** Saved brightness in percent, if set. */
  brightness: number | null;
  colorX: number | null;
  colorY: number | null;
  /** Saved colour temperature in reciprocal megakelvin, if set. */
  mirek: number | null;
};
export type SceneNotFoundProblem = {
  code: "scene_not_found";
  detail?: string;
  instance?: string;
  status: 404;
  title: string;
  type: "urn:fastapi-canon:problem/scene_not_found";
  [key: string]: unknown;
};
export type SceneResponse = {
  group: string | null;
  id: string;
  kind: string;
  /** Only lights this scene explicitly turns on. */
  lights: SceneLightResponse[];
  name: string;
};
export type Snooze = {
  minutes: number;
};
export type StartedResponse = {
  durationSeconds: number;
  endsAt: string;
  profile: string | null;
  runId: RunId;
  scene: string;
};
export type StatusResponse = {
  bridge: boolean;
  database: boolean;
  lastBridgeCheckAt: string | null;
  lastFailureAt: string | null;
  lastPollAt: string | null;
  nextStartAt: string | null;
  ready: boolean;
  scheduler: boolean;
};
export type StopMode = "off" | "hold" | "finish";
export type StopUnconfirmedProblem = {
  code: "stop_unconfirmed";
  detail?: string;
  instance?: string;
  status: 502;
  title: string;
  type: "urn:fastapi-canon:problem/stop_unconfirmed";
  [key: string]: unknown;
};
export type SunriseInterruptedProblem = {
  code: "sunrise_interrupted";
  detail?: string;
  instance?: string;
  status: 409;
  title: string;
  type: "urn:fastapi-canon:problem/sunrise_interrupted";
  [key: string]: unknown;
};
export type SunriseRequest = {
  durationSeconds?: number | null;
  profile?: string | null;
  /** Scene UUID, name or Room/Scene. Omit profile when setting scene. */
  scene?: string | null;
};
export type UpdateAlarm = {
  durationSeconds?: number | null;
  enabled?: boolean | null;
  /** Send an empty string to remove the name. */
  name?: AlarmName | null;
  onDate?: string | null;
  profile?: string | null;
  /** Scene UUID, name or Room/Scene. Omit profile when setting scene. */
  scene?: string | null;
  timezone?: string | null;
  wakeTime?: string | null;
  weekdays?: Weekday[] | null;
};
export type Weekday = "mon" | "tue" | "wed" | "thu" | "fri" | "sat" | "sun";
function parseUuid(value: unknown, name: string): string {
  const pattern = /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i;
  if (typeof value !== "string" || !pattern.test(value)) {
    throw new globalThis.TypeError(`Invalid ${name}`);
  }
  return value;
}

declare const brand: unique symbol;

export type AlarmId = string & {
  readonly [brand]: "AlarmId";
};
export const AlarmId = {
  parse(value: unknown): AlarmId {
    return parseUuid(value, "AlarmId") as AlarmId;
  },
};

export type RunId = string & {
  readonly [brand]: "RunId";
};
export const RunId = {
  parse(value: unknown): RunId {
    return parseUuid(value, "RunId") as RunId;
  },
};
