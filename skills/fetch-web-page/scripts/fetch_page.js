#!/usr/bin/env node
// Lấy một trang web thành file Markdown.
//
//   node fetch_page.js <link> -o <file.md> [--render]
//
// Tải thường trước; trang trả về dưới MIN_WORDS từ hoặc lỗi tạm thời thì mở bằng Chrome chạy ẩn.
// Trang từ chối bằng mã HTTP (REFUSED) thì dừng ngay, không thử lại bằng Chrome. Trang chặn, đòi đăng
// nhập hay đòi xác minh là người thì không ghi file. --render: đi thẳng tới Chrome. In ra một dòng JSON. Mã thoát: 0 xong · 2 đầu vào sai · 3 trang chặn · 4 lỗi khác.

const { execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const MIN_WORDS = 50;          // dưới mức này coi như chưa lấy được nội dung
const SHORT_PAGE_WORDS = 200;  // trang chặn và trang đăng nhập luôn ngắn; trang dài hơn là bài viết thật
const LOW_COVERAGE = 0.3;      // file giữ dưới mức này so với số chữ hiện trên trang thì cảnh báo
const FETCH_TIMEOUT_MS = 15000;
const RENDER_TIMEOUT_MS = 30000;
const DEADLINE_MS = Number(process.env.FETCH_PAGE_DEADLINE_MS) || 60000;  // hạn chót cho cả lượt mở Chrome
const REFUSED = [401, 403, 407, 429, 451];
const USER_AGENT = 'Mozilla/5.0 (compatible; fetch-web-page/1.0)';

const CHALLENGE = /just a moment|attention required|checking your browser|verify(ing)? (that )?you are (a )?human|unusual traffic|captcha|xác (minh|nhận).{0,30}(con người|không phải.{0,10}(robot|người máy))/i;
const FORBIDDEN = /access denied|forbidden|request blocked|you have been blocked|truy cập bị (từ chối|chặn)/i;
const LOGIN_PATH = /\/(log-?in|sign-?in|sso|dang-nhap)([/?.]|$)/i;
const BLOCK_REASON = {
  forbidden: 'trang cấm truy cập',
  login: 'trang đòi đăng nhập',
  challenge: 'trang đòi xác minh là người',
  rate_limited: 'trang giới hạn số lần truy cập',
};

class Stop extends Error {
  constructor(code, status, reason, extra = {}) {
    super(reason);
    Object.assign(this, { code, result: { status, reason, ...extra } });
  }
}

// Chữ Hán, kana và chữ Thái viết liền không dấu cách nên đếm từng ký tự.
const JOINED = '\\p{Script=Han}\\p{Script=Hiragana}\\p{Script=Katakana}\\p{Script=Thai}';
const WORD = new RegExp(`[${JOINED}]|[^\\s${JOINED}]+`, 'gu');
const countWords = (text) => (text.match(WORD) || []).length;

function detectBlock({ httpStatus, title = '', text = '', hasPassword, url, finalUrl }) {
  const words = countWords(text);
  const short = words < SHORT_PAGE_WORDS;
  // Trang thật hay nhắc reCAPTCHA ở chân trang, nên chỉ xét phần thân khi trang gần như trống.
  if (short && CHALLENGE.test(title)) return 'challenge';
  if (words < MIN_WORDS && CHALLENGE.test(text)) return 'challenge';
  if (httpStatus === 401 || httpStatus === 407) return 'login';
  if (httpStatus === 403 || httpStatus === 451) return 'forbidden';
  if (httpStatus === 429) return 'rate_limited';
  if (short && FORBIDDEN.test(title)) return 'forbidden';
  if (short && hasPassword) return 'login';
  if (short && finalUrl && LOGIN_PATH.test(new URL(finalUrl).pathname) && !LOGIN_PATH.test(new URL(url).pathname)) return 'login';
  return null;
}

function visibleText(html) {
  return html
    .replace(/<!--[\s\S]*?-->/g, ' ')
    .replace(/<(script|style|noscript|template|svg|head)\b[\s\S]*?<\/\1\s*>/gi, ' ')
    .replace(/<[^>]+>/g, ' ');
}

function frontmatter(fields) {
  const lines = Object.entries(fields).filter(([, v]) => v).map(([k, v]) => `${k}: ${JSON.stringify(v)}`);
  return `---\n${lines.join('\n')}\n---\n\n`;
}

function globalModules() {
  return execFileSync('npm', ['root', '-g'], { encoding: 'utf8' }).trim();
}

function loadDefuddle() {
  try {
    return require(path.join(globalModules(), 'defuddle', 'dist', 'node.js')).Defuddle;
  } catch (e) {
    throw new Stop(4, 'missing_tool', `chưa có defuddle, cài bằng: npm install -g defuddle (${e.message.split('\n')[0]})`);
  }
}

function loadChromium() {
  const root = globalModules();
  try {
    return require(require.resolve('playwright', { paths: [root, path.join(root, '@playwright', 'cli')] })).chromium;
  } catch (e) {
    throw new Stop(4, 'missing_tool', `chưa có playwright, cài bằng: npm install -g @playwright/cli (${e.message.split('\n')[0]})`);
  }
}

function decode(buffer, contentType) {
  const head = buffer.subarray(0, 2048).toString('latin1');
  const charset = (contentType.match(/charset=["']?([^\s;"']+)/i) || head.match(/<meta[^>]+charset=["']?([^\s"'>;/]+)/i) || [])[1];
  try {
    return new TextDecoder(charset || 'utf-8').decode(buffer);
  } catch {
    return new TextDecoder('utf-8').decode(buffer);
  }
}

async function loadPlain(url) {
  const res = await fetch(url, {
    headers: { 'User-Agent': USER_AGENT, Accept: 'text/html,application/xhtml+xml,text/markdown,text/plain' },
    signal: AbortSignal.timeout(FETCH_TIMEOUT_MS),
  });
  const type = res.headers.get('content-type') || 'text/html';
  const isText = /text\/(plain|markdown|x-markdown)/i.test(type);
  if (res.ok && !isText && !/html/i.test(type)) {
    await res.body?.cancel();
    throw new Stop(4, 'not_a_page', `link trỏ tới một file (${type}), không phải trang web`);
  }
  const body = decode(Buffer.from(await res.arrayBuffer()), type);
  const page = { url, finalUrl: res.url, httpStatus: res.status, html: body };
  if (isText) return { ...page, raw: true, text: body };
  return {
    ...page,
    text: visibleText(body),
    title: (body.match(/<title[^>]*>([\s\S]*?)<\/title>/i) || [])[1],
    hasPassword: /<input[^>]+type=["']?password/i.test(body),
  };
}

// Phiên Chrome mới, không mang cookie hay tài khoản của người dùng.
async function loadRendered(url) {
  const chromium = loadChromium();
  let browser;
  try {
    browser = await chromium.launch({ channel: 'chrome', headless: true });
  } catch (e) {
    throw new Stop(4, 'missing_tool', `không mở được Google Chrome (${e.message.split('\n')[0]})`);
  }
  try {
    return await withDeadline(readPage(browser, url));
  } finally {
    await browser.close();
  }
}

// Trang chạy vòng lặp vô tận làm mọi lệnh đọc trang chờ mãi, nên cả lượt phải có hạn chót.
function withDeadline(work) {
  let timer;
  const late = new Promise((_, reject) => {
    timer = setTimeout(() => reject(new Stop(4, 'timeout', `trang không phản hồi sau ${DEADLINE_MS / 1000} giây`)), DEADLINE_MS);
  });
  return Promise.race([work, late]).finally(() => clearTimeout(timer));
}

async function readPage(browser, url) {
  const page = await browser.newPage();
  const res = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: RENDER_TIMEOUT_MS });
  await page.waitForLoadState('networkidle', { timeout: 8000 }).catch(() => {});
  await scrollUntilStable(page);
  const seen = await page.evaluate(() => ({
    title: document.title,
    text: document.body ? document.body.innerText : '',
    hasPassword: [...document.querySelectorAll('input[type=password]')].some((e) => e.offsetParent),
  }));
  return { url, finalUrl: page.url(), httpStatus: res ? res.status() : 0, html: await page.content(), ...seen };
}

// Cuộn dần để trang nạp nốt phần chỉ hiện khi người đọc kéo xuống.
async function scrollUntilStable(page) {
  let last = -1;
  for (let i = 0; i < 8; i += 1) {
    await page.mouse.wheel(0, 4000);
    await page.waitForTimeout(400);
    const n = await page.evaluate(() => (document.body ? document.body.innerText.length : 0));
    if (n === last) return;
    last = n;
  }
}

async function toMarkdown(page, Defuddle) {
  if (page.raw) return { ...page, markdown: page.html, words: countWords(page.html) };
  const r = await Defuddle(page.html, page.finalUrl, { markdown: true, useAsync: false });   // không gọi dịch vụ đọc hộ
  return { ...page, markdown: r.content || '', words: countWords(r.content || ''), title: r.title || page.title, author: r.author, published: r.published };
}

function stopBlocked(page, block) {
  throw new Stop(3, 'blocked', `${BLOCK_REASON[block]} (mã HTTP ${page.httpStatus})`, { block });
}

async function tryPlain(url, Defuddle) {
  try {
    const page = await loadPlain(url);
    if (REFUSED.includes(page.httpStatus)) stopBlocked(page, detectBlock(page));
    if (page.httpStatus >= 400 || detectBlock(page)) return null;
    const doc = await toMarkdown(page, Defuddle);
    if (page.raw && doc.words === 0) throw new Stop(4, 'empty', 'link trả về một file chữ rỗng');
    return page.raw || doc.words >= MIN_WORDS ? { ...doc, method: 'plain' } : null;
  } catch (e) {
    if (e instanceof Stop) throw e;
    return null;   // lỗi mạng hay hết giờ: để Chrome thử, Chrome hỏng thì báo lỗi của Chrome
  }
}

async function renderPage(url, Defuddle) {
  const page = await loadRendered(url);
  const block = detectBlock(page);
  if (block) stopBlocked(page, block);
  if (page.httpStatus >= 400) throw new Stop(4, 'http_error', `trang trả mã lỗi HTTP ${page.httpStatus}`);
  const doc = await toMarkdown(page, Defuddle);
  if (doc.words === 0) throw new Stop(4, 'empty', 'trang mở được nhưng không có chữ nào để lấy');
  return { ...doc, method: 'chrome' };
}

function warningsFor(doc, visibleWords) {
  const out = [];
  if (!doc.raw && doc.words < visibleWords * LOW_COVERAGE) {
    out.push(`file giữ ${doc.words} từ trong khi trang hiện ${visibleWords} từ: đối chiếu với trang gốc`);
  }
  if (doc.words < MIN_WORDS) out.push(`file chỉ có ${doc.words} từ`);
  return out;
}

function parseArgs(argv) {
  const [url, flag, out, ...rest] = argv.filter((a) => a !== '--render');
  if (!url || flag !== '-o' || !out || rest.length) {
    throw new Stop(2, 'bad_input', 'cách dùng: node fetch_page.js <link> -o <file.md> [--render]');
  }
  if (!URL.canParse(url) || !/^https?:$/.test(new URL(url).protocol)) {
    throw new Stop(2, 'bad_input', `link phải bắt đầu bằng http:// hoặc https://: ${url}`);
  }
  if (fs.existsSync(out)) throw new Stop(2, 'bad_input', `file đã có, chọn tên khác: ${out}`);
  if (!fs.existsSync(path.dirname(path.resolve(out)))) throw new Stop(2, 'bad_input', `thư mục chưa có: ${path.dirname(out)}`);
  return { url, out, render: argv.includes('--render') };
}

async function main(argv) {
  const { url, out, render } = parseArgs(argv);
  const Defuddle = loadDefuddle();
  const doc = (!render && await tryPlain(url, Defuddle)) || await renderPage(url, Defuddle);
  const visibleWords = countWords(doc.text);
  const head = frontmatter({
    title: doc.title, source: doc.finalUrl, author: doc.author, published: doc.published,
    fetched: new Date().toLocaleDateString('sv-SE'), method: doc.method,
  });
  fs.writeFileSync(out, `${head}${doc.markdown.trim()}\n`, { flag: 'wx' });
  return { status: 'ok', path: out, method: doc.method, words: doc.words, visible_words: visibleWords, warnings: warningsFor(doc, visibleWords) };
}

module.exports = { countWords, detectBlock, frontmatter, warningsFor };

if (require.main === module) {
  main(process.argv.slice(2)).then(
    (r) => console.log(JSON.stringify(r)),
    (e) => {
      console.log(JSON.stringify(e instanceof Stop ? e.result : { status: 'error', reason: e.message.split('\n')[0] }));
      process.exitCode = e instanceof Stop ? e.code : 4;
    },
  );
}
