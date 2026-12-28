import { makeContext, type ClientOptions } from "./context.ts";
import { HueriseClient } from "./huerise/client.ts";
import { SystemClient } from "./system/client.ts";

export interface Client extends AsyncDisposable {
  readonly huerise: HueriseClient;
  readonly system: SystemClient;
  close(): Promise<void>;
}

export function createClient(config: ClientOptions): Client {
  const ctx = makeContext(config, createClient);
  return {
    huerise: new HueriseClient(ctx),
    system: new SystemClient(ctx),
    close: ctx.close,
    [Symbol.asyncDispose]: ctx.close,
  };
}
