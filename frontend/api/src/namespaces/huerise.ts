import { Resource } from "../context.js";
import { operations } from "../problems.js";
import type * as M from "../models.js";
import type { HttpOptions } from "../runtime/http.js";
import { path } from "../runtime/url.js";

export class HueriseApi extends Resource {
  /**
   * Cancel Run
   *
   * HTTP POST /api/v1/alarm-runs/{run_id}/cancel
   */
  readonly cancelRun = Object.assign((
    input: { runId: M.RunId; body?: M.CancelRun | null },
    options?: HttpOptions,
  ): Promise<M.RunResponse> => {
    return Resource.context(this).http.post(
      path`/api/v1/alarm-runs/${input.runId}/cancel`,
      {
        ...options,
        operation: "huerise.cancel_run",
        responses: { "200": ["application/json"] },
        body: input.body,
      },
    );
  }, { problemFrom: operations.HueriseCancelRunProblem });

  /**
   * Create Alarm
   *
   * HTTP POST /api/v1/alarms
   */
  readonly createAlarm = Object.assign((
    input: { body: M.CreateAlarm },
    options?: HttpOptions,
  ): Promise<M.AlarmResponse> => {
    return Resource.context(this).http.post("/api/v1/alarms", {
      ...options,
      operation: "huerise.create_alarm",
      responses: { "201": ["application/json"] },
      body: input.body,
    });
  }, { problemFrom: operations.HueriseCreateAlarmProblem });

  /**
   * Delete Alarm
   *
   * HTTP DELETE /api/v1/alarms/{alarm_id}
   */
  readonly deleteAlarm = Object.assign((
    input: { alarmId: M.AlarmId; expectedRevision?: number | null },
    options?: HttpOptions,
  ): Promise<void> => {
    return Resource.context(this).http.delete(
      path`/api/v1/alarms/${input.alarmId}`,
      {
        ...options,
        operation: "huerise.delete_alarm",
        responses: { "204": [] },
        query: { expectedRevision: input.expectedRevision },
      },
    );
  }, { problemFrom: operations.HueriseDeleteAlarmProblem });

  /**
   * Get Status
   *
   * HTTP GET /api/v1/status
   */
  readonly getStatus = Object.assign((
    options?: HttpOptions,
  ): Promise<M.StatusResponse> => {
    return Resource.context(this).http.get("/api/v1/status", {
      ...options,
      operation: "huerise.get_status",
      responses: { "200": ["application/json"] },
    });
  }, { problemFrom: operations.HueriseGetStatusProblem });

  /**
   * List Active Runs
   *
   * HTTP GET /api/v1/alarm-runs/active
   */
  readonly listActiveRuns = Object.assign((
    options?: HttpOptions,
  ): Promise<M.RunResponse[]> => {
    return Resource.context(this).http.get("/api/v1/alarm-runs/active", {
      ...options,
      operation: "huerise.list_active_runs",
      responses: { "200": ["application/json"] },
    });
  }, { problemFrom: operations.HueriseListActiveRunsProblem });

  /**
   * List Alarms
   *
   * HTTP GET /api/v1/alarms
   */
  readonly listAlarms = Object.assign((
    options?: HttpOptions,
  ): Promise<M.AlarmResponse[]> => {
    return Resource.context(this).http.get("/api/v1/alarms", {
      ...options,
      operation: "huerise.list_alarms",
      responses: { "200": ["application/json"] },
    });
  }, { problemFrom: operations.HueriseListAlarmsProblem });

  /**
   * List Profiles
   *
   * HTTP GET /api/v1/profiles
   */
  readonly listProfiles = Object.assign((
    options?: HttpOptions,
  ): Promise<M.ProfileResponse[]> => {
    return Resource.context(this).http.get("/api/v1/profiles", {
      ...options,
      operation: "huerise.list_profiles",
      responses: { "200": ["application/json"] },
    });
  }, { problemFrom: operations.HueriseListProfilesProblem });

  /**
   * List Runs
   *
   * HTTP GET /api/v1/alarm-runs
   */
  readonly listRuns = Object.assign((
    input: { alarmId?: M.AlarmId | null; limit?: number } = {},
    options?: HttpOptions,
  ): Promise<M.RunResponse[]> => {
    return Resource.context(this).http.get("/api/v1/alarm-runs", {
      ...options,
      operation: "huerise.list_runs",
      responses: { "200": ["application/json"] },
      query: { alarmId: input.alarmId, limit: input.limit },
    });
  }, { problemFrom: operations.HueriseListRunsProblem });

  /**
   * List Scenes
   *
   * HTTP GET /api/v1/scenes
   */
  readonly listScenes = Object.assign((
    options?: HttpOptions,
  ): Promise<M.SceneResponse[]> => {
    return Resource.context(this).http.get("/api/v1/scenes", {
      ...options,
      operation: "huerise.list_scenes",
      responses: { "200": ["application/json"] },
    });
  }, { problemFrom: operations.HueriseListScenesProblem });

  /**
   * Skip Next
   *
   * HTTP POST /api/v1/alarms/{alarm_id}/skip-next
   */
  readonly skipNext = Object.assign((
    input: { alarmId: M.AlarmId; expectedRevision?: number | null },
    options?: HttpOptions,
  ): Promise<M.AlarmResponse> => {
    return Resource.context(this).http.post(
      path`/api/v1/alarms/${input.alarmId}/skip-next`,
      {
        ...options,
        operation: "huerise.skip_next",
        responses: { "200": ["application/json"] },
        query: { expectedRevision: input.expectedRevision },
      },
    );
  }, { problemFrom: operations.HueriseSkipNextProblem });

  /**
   * Snooze
   *
   * HTTP POST /api/v1/alarm-runs/{run_id}/snooze
   */
  readonly snooze = Object.assign((
    input: { runId: M.RunId; body: M.Snooze },
    options?: HttpOptions,
  ): Promise<M.RunResponse> => {
    return Resource.context(this).http.post(
      path`/api/v1/alarm-runs/${input.runId}/snooze`,
      {
        ...options,
        operation: "huerise.snooze",
        responses: { "201": ["application/json"] },
        body: input.body,
      },
    );
  }, { problemFrom: operations.HueriseSnoozeProblem });

  /**
   * Start
   *
   * HTTP POST /api/v1/sunrises
   */
  readonly start = Object.assign((
    input: { body: M.SunriseRequest },
    options?: HttpOptions,
  ): Promise<M.StartedResponse> => {
    return Resource.context(this).http.post("/api/v1/sunrises", {
      ...options,
      operation: "huerise.start",
      responses: { "200": ["application/json"] },
      body: input.body,
    });
  }, { problemFrom: operations.HueriseStartProblem });

  /**
   * Undo Skip
   *
   * HTTP POST /api/v1/alarms/{alarm_id}/undo-skip
   */
  readonly undoSkip = Object.assign((
    input: { alarmId: M.AlarmId; expectedRevision?: number | null },
    options?: HttpOptions,
  ): Promise<M.AlarmResponse> => {
    return Resource.context(this).http.post(
      path`/api/v1/alarms/${input.alarmId}/undo-skip`,
      {
        ...options,
        operation: "huerise.undo_skip",
        responses: { "200": ["application/json"] },
        query: { expectedRevision: input.expectedRevision },
      },
    );
  }, { problemFrom: operations.HueriseUndoSkipProblem });

  /**
   * Update Alarm
   *
   * HTTP PATCH /api/v1/alarms/{alarm_id}
   */
  readonly updateAlarm = Object.assign((
    input: {
      alarmId: M.AlarmId;
      expectedRevision?: number | null;
      body: M.UpdateAlarm;
    },
    options?: HttpOptions,
  ): Promise<M.AlarmResponse> => {
    return Resource.context(this).http.patch(
      path`/api/v1/alarms/${input.alarmId}`,
      {
        ...options,
        operation: "huerise.update_alarm",
        responses: { "200": ["application/json"] },
        query: { expectedRevision: input.expectedRevision },
        body: input.body,
      },
    );
  }, { problemFrom: operations.HueriseUpdateAlarmProblem });
}
