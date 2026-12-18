// Chup tung trang mot design Canva tu link /view cong khai (khong can dang nhap).
//
// Cach chay (NODE_PATH tro toi node_modules co playwright):
//   NODE_PATH=~/Projects/AI-Engineering-Coach/node_modules \
//     node capture_canva.js <canva-view-url> <out-dir> [total]
//
// - Viewport 1920x1080, deviceScaleFactor 2 → anh ra 3840x2160 (full khung nguoi xem,
//   con vien den quanh slide — crop bang crop_slides.py o buoc sau).
// - Sang trang bang ArrowRight; so trang doc tu counter "n / N" tren trang.
// - Chong trung trang: hash md5 tung anh, trung hash voi trang truoc nghia la
//   trang CHUA kip chuyen → doi them roi chup lai (toi da 3 lan), van trung thi bao WARN.
// - Link /edit doi dang nhap: script tu doi duoi /edit → /view va bao; neu van gap
//   man hinh login (khong tim thay counter) thi dung lai, yeu cau xin link /view cong khai.

const crypto = require('crypto');
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const RAW_URL = process.argv[2];
const OUT = process.argv[3];
const TOTAL_ARG = process.argv[4] ? parseInt(process.argv[4], 10) : null;

if (!RAW_URL || !OUT) {
  console.error('Usage: node capture_canva.js <canva-view-url> <out-dir> [total]');
  process.exit(1);
}

let URL = RAW_URL;
if (/\/edit(\?|$)/.test(URL)) {
  URL = URL.replace(/\/edit(\?.*)?$/, '/view');
  console.log('WARN: link /edit doi dang nhap — da tu doi sang', URL);
}

function findChrome() {
  if (process.env.PLAYWRIGHT_CHROME) return process.env.PLAYWRIGHT_CHROME;
  const cache = path.join(process.env.HOME || '', 'Library/Caches/ms-playwright');
  try {
    const dirs = fs.readdirSync(cache)
      .filter((d) => d.startsWith('chromium_headless_shell-')).sort().reverse();
    for (const d of dirs) {
      const p = path.join(cache, d, 'chrome-headless-shell-mac-arm64', 'chrome-headless-shell');
      if (fs.existsSync(p)) return p;
    }
  } catch (e) { /* roi xuong default cua playwright */ }
  return undefined; // de playwright tu tim
}

fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: findChrome() });
  const ctx = await browser.newContext({
    viewport: { width: 1920, height: 1080 },
    deviceScaleFactor: 2,
    locale: 'en-US',
  });
  const page = await ctx.newPage();
  await page.goto(URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await page.waitForTimeout(8000);

  // dong dialog neu co (cookie banner, moi dang nhap)
  for (const sel of ['button[aria-label="Close"]', 'text=Dismiss']) {
    try { await page.locator(sel).first().click({ timeout: 2000 }); } catch (e) {}
  }
  await page.waitForTimeout(1000);

  // dem trang bang counter "n / N" tren trang xem
  const counter = await page.evaluate(() => {
    const m = document.body.innerText.match(/(\d+)\s*\/\s*(\d+)/);
    return m ? { cur: +m[1], total: +m[2] } : null;
  });
  console.log('COUNTER:', JSON.stringify(counter));
  const total = counter ? counter.total : TOTAL_ARG;
  if (!total) {
    console.error('FATAL: khong doc duoc counter "n / N" (co the dang gap man hinh '
      + 'dang nhap — can link /view cong khai), va khong truyen [total].');
    await browser.close();
    process.exit(1);
  }

  const md5 = (buf) => crypto.createHash('md5').update(buf).digest('hex');
  let prevHash = null;
  const dups = [];

  for (let i = 1; i <= total; i++) {
    await page.waitForTimeout(2500);
    let buf = await page.screenshot();
    // trung hash voi trang truoc = trang chua chuyen → doi them, chup lai
    let retry = 0;
    while (prevHash && md5(buf) === prevHash && retry < 3) {
      retry += 1;
      console.log(`  retry ${retry}: trang ${i} chua chuyen, doi them 3s...`);
      await page.waitForTimeout(3000);
      buf = await page.screenshot();
    }
    if (prevHash && md5(buf) === prevHash) {
      dups.push(i);
      console.log(`WARN: trang ${i} van trung hash voi trang truoc sau 3 lan thu`);
    }
    prevHash = md5(buf);
    const file = path.join(OUT, `slide-${String(i).padStart(2, '0')}.png`);
    fs.writeFileSync(file, buf);
    console.log('captured', i, 'of', total);
    if (i < total) await page.keyboard.press('ArrowRight');
  }

  await browser.close();
  if (dups.length) console.log('DUP WARN — kiem tra bang mat cac trang:', dups.join(', '));
  console.log('DONE');
})().catch((e) => { console.error('FATAL', e.message); process.exit(1); });
