import { defineConfig } from "@playwright/test";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
export default defineConfig({
  workers: 1,
  testDir: "tests",
  use: {
    baseURL: "http://127.0.0.1:18765",
    channel: "chrome",
    viewport: { width: 1440, height: 960 },
  },
  webServer: {
    command:
      "rtk proxy .venv\\Scripts\\python.exe -m backend.init && rtk proxy .venv\\Scripts\\python.exe -m uvicorn backend.main:app --port 18765",
    env: { MM_HOME: mkdtempSync(join(tmpdir(), "mm-tests-")) },
    url: "http://127.0.0.1:18765/api/health",
  },
});
