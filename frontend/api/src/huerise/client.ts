import { Resource } from "../context.ts";
import type { HttpOptions } from "../transport/http.ts";
import { path } from "../transport/url.ts";
import type {
  AlarmId,
  AlarmResponse,
  CancelRun,
  CreateAlarm,
  ProfileResponse,
  RunId,
  RunResponse,
  SceneResponse,
  Snooze,
  StartedResponse,
  StatusResponse,
  SunriseRequest,
  UpdateAlarm,
} from "./models.ts";
import {
  withCancelRunErrors,
  withCreateAlarmErrors,
  withDeleteAlarmErrors,
  withGetStatusErrors,
  withListActiveRunsErrors,
  withListAlarmsErrors,
  withListProfilesErrors,
  withListRunsErrors,
  withListScenesErrors,
  withSkipNextErrors,
  withSnoozeErrors,
  withStartErrors,
  withUndoSkipErrors,
  withUpdateAlarmErrors,
} from "./errors.ts";

export class HueriseClient extends Resource {
  /**
   * Cancel Run
   *
   * HTTP POST /api/v1/alarm-runs/{run_id}/cancel
   */
  readonly cancelRun = withCancelRunErrors((
    input: { runId: RunId; body?: CancelRun | null },
    options?: HttpOptions,
  ): Promise<RunResponse> => {
    return Resource.context(this).http.post(
      path`/api/v1/alarm-runs/${input.runId}/cancel`,
      {
        ...options,
        operation: "huerise.cancel_run",
        responses: { "200": ["application/json"] },
        body: input.body,
      },
    );
  });

  /**
   * Create Alarm
   *
   * HTTP POST /api/v1/alarms
   */
  readonly createAlarm = withCreateAlarmErrors((
    input: { body: CreateAlarm },
    options?: HttpOptions,
  ): Promise<AlarmResponse> => {
    return Resource.context(this).http.post("/api/v1/alarms", {
      ...options,
      operation: "huerise.create_alarm",
      responses: { "201": ["application/json"] },
      body: input.body,
    });
  });

  /**
   * Delete Alarm
   *
   * HTTP DELETE /api/v1/alarms/{alarm_id}
   */
  readonly deleteAlarm = withDeleteAlarmErrors((
    input: { alarmId: AlarmId; expectedRevision?: number | null },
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
  });

  /**
   * Get Status
   *
   * HTTP GET /api/v1/status
   */
  readonly getStatus = withGetStatusErrors((
    options?: HttpOptions,
  ): Promise<StatusResponse> => {
    return Resource.context(this).http.get("/api/v1/status", {
      ...options,
      operation: "huerise.get_status",
      responses: { "200": ["application/json"] },
    });
  });

  /**
   * List Active Runs
   *
   * HTTP GET /api/v1/alarm-runs/active
   */
  readonly listActiveRuns = withListActiveRunsErrors((
    options?: HttpOptions,
  ): Promise<RunResponse[]> => {
    return Resource.context(this).http.get("/api/v1/alarm-runs/active", {
      ...options,
      operation: "huerise.list_active_runs",
      responses: { "200": ["application/json"] },
    });
  });

  /**
   * List Alarms
   *
   * HTTP GET /api/v1/alarms
   */
  readonly listAlarms = withListAlarmsErrors((
    options?: HttpOptions,
  ): Promise<AlarmResponse[]> => {
    return Resource.context(this).http.get("/api/v1/alarms", {
      ...options,
      operation: "huerise.list_alarms",
      responses: { "200": ["application/json"] },
    });
  });

  /**
   * List Profiles
   *
   * HTTP GET /api/v1/profiles
   */
  readonly listProfiles = withListProfilesErrors((
    options?: HttpOptions,
  ): Promise<ProfileResponse[]> => {
    return Resource.context(this).http.get("/api/v1/profiles", {
      ...options,
      operation: "huerise.list_profiles",
      responses: { "200": ["application/json"] },
    });
  });

  /**
   * List Runs
   *
   * HTTP GET /api/v1/alarm-runs
   */
  readonly listRuns = withListRunsErrors((
    input: { alarmId?: AlarmId | null; limit?: number } = {},
    options?: HttpOptions,
  ): Promise<RunResponse[]> => {
    return Resource.context(this).http.get("/api/v1/alarm-runs", {
      ...options,
      operation: "huerise.list_runs",
      responses: { "200": ["application/json"] },
      query: { alarmId: input.alarmId, limit: input.limit },
    });
  });

  /**
   * List Scenes
   *
   * HTTP GET /api/v1/scenes
   */
  readonly listScenes = withListScenesErrors((
    options?: HttpOptions,
  ): Promise<SceneResponse[]> => {
    return Resource.context(this).http.get("/api/v1/scenes", {
      ...options,
      operation: "huerise.list_scenes",
      responses: { "200": ["application/json"] },
    });
  });

  /**
   * Skip Next
   *
   * HTTP POST /api/v1/alarms/{alarm_id}/skip-next
   */
  readonly skipNext = withSkipNextErrors((
    input: { alarmId: AlarmId; expectedRevision?: number | null },
    options?: HttpOptions,
  ): Promise<AlarmResponse> => {
    return Resource.context(this).http.post(
      path`/api/v1/alarms/${input.alarmId}/skip-next`,
      {
        ...options,
        operation: "huerise.skip_next",
        responses: { "200": ["application/json"] },
        query: { expectedRevision: input.expectedRevision },
      },
    );
  });

  /**
   * Snooze
   *
   * HTTP POST /api/v1/alarm-runs/{run_id}/snooze
   */
  readonly snooze = withSnoozeErrors((
    input: { runId: RunId; body: Snooze },
    options?: HttpOptions,
  ): Promise<RunResponse> => {
    return Resource.context(this).http.post(
      path`/api/v1/alarm-runs/${input.runId}/snooze`,
      {
        ...options,
        operation: "huerise.snooze",
        responses: { "201": ["application/json"] },
        body: input.body,
      },
    );
  });

  /**
   * Start
   *
   * HTTP POST /api/v1/sunrises
   */
  readonly start = withStartErrors((
    input: { body: SunriseRequest },
    options?: HttpOptions,
  ): Promise<StartedResponse> => {
    return Resource.context(this).http.post("/api/v1/sunrises", {
      ...options,
      operation: "huerise.start",
      responses: { "200": ["application/json"] },
      body: input.body,
    });
  });

  /**
   * Undo Skip
   *
   * HTTP POST /api/v1/alarms/{alarm_id}/undo-skip
   */
  readonly undoSkip = withUndoSkipErrors((
    input: { alarmId: AlarmId; expectedRevision?: number | null },
    options?: HttpOptions,
  ): Promise<AlarmResponse> => {
    return Resource.context(this).http.post(
      path`/api/v1/alarms/${input.alarmId}/undo-skip`,
      {
        ...options,
        operation: "huerise.undo_skip",
        responses: { "200": ["application/json"] },
        query: { expectedRevision: input.expectedRevision },
      },
    );
  });

  /**
   * Update Alarm
   *
   * HTTP PATCH /api/v1/alarms/{alarm_id}
   */
  readonly updateAlarm = withUpdateAlarmErrors((
    input: {
      alarmId: AlarmId;
      expectedRevision?: number | null;
      body: UpdateAlarm;
    },
    options?: HttpOptions,
  ): Promise<AlarmResponse> => {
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
  });
}
