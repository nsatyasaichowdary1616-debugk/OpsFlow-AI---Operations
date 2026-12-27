// Emit a separate frontend without changing the checked-in demo or showcase.
import { build } from "vite";
import { readFile, writeFile } from "node:fs/promises";
const base = process.env.VITE_API_BASE || "";
if (
  !/^https:\/\/[a-zA-Z0-9.-]+(:\d+)?\/api\/v1$/.test(base) ||
  new URL(base).origin + "/api/v1" !== base
) {
  throw new Error("Set VITE_API_BASE=https://your-api-host/api/v1");
}
await build({ build: { outDir: "live/site/public" } });
const config = await readFile("live/vercel.json", "utf8");
await writeFile(
  "live/site/vercel.json",
  config.replace("https://api.example.invalid", new URL(base).origin),
);
