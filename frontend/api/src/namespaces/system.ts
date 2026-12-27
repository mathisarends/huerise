import { Resource } from "../context.js";
import { operations } from "../problems.js";
import type * as M from "../models.js";
import type { HttpOptions } from "../runtime/http.js";

export class SystemApi extends Resource {
  /**
   * Health Check
   *
   * HTTP GET /health
   */
  readonly healthCheck = Object.assign((
    options?: HttpOptions,
  ): Promise<M.Health> => {
    return Resource.context(this).http.get("/health", {
      ...options,
      operation: "system.health_check",
      responses: { "200": ["application/json"] },
    });
  }, { problemFrom: operations.SystemHealthCheckProblem });

  /**
   * Ready
   *
   * HTTP GET /ready
   */
  readonly ready = Object.assign((options?: HttpOptions): Promise<M.Health> => {
    return Resource.context(this).http.get("/ready", {
      ...options,
      operation: "system.ready",
      responses: { "200": ["application/json"] },
    });
  }, { problemFrom: operations.SystemReadyProblem });
}
