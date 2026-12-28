import type * as M from "./transport/contracts.ts";
import {
  ProblemError,
  problemFrom as carriedProblem,
  type Problem,
} from "./transport/problem.ts";

/** The declared problem types of each code. */
export interface ProblemByCode {
  alarm_changed: M.AlarmChangedProblem;
  alarm_not_found: M.AlarmNotFoundProblem;
  authentication_required: M.AuthenticationRequiredProblem;
  bridge_not_configured: M.BridgeNotConfiguredProblem;
  bridge_unavailable: M.BridgeUnavailableProblem;
  config_invalid: M.ConfigInvalidProblem;
  internal_error: M.InternalServerProblem;
  invalid_schedule: M.InvalidScheduleProblem;
  invalid_sunrise: M.InvalidSunriseProblem;
  no_next_occurrence: M.NoNextOccurrenceProblem;
  no_skipped_occurrence: M.NoSkippedOccurrenceProblem;
  profile_not_found: M.ProfileNotFoundProblem;
  run_changed: M.RunChangedProblem;
  run_inactive: M.RunInactiveProblem;
  run_not_found: M.RunNotFoundProblem;
  scene_ambiguous: M.SceneAmbiguousProblem;
  scene_not_found: M.SceneNotFoundProblem;
  stop_unconfirmed: M.StopUnconfirmedProblem;
  sunrise_interrupted: M.SunriseInterruptedProblem;
  validation_error: M.RequestValidationProblem;
}

/** Keeps undeclared codes distinct, so that comparing with a declared one narrows. */
declare enum UndeclaredCode {
  Code = "",
}

type Carried =
  | ProblemByCode[keyof ProblemByCode]
  | (Problem & { code: UndeclaredCode });

/** Return the Problem an error carries, or `null` for unrelated failures.
 * Pass a declared `code` to receive only that problem with its extensions.
 */
export function problemFrom(error: unknown): Carried | null;
export function problemFrom<Code extends keyof ProblemByCode>(
  error: unknown,
  code: Code,
): ProblemByCode[Code] | null;
export function problemFrom(error: unknown, code?: string): Problem | null {
  const problem = carriedProblem(error);
  if (!problem || (code !== undefined && problem.code !== code)) return null;
  switch (problem.code) {
    case "alarm_changed":
      return isAlarmChangedProblem(problem) ? problem : null;
    case "alarm_not_found":
      return isAlarmNotFoundProblem(problem) ? problem : null;
    case "authentication_required":
      return isAuthenticationRequiredProblem(problem) ? problem : null;
    case "bridge_not_configured":
      return isBridgeNotConfiguredProblem(problem) ? problem : null;
    case "bridge_unavailable":
      return isBridgeUnavailableProblem(problem) ? problem : null;
    case "config_invalid":
      return isConfigInvalidProblem(problem) ? problem : null;
    case "internal_error":
      return isInternalServerProblem(problem) ? problem : null;
    case "invalid_schedule":
      return isInvalidScheduleProblem(problem) ? problem : null;
    case "invalid_sunrise":
      return isInvalidSunriseProblem(problem) ? problem : null;
    case "no_next_occurrence":
      return isNoNextOccurrenceProblem(problem) ? problem : null;
    case "no_skipped_occurrence":
      return isNoSkippedOccurrenceProblem(problem) ? problem : null;
    case "profile_not_found":
      return isProfileNotFoundProblem(problem) ? problem : null;
    case "run_changed":
      return isRunChangedProblem(problem) ? problem : null;
    case "run_inactive":
      return isRunInactiveProblem(problem) ? problem : null;
    case "run_not_found":
      return isRunNotFoundProblem(problem) ? problem : null;
    case "scene_ambiguous":
      return isSceneAmbiguousProblem(problem) ? problem : null;
    case "scene_not_found":
      return isSceneNotFoundProblem(problem) ? problem : null;
    case "stop_unconfirmed":
      return isStopUnconfirmedProblem(problem) ? problem : null;
    case "sunrise_interrupted":
      return isSunriseInterruptedProblem(problem) ? problem : null;
    case "validation_error":
      return isRequestValidationProblem(problem) ? problem : null;
  }
  return problem;
}

export function isAlarmChangedProblem(p: Problem): p is M.AlarmChangedProblem {
  return p.code === "alarm_changed" &&
    p.type === "urn:fastapi-canon:problem/alarm_changed" &&
    p.status === 409;
}

export function isAlarmNotFoundProblem(p: Problem): p is M.AlarmNotFoundProblem {
  return p.code === "alarm_not_found" &&
    p.type === "urn:fastapi-canon:problem/alarm_not_found" &&
    p.status === 404;
}

export function isAuthenticationRequiredProblem(p: Problem): p is M.AuthenticationRequiredProblem {
  return p.code === "authentication_required" &&
    p.type === "urn:fastapi-canon:problem/authentication_required" &&
    p.status === 401;
}

export function isBridgeNotConfiguredProblem(p: Problem): p is M.BridgeNotConfiguredProblem {
  return p.code === "bridge_not_configured" &&
    p.type === "urn:fastapi-canon:problem/bridge_not_configured" &&
    p.status === 503;
}

export function isBridgeUnavailableProblem(p: Problem): p is M.BridgeUnavailableProblem {
  return p.code === "bridge_unavailable" &&
    p.type === "urn:fastapi-canon:problem/bridge_unavailable" &&
    p.status === 502;
}

export function isConfigInvalidProblem(p: Problem): p is M.ConfigInvalidProblem {
  return p.code === "config_invalid" &&
    p.type === "urn:fastapi-canon:problem/config_invalid" &&
    p.status === 503;
}

export function isInternalServerProblem(p: Problem): p is M.InternalServerProblem {
  return p.code === "internal_error" &&
    p.type === "urn:fastapi-canon:problem/internal_error" &&
    p.status === 500;
}

export function isInvalidScheduleProblem(p: Problem): p is M.InvalidScheduleProblem {
  return p.code === "invalid_schedule" &&
    p.type === "urn:fastapi-canon:problem/invalid_schedule" &&
    p.status === 422;
}

export function isInvalidSunriseProblem(p: Problem): p is M.InvalidSunriseProblem {
  return p.code === "invalid_sunrise" &&
    p.type === "urn:fastapi-canon:problem/invalid_sunrise" &&
    p.status === 422;
}

export function isNoNextOccurrenceProblem(p: Problem): p is M.NoNextOccurrenceProblem {
  return p.code === "no_next_occurrence" &&
    p.type === "urn:fastapi-canon:problem/no_next_occurrence" &&
    p.status === 409;
}

export function isNoSkippedOccurrenceProblem(p: Problem): p is M.NoSkippedOccurrenceProblem {
  return p.code === "no_skipped_occurrence" &&
    p.type === "urn:fastapi-canon:problem/no_skipped_occurrence" &&
    p.status === 409;
}

export function isProfileNotFoundProblem(p: Problem): p is M.ProfileNotFoundProblem {
  return p.code === "profile_not_found" &&
    p.type === "urn:fastapi-canon:problem/profile_not_found" &&
    p.status === 404;
}

export function isRequestValidationProblem(p: Problem): p is M.RequestValidationProblem {
  return p.code === "validation_error" &&
    p.type === "urn:fastapi-canon:problem/validation_error" &&
    Object.hasOwn(p, "issues") &&
    p.status === 422;
}

export function isRunChangedProblem(p: Problem): p is M.RunChangedProblem {
  return p.code === "run_changed" &&
    p.type === "urn:fastapi-canon:problem/run_changed" &&
    p.status === 409;
}

export function isRunInactiveProblem(p: Problem): p is M.RunInactiveProblem {
  return p.code === "run_inactive" &&
    p.type === "urn:fastapi-canon:problem/run_inactive" &&
    p.status === 409;
}

export function isRunNotFoundProblem(p: Problem): p is M.RunNotFoundProblem {
  return p.code === "run_not_found" &&
    p.type === "urn:fastapi-canon:problem/run_not_found" &&
    p.status === 404;
}

export function isSceneAmbiguousProblem(p: Problem): p is M.SceneAmbiguousProblem {
  return p.code === "scene_ambiguous" &&
    p.type === "urn:fastapi-canon:problem/scene_ambiguous" &&
    p.status === 409;
}

export function isSceneNotFoundProblem(p: Problem): p is M.SceneNotFoundProblem {
  return p.code === "scene_not_found" &&
    p.type === "urn:fastapi-canon:problem/scene_not_found" &&
    p.status === 404;
}

export function isStopUnconfirmedProblem(p: Problem): p is M.StopUnconfirmedProblem {
  return p.code === "stop_unconfirmed" &&
    p.type === "urn:fastapi-canon:problem/stop_unconfirmed" &&
    p.status === 502;
}

export function isSunriseInterruptedProblem(p: Problem): p is M.SunriseInterruptedProblem {
  return p.code === "sunrise_interrupted" &&
    p.type === "urn:fastapi-canon:problem/sunrise_interrupted" &&
    p.status === 409;
}

export function forOperation<P extends Problem>(
  ...matches: ((problem: Problem) => problem is P)[]
) {
  const problemFrom = (error: unknown): P | null => {
    if (!(error instanceof ProblemError)) return null;
    const problem = carriedProblem(error);
    if (!problem) return null;
    for (const match of matches) {
      if (match(problem)) return problem;
    }
    return null;
  };

  return <Call extends (...args: never[]) => unknown>(call: Call) =>
    Object.assign(call, { problemFrom });
}
