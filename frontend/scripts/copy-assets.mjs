import { cp, mkdir } from "node:fs/promises";

await mkdir("dist", { recursive: true });
await cp("index.html", "dist/index.html");
await cp("public/styles.css", "dist/styles.css");
await cp("fixtures", "dist/fixtures", { recursive: true });
console.log("Static assets copied to dist/.");
