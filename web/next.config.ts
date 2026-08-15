import type { NextConfig } from "next";
import { fileURLToPath } from "node:url";
import { dirname } from "node:path";
import { initOpenNextCloudflareForDev } from "@opennextjs/cloudflare";

const nextConfig: NextConfig = {
  // Pin the workspace root so a stray lockfile in a parent dir isn't picked up.
  turbopack: { root: dirname(fileURLToPath(import.meta.url)) },
};

export default nextConfig;

// Lets `next dev` read Cloudflare vars/bindings from wrangler.jsonc / .dev.vars.
initOpenNextCloudflareForDev();
