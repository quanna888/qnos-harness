// Đồ nghề chung của build-deck: nạp gói Node, khung trang, và các khối dùng chung để vẽ hình của từng slide.
// Hàm vẽ trong figures.js của mỗi bộ slide chỉ dùng các khối ở đây và màu, cỡ chữ của bộ nhận diện.
// Mọi vật thể mang tên text | note | shape | image để check_geometry.py biết ô nào là gì.
const fs = require("fs"), os = require("os"), path = require("path");
const { createRequire } = require("module");

const TOOLS = process.env.QNOS_DECK_TOOLS || path.join(os.homedir(), "Tools", "build-deck");

function need(name) {
  try {
    return createRequire(path.join(TOOLS, "package.json"))(name);
  } catch (e) {
    if (e.code !== "MODULE_NOT_FOUND") throw e;
    throw new Error(`Thiếu gói ${name} ở ${TOOLS}. Chạy scripts/setup_tools.sh rồi dựng lại.`);
  }
}

// Biểu tượng nạp từ gói Tabler trong máy, không gọi mạng
function iconPng(name, color) {
  const file = path.join(TOOLS, "node_modules", "@tabler", "icons", "icons", "outline", `${name}.svg`);
  if (!/^[a-z0-9-]+$/.test(name) || !fs.existsSync(file)) throw new Error(`Không có biểu tượng '${name}' trong bộ Tabler outline`);
  const svg = fs.readFileSync(file, "utf8").replace(/currentColor/g, `#${color}`);
  const { Resvg } = need("@resvg/resvg-js");
  return new Resvg(svg, { fitTo: { mode: "width", value: 256 } }).render().asPng();
}

function createKit(tokens) {
  const Pptx = need("pptxgenjs"), pres = new Pptx();
  const C = tokens.colors, Z = tokens.sizes, { w: W, h: H, margin: M } = tokens.page;
  pres.defineLayout({ name: "PAGE", width: W, height: H });
  pres.layout = "PAGE";
  pres.theme = { headFontFace: tokens.font, bodyFontFace: tokens.font };
  let slide = null, pageNo = 0;

  // Hai từ cuối dính nhau bằng dấu cách không ngắt, để không rớt một từ xuống dòng riêng
  const tie = (v) => (typeof v === "string" && v.split(" ").length > 3 ? v.replace(/ (\S+)$/, " $1") : v);
  const text = (value, x, y, w, h, size, o = {}) => slide.addText(tie(value), {
    objectName: "text", x, y, w, h, fontSize: size, fontFace: tokens.font, color: C.text, margin: 0, valign: "top", isTextBox: true, ...o });
  const note = (value, x, y, w, h, o = {}) => text(value, x, y, w, h, Z.note, { objectName: "note", color: C.muted, ...o });
  const rect = (x, y, w, h, fill, o = {}) => slide.addShape(o.round ? pres.shapes.ROUNDED_RECTANGLE : pres.shapes.RECTANGLE, {
    objectName: "shape", x, y, w, h, fill: { color: fill }, line: o.line ? { color: o.line, width: 1.5 } : { type: "none" }, ...(o.round ? { rectRadius: 0.12 } : {}) });
  const diamond = (x, y, size, fill) => slide.addShape(pres.shapes.DIAMOND, { objectName: "shape", x, y, w: size, h: size, fill: { color: fill }, line: { type: "none" } });
  const arrow = (x1, y1, x2, y2, color, width = 3, head = true) => slide.addShape(pres.shapes.LINE, {
    objectName: "shape", x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.max(Math.abs(x2 - x1), 0.001), h: Math.max(Math.abs(y2 - y1), 0.001),
    flipV: y2 < y1, flipH: x2 < x1, line: { color: color || C.line, width, endArrowType: head ? "triangle" : undefined } });
  const icon = (name, color, x, y, size) => slide.addImage({
    objectName: "image", data: `image/png;base64,${iconPng(name, color).toString("base64")}`, x, y, w: size, h: size });

  // Khối có nhãn: nền, nhãn đậm, dòng phụ tùy chọn; chữ đổi màu theo nền
  const ink = (fill) => ([C.accent, C.accent_dark, C.ink].includes(fill) ? C.white : C.ink);
  function box(x, y, w, h, o = {}) {
    const fill = o.fill || C.box, color = o.color || ink(fill), pad = o.pad ?? 0.12;
    rect(x, y, w, h, fill, o);
    const runs = [{ text: tie(o.title || ""), options: { bold: true, fontSize: o.size || Z.lead, breakLine: !!o.sub } }];
    if (o.sub) runs.push({ text: tie(o.sub), options: { fontSize: o.subSize || Z.small } });
    text(runs, x + pad, y, w - 2 * pad, h, o.size || Z.lead, { color, align: o.align || "center", valign: "middle" });
  }
  // Chuỗi khối nối bằng mũi tên. Một khối có split thì chia dọc thành các ô, mỗi ô một nền.
  // Trả về toạ độ từng khối để hàm vẽ ghi chú thêm.
  function chain(items, x, y, w, h, o = {}) {
    const gap = o.gap ?? 0.45, bw = (w - gap * (items.length - 1)) / items.length;
    return items.map((it, i) => {
      const bx = x + i * (bw + gap);
      if (it.split) {
        const sh = h / it.split.length;
        it.split.forEach((part, j) => box(bx, y + j * sh, bw, sh, { ...part, size: part.size || Z.small }));
      } else box(bx, y, bw, h, it);
      if (i < items.length - 1) arrow(bx + bw + 0.06, y + h / 2, bx + bw + gap - 0.06, y + h / 2, o.arrow || C.muted, 2.5);
      return { x: bx, y, w: bw, h };
    });
  }
  function legend(entries, x, y, step = 3.2) {
    entries.forEach((e, i) => {
      rect(x + i * step, y + 0.06, 0.3, 0.3, e.fill);
      text(e.text, x + i * step + 0.45, y, step - 0.55, 0.42, Z.small, { color: C.muted, valign: "middle" });
    });
  }

  function newPage(bare) {
    slide = pres.addSlide();
    pageNo += 1;
    if (!bare) note(String(pageNo).padStart(2, "0"), W - M - 0.8, H - 0.55, 0.8, 0.35, { bold: true, color: C.accent, align: "right" });
  }
  // Khung trang: nhãn phần, tiêu đề, dải kết, dòng nguồn. Trả về vùng trống dành cho hình.
  function frame(s) {
    newPage(false);
    // Tiêu đề xuống hai dòng khi dài hơn số chữ một dòng chứa được (chữ đậm rộng khoảng 0,52 cỡ chữ)
    const long = s.title.length > (W - 2 * M) * 72 / (Z.title * 0.52), top = long ? 2.5 : 1.85;
    if (s.kicker) text(s.kicker, M, 0.35, W - 2 * M, 0.4, Z.kicker, { bold: true, color: C.accent, charSpacing: 2 });
    text(s.title, M, 0.8, W - 2 * M, long ? 1.4 : 0.8, Z.title, { bold: true, color: C.ink });
    if (s.source) note(s.source, M, H - 0.55, W - 2 * M - 1, 0.35);
    let bottom = H - 0.75;
    if (s.bar) {
      bottom -= 0.95;
      rect(M, bottom, W - 2 * M, 0.95, C.accent);
      text(s.bar, M + 0.4, bottom, W - 2 * M - 0.8, 0.95, Z.lead, { bold: true, color: C.white, valign: "middle" });
      bottom -= 0.25;
    }
    return { x: M, y: top, w: W - 2 * M, h: bottom - top };
  }
  const write = (file) => pres.writeFile({ fileName: file });
  return { C, Z, W, H, M, text, note, rect, diamond, arrow, icon, box, chain, legend, newPage, frame, write };
}

module.exports = { createKit, need };
