export { createClient, type Client } from "./client.ts";
export type { ClientOptions } from "./context.ts";
export type {
  ClientAuth,
  AuthContext,
  AuthCredentials,
} from "./transport/auth.ts";
export { problemFrom } from "./problems.ts";
export type { ProblemByCode } from "./problems.ts";
export {
  ApiError,
  ProblemError,
  ProtocolError,
  TransportError,
  type Problem,
  type ValidationIssue,
} from "./transport/problem.ts";
export type { HttpOptions } from "./transport/http.ts";
export {
  HttpError,
  HttpTimeoutError,
  isHttpError,
} from "./transport/http-errors.ts";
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
export type { InternalServerProblem } from "./models.ts";
export * as huerise from "./huerise/index.ts";
export * as system from "./system/index.ts";
