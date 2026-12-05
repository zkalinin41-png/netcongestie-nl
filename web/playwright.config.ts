import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "tests",
  timeout: 30_000,
  use: { baseURL: "http://127.0.0.1:4173" },
  webServer: {
    command:
      "rm -rf /tmp/nc-ui && python3 -m netcongestie --demo --root /tmp/nc-ui && python3 -m http.server 4173 --bind 127.0.0.1 --directory /tmp/nc-ui",
    url: "http://127.0.0.1:4173",
    reuseExistingServer: false,
    timeout: 60_000,
  },
});
