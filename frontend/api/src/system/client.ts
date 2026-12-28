import { Resource } from "../context.ts";
import type { HttpOptions } from "../transport/http.ts";
import type { Health } from "./models.ts";

export class SystemClient extends Resource {
  /**
   * Health Check
   *
   * HTTP GET /health
   */
  readonly healthCheck = (options?: HttpOptions): Promise<Health> => {
    return Resource.context(this).http.get("/health", {
      ...options,
      operation: "system.health_check",
      responses: { "200": ["application/json"] },
    });
  };

  /**
   * Ready
   *
   * HTTP GET /ready
   */
  readonly ready = (options?: HttpOptions): Promise<Health> => {
    return Resource.context(this).http.get("/ready", {
      ...options,
      operation: "system.ready",
      responses: { "200": ["application/json"] },
    });
  };
}
