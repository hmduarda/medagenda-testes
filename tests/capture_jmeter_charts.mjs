import fs from "node:fs";
import path from "node:path";
import { chromium } from "playwright";

const MED = "C:/Users/Eduar/.gemini/antigravity/scratch/medagenda/medagenda";
const IMG = `${MED}/entregavel/imagens`;
const STRESS_HTML = `file:///${MED}/jmeter/relatorios/stress/index.html`;

async function captureChart(page, navText, subText, canvasId, outName) {
  // Click Charts -> subText
  await page.click(`a:has-text("${navText}")`).catch(() => {});
  await page.waitForTimeout(300);
  await page.click(`a:has-text("${subText}")`).catch(() => {});
  await page.waitForTimeout(900);
  const el = page.locator(`#${canvasId}`).locator("..").locator("..");
  await el.scrollIntoViewIfNeeded();
  await page.waitForTimeout(500);
  await el.screenshot({ path: `${IMG}/${outName}` });
  console.log("Captured:", outName);
}

async function main() {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  await page.goto(STRESS_HTML, { waitUntil: "networkidle" });
  await page.waitForTimeout(1000);

  // Also capture Stress Statistics table just in case
  await page.locator("#statisticsTable").locator("..").locator("..").screenshot({ path: `${IMG}/jmeter_stress_statistics.png` });

  // Open Charts menu -> Over Time
  await page.click('a:has-text("Charts")');
  await page.waitForTimeout(400);
  await page.click('a:has-text("Over Time")');
  await page.waitForTimeout(1200);

  // On Over Time page, JMeter HTML report has containers:
  // activeThreadsOverTime, responseTimesOverTime, responseTimePercentilesOverTime
  for (const [id, fname] of [
    ["activeThreadsOverTime", "stress_active_threads.png"],
    ["responseTimesOverTime", "stress_response_times.png"],
    ["responseTimePercentilesOverTime", "stress_percentiles_over_time.png"],
  ]) {
    const loc = page.locator(`#${id}`);
    if (await loc.count()) {
      const box = loc.locator("..").locator("..");
      await box.scrollIntoViewIfNeeded();
      await page.waitForTimeout(400);
      await box.screenshot({ path: `${IMG}/${fname}` });
      console.log("Captured:", fname);
    } else {
      console.log("NOT FOUND:", id);
    }
  }

  // Click Throughput
  await page.click('a:has-text("Throughput")');
  await page.waitForTimeout(1200);
  for (const [id, fname] of [
    ["totalTPS", "stress_total_tps.png"],
    ["responseCodesPerSecond", "stress_response_codes.png"],
  ]) {
    const loc = page.locator(`#${id}`);
    if (await loc.count()) {
      const box = loc.locator("..").locator("..");
      await box.scrollIntoViewIfNeeded();
      await page.waitForTimeout(400);
      await box.screenshot({ path: `${IMG}/${fname}` });
      console.log("Captured:", fname);
    } else {
      console.log("NOT FOUND:", id);
    }
  }

  await browser.close();
}

main().catch((e) => { console.error(e); process.exit(1); });
