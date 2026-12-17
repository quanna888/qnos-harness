// Hàm vẽ của bộ mẫu. Mỗi khóa là mã một slide hình trong deck.json; hàm nhận bộ đồ nghề, vùng trống và slide.
module.exports = {
  "slow-step": (kit, a) => {
    const { C, Z } = kit, h = 2.6, y = a.y + (a.h - h) / 2 - 0.4;
    const boxes = kit.chain([
      { title: "Nhận việc", sub: "1 ngày" }, { title: "Thực hiện", sub: "2 ngày" },
      { title: "Kiểm tra", sub: "9 ngày", fill: C.accent, size: 28 }, { title: "Bàn giao", sub: "1 ngày" },
    ], a.x, y, a.w, h, { gap: 0.6 });
    const k = boxes[2];
    kit.text("Việc nằm chờ lâu nhất", k.x - 0.5, k.y + h + 0.2, k.w + 1, 0.5, Z.body, { bold: true, color: C.accent, align: "center" });
  },
};
