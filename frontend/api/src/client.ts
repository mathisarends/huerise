import { makeContext, type ClientOptions } from "./context.js";
import { HueriseApi } from "./namespaces/huerise.js";
import { SystemApi } from "./namespaces/system.js";

export interface Client extends AsyncDisposable {
  readonly huerise: HueriseApi;
  readonly system: SystemApi;
  close(): Promise<void>;
}

export function createClient(config: ClientOptions): Client {
  const ctx = makeContext(config, createClient);
  return {
    huerise: new HueriseApi(ctx),
    system: new SystemApi(ctx),
    close: ctx.close,
    [Symbol.asyncDispose]: ctx.close,
  };
}
