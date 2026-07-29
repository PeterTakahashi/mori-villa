/**
 * Renders the villa headlessly and writes stills to shots/.
 *   node scripts/shot.mjs [url] [outDir]
 * Each shot is (viewIndex, presetId); see VIEWS / PRESETS in src.
 */
import puppeteer from "puppeteer";
import { mkdir } from "node:fs/promises";

const URL = process.argv[2] ?? "http://127.0.0.1:5175/?post=off";
const OUT = process.argv[3] ?? "shots";

const SHOTS = [
  ["arrival-golden", 0, "golden"],
  ["float-day", 1, "day"],
  ["pool-golden", 2, "golden"],
  ["living-dawn", 3, "dawn"],
  ["bedroom-day", 4, "day"],
  ["site-day", 5, "day"],
  ["pool-night", 2, "night"],
  ["arrival-night", 0, "night"],
];

await mkdir(OUT, { recursive: true });

const browser = await puppeteer.launch({
  headless: true,
  args: [
    "--enable-unsafe-swiftshader",
    "--use-gl=angle",
    "--use-angle=swiftshader",
    "--enable-webgl",
    "--ignore-gpu-blocklist",
    "--no-sandbox",
  ],
});

const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });

const errors = [];
page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
page.on("console", (m) => {
  if (m.type() === "error" || m.type() === "warning") errors.push(`${m.type()}: ${m.text()}`);
});

await page.goto(URL, { waitUntil: "networkidle0", timeout: 120000 });

// Wait for the world to finish building.
await page.waitForFunction(() => window.scene && window.scene.children.length > 8, {
  timeout: 180000,
});
await new Promise((r) => setTimeout(r, 4000));

for (const [name, view, preset] of SHOTS) {
  await page.evaluate(
    (v, p) => {
      window.director.goTo(v, true);
      window.env.setPreset(p);
    },
    view,
    preset,
  );
  // let the time-of-day interpolation and the reflection settle
  await new Promise((r) => setTimeout(r, 4500));
  await page.screenshot({ path: `${OUT}/${name}.png` });
  console.log("wrote", `${OUT}/${name}.png`);
}

if (errors.length) {
  console.log("\n--- console ---");
  console.log([...new Set(errors)].slice(0, 30).join("\n"));
}

await browser.close();
