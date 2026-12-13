import { chromium } from "playwright";

const MED = "C:/Users/Eduar/.gemini/antigravity/scratch/medagenda/medagenda";
const IMG = `${MED}/entregavel/imagens`;
const THROUGHPUT_HTML = `file:///${MED}/jmeter/relatorios/stress/content/pages/Throughput.html`;

async function main() {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  await page.goto(THROUGHPUT_HTML, { waitUntil: "networkidle" });
  await page.waitForTimeout(1000);

  for (const [id, fname] of [
    ["totalTPS", "stress_total_tps.png"],
    ["codesPerSecond", "stress_response_codes.png"],
  ]) {
    // Expand panel if collapsed
    await page.evaluate((elId) => {
      const el = document.getElementById(elId);
      const body = el?.querySelector(".panel-collapse");
      if (body && !body.classList.contains("in")) body.classList.add("in");
    }, id);
    await page.waitForTimeout(400);
    const el = page.locator(`#${id}`);
    await el.scrollIntoViewIfNeeded();
    await page.waitForTimeout(500);
    await el.screenshot({ path: `${IMG}/${fname}` });
    console.log("Captured:", fname);
  }
  await browser.close();
}

main().catch((e) => { console.error(e); process.exit(1); });
