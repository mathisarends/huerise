import { spawnSync } from "node:child_process";

const result = spawnSync("uv", ["run", "--locked", "fastapi-canon", "generate"], {
  cwd: new URL("../../", import.meta.url),
  env: { ...process.env, HUERISE_API_KEY: "schema-generation-only" },
  stdio: "inherit",
});

if (result.error) throw result.error;
process.exitCode = result.status ?? 1;
