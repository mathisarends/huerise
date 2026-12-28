import {
  forOperation,
  isAlarmChangedProblem,
  isAlarmNotFoundProblem,
  isAuthenticationRequiredProblem,
  isBridgeNotConfiguredProblem,
  isBridgeUnavailableProblem,
  isConfigInvalidProblem,
  isInvalidScheduleProblem,
  isInvalidSunriseProblem,
  isNoNextOccurrenceProblem,
  isNoSkippedOccurrenceProblem,
  isProfileNotFoundProblem,
  isRunChangedProblem,
  isRunInactiveProblem,
  isRunNotFoundProblem,
  isSceneAmbiguousProblem,
  isSceneNotFoundProblem,
  isStopUnconfirmedProblem,
  isSunriseInterruptedProblem,
} from "../problems.ts";
import type {
  AlarmChangedProblem,
  AlarmNotFoundProblem,
  AuthenticationRequiredProblem,
  BridgeNotConfiguredProblem,
  BridgeUnavailableProblem,
  ConfigInvalidProblem,
  InvalidScheduleProblem,
  InvalidSunriseProblem,
  NoNextOccurrenceProblem,
  NoSkippedOccurrenceProblem,
  ProfileNotFoundProblem,
  RunChangedProblem,
  RunInactiveProblem,
  RunNotFoundProblem,
  SceneAmbiguousProblem,
  SceneNotFoundProblem,
  StopUnconfirmedProblem,
  SunriseInterruptedProblem,
} from "./models.ts";

export type CancelRunProblem = AuthenticationRequiredProblem | RunChangedProblem | RunInactiveProblem | RunNotFoundProblem | StopUnconfirmedProblem;
export const withCancelRunErrors = forOperation<CancelRunProblem>(isAuthenticationRequiredProblem, isRunChangedProblem, isRunInactiveProblem, isRunNotFoundProblem, isStopUnconfirmedProblem);

export type CreateAlarmProblem = AuthenticationRequiredProblem | ConfigInvalidProblem | InvalidScheduleProblem | InvalidSunriseProblem | ProfileNotFoundProblem;
export const withCreateAlarmErrors = forOperation<CreateAlarmProblem>(isAuthenticationRequiredProblem, isConfigInvalidProblem, isInvalidScheduleProblem, isInvalidSunriseProblem, isProfileNotFoundProblem);

export type DeleteAlarmProblem = AlarmChangedProblem | AlarmNotFoundProblem | AuthenticationRequiredProblem;
export const withDeleteAlarmErrors = forOperation<DeleteAlarmProblem>(isAlarmChangedProblem, isAlarmNotFoundProblem, isAuthenticationRequiredProblem);

export type GetStatusProblem = AuthenticationRequiredProblem;
export const withGetStatusErrors = forOperation<GetStatusProblem>(isAuthenticationRequiredProblem);

export type ListActiveRunsProblem = AuthenticationRequiredProblem;
export const withListActiveRunsErrors = forOperation<ListActiveRunsProblem>(isAuthenticationRequiredProblem);

export type ListAlarmsProblem = AuthenticationRequiredProblem;
export const withListAlarmsErrors = forOperation<ListAlarmsProblem>(isAuthenticationRequiredProblem);

export type ListProfilesProblem = AuthenticationRequiredProblem | ConfigInvalidProblem;
export const withListProfilesErrors = forOperation<ListProfilesProblem>(isAuthenticationRequiredProblem, isConfigInvalidProblem);

export type ListRunsProblem = AuthenticationRequiredProblem;
export const withListRunsErrors = forOperation<ListRunsProblem>(isAuthenticationRequiredProblem);

export type ListScenesProblem = AuthenticationRequiredProblem | BridgeNotConfiguredProblem | BridgeUnavailableProblem;
export const withListScenesErrors = forOperation<ListScenesProblem>(isAuthenticationRequiredProblem, isBridgeNotConfiguredProblem, isBridgeUnavailableProblem);

export type SkipNextProblem = AlarmChangedProblem | AlarmNotFoundProblem | AuthenticationRequiredProblem | NoNextOccurrenceProblem;
export const withSkipNextErrors = forOperation<SkipNextProblem>(isAlarmChangedProblem, isAlarmNotFoundProblem, isAuthenticationRequiredProblem, isNoNextOccurrenceProblem);

export type SnoozeProblem = AuthenticationRequiredProblem | RunChangedProblem | RunInactiveProblem | RunNotFoundProblem | StopUnconfirmedProblem;
export const withSnoozeErrors = forOperation<SnoozeProblem>(isAuthenticationRequiredProblem, isRunChangedProblem, isRunInactiveProblem, isRunNotFoundProblem, isStopUnconfirmedProblem);

export type StartProblem = AuthenticationRequiredProblem | BridgeNotConfiguredProblem | BridgeUnavailableProblem | ConfigInvalidProblem | InvalidSunriseProblem | ProfileNotFoundProblem | RunChangedProblem | SceneAmbiguousProblem | SceneNotFoundProblem | SunriseInterruptedProblem;
export const withStartErrors = forOperation<StartProblem>(isAuthenticationRequiredProblem, isBridgeNotConfiguredProblem, isBridgeUnavailableProblem, isConfigInvalidProblem, isInvalidSunriseProblem, isProfileNotFoundProblem, isRunChangedProblem, isSceneAmbiguousProblem, isSceneNotFoundProblem, isSunriseInterruptedProblem);

export type UndoSkipProblem = AlarmChangedProblem | AlarmNotFoundProblem | AuthenticationRequiredProblem | NoSkippedOccurrenceProblem;
export const withUndoSkipErrors = forOperation<UndoSkipProblem>(isAlarmChangedProblem, isAlarmNotFoundProblem, isAuthenticationRequiredProblem, isNoSkippedOccurrenceProblem);

export type UpdateAlarmProblem = AlarmChangedProblem | AlarmNotFoundProblem | AuthenticationRequiredProblem | ConfigInvalidProblem | InvalidScheduleProblem | InvalidSunriseProblem | ProfileNotFoundProblem;
export const withUpdateAlarmErrors = forOperation<UpdateAlarmProblem>(isAlarmChangedProblem, isAlarmNotFoundProblem, isAuthenticationRequiredProblem, isConfigInvalidProblem, isInvalidScheduleProblem, isInvalidSunriseProblem, isProfileNotFoundProblem);
