import { chromium } from "playwright";

const MED = "C:/Users/Eduar/.gemini/antigravity/scratch/medagenda/medagenda";
const IMG = `${MED}/entregavel/imagens`;

async function snapPanels(page, url, items) {
  await page.goto(url, { waitUntil: "networkidle" });
  await page.waitForTimeout(800);
  for (const [id, fname] of items) {
    const panel = page.locator(`#${id}`);
    const canvas = panel.locator("canvas.flot-base").first();
    const isCanvasVisible = await canvas.isVisible().catch(() => false);
    if (!isCanvasVisible) {
      await panel.locator(".click-title").click();
      await canvas.waitFor({ state: "visible", timeout: 5000 }).catch(() => {});
      await page.waitForTimeout(900);
    }
    await panel.scrollIntoViewIfNeeded();
    await page.waitForTimeout(400);
    await panel.screenshot({ path: `${IMG}/${fname}` });
    console.log("Captured:", fname);
  }
}

async function main() {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 950 } });
  await snapPanels(page, `file:///${MED}/jmeter/relatorios/stress/content/pages/OverTime.html`, [
    ["activeThreadsOverTime", "stress_active_threads.png"],
    ["responseTimesOverTime", "stress_response_times.png"],
    ["responseTimePercentilesOverTime", "stress_percentiles_over_time.png"],
  ]);
  await snapPanels(page, `file:///${MED}/jmeter/relatorios/stress/content/pages/Throughput.html`, [
    ["totalTPS", "stress_total_tps.png"],
    ["codesPerSecond", "stress_response_codes.png"],
  ]);
  await browser.close();
}

main().catch((e) => { console.error(e); process.exit(1); });
