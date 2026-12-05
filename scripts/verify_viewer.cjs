/* Local production-viewer smoke test with the bundled Playwright runtime. */

const fs = require("node:fs");
const path = require("node:path");
const { parseArgs } = require("node:util");

const {
  "module-root": moduleRoot = "",
  url: targetUrl = "http://127.0.0.1:4173/",
  browser: browserExecutable = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
} = parseArgs({
  options: { "module-root": { type: "string" }, url: { type: "string" }, browser: { type: "string" } },
}).values;
if (!moduleRoot) throw new Error("Pass --module-root with a directory containing playwright and pngjs");

const { chromium } = require(path.join(moduleRoot, "playwright"));
const { PNG } = require(path.join(moduleRoot, "pngjs"));

function nonBackgroundFraction(buffer) {
  const image = PNG.sync.read(buffer);
  let changed = 0;
  const total = image.width * image.height;
  for (let offset = 0; offset < image.data.length; offset += 4) {
    const red = image.data[offset];
    const green = image.data[offset + 1];
    const blue = image.data[offset + 2];
    if (Math.abs(red - 245) + Math.abs(green - 246) + Math.abs(blue - 247) > 24) changed += 1;
  }
  return changed / total;
}

async function assertLayout(page, label) {
  await page.waitForSelector("#loading", { state: "hidden" });
  await page.waitForTimeout(500);
  const layout = await page.evaluate(() => ({
    viewport: document.documentElement.clientWidth,
    content: document.documentElement.scrollWidth,
    canvasWidth: document.querySelector("#viewer canvas")?.clientWidth ?? 0,
    canvasHeight: document.querySelector("#viewer canvas")?.clientHeight ?? 0,
    title: document.querySelector("#case-title")?.textContent ?? "",
    metrics: document.querySelectorAll("#metrics-list dd").length,
    sensorMarkerCount: document.querySelectorAll(".sensor-marker").length,
    viewerCornerElement: (() => {
      const bounds = document.querySelector(".viewer-panel").getBoundingClientRect();
      const element = document.elementFromPoint(bounds.left + 5, bounds.top + 5);
      return `${element?.tagName ?? ""}#${element?.id ?? ""}.${element?.className ?? ""}`;
    })(),
  }));
  if (layout.content > layout.viewport + 1) throw new Error(`${label}: horizontal overflow ${layout.content} > ${layout.viewport}`);
  if (layout.canvasWidth < 300 || layout.canvasHeight < 300) throw new Error(`${label}: canvas too small ${layout.canvasWidth}x${layout.canvasHeight}`);
  if (!layout.title.includes("C4") || !layout.title.includes("7-EM")) throw new Error(`${label}: unexpected default case ${layout.title}`);
  if (label === "desktop" && layout.metrics !== 5) throw new Error(`${label}: expected five metrics`);
  if (layout.sensorMarkerCount !== 7) throw new Error(`${label}: expected seven default 7-EM markers`);

  const canvas = page.locator("#viewer canvas");
  const pixels = await canvas.screenshot();
  const fraction = nonBackgroundFraction(pixels);
  if (fraction < 0.002) throw new Error(`${label}: canvas appears blank (${fraction})`);
  return { ...layout, nonBackgroundFraction: fraction };
}

async function run() {
  const output = path.resolve("test-artifacts");
  fs.mkdirSync(output, { recursive: true });
  const browser = await chromium.launch({ headless: true, executablePath: browserExecutable });
  const results = [];
  try {
    for (const test of [
      { label: "desktop", viewport: { width: 1440, height: 900 } },
      { label: "mobile", viewport: { width: 390, height: 844 } },
    ]) {
      const page = await browser.newPage({ viewport: test.viewport, deviceScaleFactor: 1 });
      const errors = [];
      page.on("console", (message) => {
        if (message.type() === "error") errors.push(message.text());
      });
      page.on("pageerror", (error) => errors.push(error.message));
      await page.goto(targetUrl, { waitUntil: "networkidle" });
      results.push({ label: test.label, ...(await assertLayout(page, test.label)) });
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.waitForTimeout(100);
      await page.screenshot({ path: path.join(output, `${test.label}.png`), fullPage: true });
      await page.locator("#viewer canvas").screenshot({ path: path.join(output, `${test.label}-canvas.png`) });

      for (const [system, expectedMarkers] of [["4-EM", 4], ["7-EM", 7], ["FBG", 0]]) {
        await page.selectOption("#system-select", system);
        await page.waitForFunction(
          (expected) => document.querySelector("#case-title")?.textContent?.includes(expected),
          system,
        );
        const markerCount = await page.locator(".sensor-marker").count();
        if (markerCount !== expectedMarkers) {
          throw new Error(`${test.label}: ${system} has ${markerCount} markers, expected ${expectedMarkers}`);
        }
      }

      await page.selectOption("#phantom-select", "U2");
      await page.selectOption("#system-select", "7-EM");
      await page.waitForFunction(() => {
        const title = document.querySelector("#case-title")?.textContent ?? "";
        return title.includes("U2") && title.includes("7-EM");
      });
      if (await page.locator(".sensor-marker").count() !== 7) throw new Error(`${test.label}: U2 7-EM must show seven markers`);
      await page.click('[data-view="xy"]');
      await page.waitForTimeout(400);
      const u2Canvas = await page.locator("#viewer canvas").screenshot();
      const u2Fraction = nonBackgroundFraction(u2Canvas);
      if (u2Fraction < 0.002) throw new Error(`${test.label}: U2 canvas appears blank`);
      if (errors.length) throw new Error(`${test.label}: browser errors: ${errors.join(" | ")}`);
      await page.close();
    }
  } finally {
    await browser.close();
  }
  fs.writeFileSync(path.join(output, "verification.json"), JSON.stringify(results, null, 2));
  console.log(JSON.stringify(results, null, 2));
}

run().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
