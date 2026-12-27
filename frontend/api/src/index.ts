export { createClient, type Client } from "./client.js";
export type { ClientOptions } from "./context.js";
export type {
  ClientAuth,
  AuthContext,
  AuthCredentials,
} from "./runtime/auth.js";
export type * from "./models.js";
export { problemFrom } from "./problems.js";
export type {
  ProblemByCode,
  HueriseCancelRunProblem,
  HueriseCreateAlarmProblem,
  HueriseDeleteAlarmProblem,
  HueriseGetStatusProblem,
  HueriseListActiveRunsProblem,
  HueriseListAlarmsProblem,
  HueriseListProfilesProblem,
  HueriseListRunsProblem,
  HueriseListScenesProblem,
  HueriseSkipNextProblem,
  HueriseSnoozeProblem,
  HueriseStartProblem,
  HueriseUndoSkipProblem,
  HueriseUpdateAlarmProblem,
  SystemHealthCheckProblem,
  SystemReadyProblem,
} from "./problems.js";
export {
  ApiError,
  ProblemError,
  ProtocolError,
  TransportError,
  type Problem,
  type ValidationIssue,
} from "./runtime/problem.js";
export type { HttpOptions } from "./runtime/http.js";
export {
  HttpError,
  HttpTimeoutError,
  isHttpError,
} from "./runtime/http-errors.js";
export const problemCodes = {
  alarmChanged: "alarm_changed",
  alarmNotFound: "alarm_not_found",
  authenticationRequired: "authentication_required",
  bridgeNotConfigured: "bridge_not_configured",
  bridgeUnavailable: "bridge_unavailable",
  configInvalid: "config_invalid",
  internalError: "internal_error",
  invalidSchedule: "invalid_schedule",
  invalidSunrise: "invalid_sunrise",
  noNextOccurrence: "no_next_occurrence",
  noSkippedOccurrence: "no_skipped_occurrence",
  profileNotFound: "profile_not_found",
  runChanged: "run_changed",
  runInactive: "run_inactive",
  runNotFound: "run_not_found",
  sceneAmbiguous: "scene_ambiguous",
  sceneNotFound: "scene_not_found",
  stopUnconfirmed: "stop_unconfirmed",
  sunriseInterrupted: "sunrise_interrupted",
  validationError: "validation_error",
} as const;
