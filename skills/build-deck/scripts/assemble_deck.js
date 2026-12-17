#!/usr/bin/env node
// Ghép bộ slide PPTX từ deck.json. Bìa, mục lục và chữ lớn vẽ theo khuôn chung; mỗi slide hình gọi
// hàm cùng mã trong figures.js đặt cạnh deck.json. Mọi chữ là ô chữ của PowerPoint, sửa được.
// Cách gọi: node assemble_deck.js <deck.json> <ra.pptx> [--tokens <bộ nhận diện.json>] [--only <mã slide>]
// Chạy check_deck.py trước: script này không soát lại bảng phác hình.
const fs = require("fs"), path = require("path");
const { createKit } = require("./deck_kit");

function option(argv, name) {
  const at = argv.indexOf(name);
  return at < 0 ? [undefined, argv] : [argv[at + 1], [...argv.slice(0, at), ...argv.slice(at + 2)]];
}

function cover(kit, s) {
  const { C, W, H, M } = kit, c = s.content || {};
  kit.newPage(true);
  kit.rect(0, 0, 0.45, H, C.accent);
  if (c.unit) kit.text(c.unit, M + 0.4, 1.0, W - 2 * M, 0.5, 20, { bold: true, color: C.accent });
  kit.text(s.title, M + 0.4, 3.2, W - 2 * M - 1, 2.8, 56, { bold: true, color: C.ink, valign: "bottom" });
  if (c.subtitle) kit.text(c.subtitle, M + 0.4, 6.4, W - 2 * M - 1, 1.2, 26);
  if (c.event) kit.text(c.event, M + 0.4, 9.6, W - 2 * M - 1, 0.6, 20, { color: C.muted });
}

function contents(kit, c, a) {
  const { C } = kit, step = Math.min(1.7, a.h / c.rows.length);
  c.rows.forEach((r, i) => {
    const y = a.y + i * step;
    kit.text(String(i + 1), a.x, y, 1.2, step - 0.3, 40, { bold: true, color: C.accent, valign: "middle" });
    kit.text(r.title, a.x + 1.4, y, a.w - 3.4, step - 0.3, 26, { bold: true, color: C.ink, valign: "middle" });
    if (r.page) kit.text(String(r.page), a.x + a.w - 1.6, y, 1.6, step - 0.3, 26, { bold: true, color: C.muted, align: "right", valign: "middle" });
    kit.arrow(a.x, y + step - 0.15, a.x + a.w, y + step - 0.15, C.line, 1, false);
  });
}

function statement(kit, c, a) {
  kit.rect(a.x, a.y + a.h * 0.2, 0.16, a.h * 0.6, kit.C.accent);
  kit.text(c.text, a.x + 0.7, a.y + a.h * 0.2, a.w - 1.4, a.h * 0.6, 40, { bold: true, color: kit.C.ink, valign: "middle" });
}

function draw(kit, slide, figures) {
  if (slide.kind === "cover") return cover(kit, slide);
  const area = kit.frame(slide);
  if (slide.kind === "contents") return contents(kit, slide.content, area);
  if (slide.kind === "statement") return statement(kit, slide.content, area);
  const fn = figures[slide.id];
  if (typeof fn !== "function") throw new Error(`figures.js chưa có hàm vẽ cho '${slide.id}'`);
  return fn(kit, area, slide);
}

async function main(argv) {
  const [tokensArg, rest] = option(argv, "--tokens"), [only, args] = option(rest, "--only");
  const [deckFile, outFile] = args;
  if (!deckFile || !outFile) throw new Error("Cách gọi: assemble_deck.js <deck.json> <ra.pptx> [--tokens <file>] [--only <mã slide>]");
  if (fs.existsSync(path.join(path.dirname(outFile), `~$${path.basename(outFile)}`))) throw new Error(`${outFile} đang mở trong PowerPoint, đóng rồi chạy lại`);
  const deck = JSON.parse(fs.readFileSync(deckFile, "utf8"));
  const figuresFile = deck.figures && path.resolve(path.dirname(deckFile), deck.figures);
  const figures = figuresFile && fs.existsSync(figuresFile) ? require(figuresFile) : {};
  const tokens = JSON.parse(fs.readFileSync(tokensArg || path.join(__dirname, "..", "references", "brand-tokens.json"), "utf8"));
  const kit = createKit(tokens);
  const slides = only ? deck.slides.filter((s) => s.id === only) : deck.slides;
  if (!slides.length) throw new Error(`Không có slide mang mã '${only}'`);
  for (const [i, slide] of slides.entries()) {
    try {
      await draw(kit, slide, figures);
    } catch (e) {
      throw new Error(`slide ${i + 1} (${slide.id || slide.kind}): ${e.message}`);
    }
  }
  await kit.write(outFile);
  console.log(`${outFile}: ${slides.length} slide`);
}

main(process.argv.slice(2)).catch((e) => { console.error(e.message); process.exit(1); });
