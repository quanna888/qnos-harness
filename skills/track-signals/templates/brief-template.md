# Khuôn brief và nguyên tắc trình bày (nút summarize)

Sinh brief markdown theo đúng luật trong `QN OS/CLAUDE.md`: không dump, mỗi mục kết bằng đề xuất hành động, luôn nêu trade-off, chỉ nổi cái cần anh. Soạn vào `~/.config/qnos/track-signals/work/brief.md`; nút write-output ghi vào vault.

## Nguyên tắc trình bày (học từ brief mẫu đã duyệt)

- Mở đầu là một hai câu bối cảnh cửa sổ quét (bao lâu, có gì đặc biệt: cuối tuần, lễ, cao điểm), giúp anh hiệu chỉnh kỳ vọng trước khi đọc.
- Nhóm theo mức khẩn (🔴 rồi 🟡 rồi 🟢), item đánh số liên tục để anh trả lời "làm 1, 3, 5". Trong mỗi mức, item cùng strategic thread đứng cạnh nhau.
- Mỗi item phải ghi rõ nguồn chi tiết ở dòng `*Nguồn:*` ngay dưới tiêu đề, không chỉ ghi actor trần:
  - email: `📧 Email từ {tên người gửi} <{địa chỉ}> — "{tiêu đề thư nguyên văn}" · {ngày giờ}`
  - telegram: `💬 Telegram · group "{tên group}" — {người nhắn} · {ngày giờ}`
  - meeting: `📝 Meeting note "{tên file}" · {ngày}`
  Mục đích: anh nhìn một dòng biết ngay thư nào, group nào để tự mở kiểm tra. Item 🟢, 🧠 và carry-over gọn hơn: tối thiểu kèm tên group (telegram) hoặc người gửi cộng tiêu đề (email) inline.
- Mỗi item 🔴/🟡: trích nguyên văn một câu đắt nhất (blockquote, không diễn giải), rồi dòng `→` nhận định cộng việc cần làm. Item cao nhất thêm *Ngữ cảnh vault* và *Trade-off*.
- Cảnh báo hoặc vấn đề lặp: ghi rõ tuổi ("trending từ {ngày đầu}, ~{N} tuần, chưa thấy xử lý").
- Cụm tín hiệu cùng chủ đề đáng chú ý nhưng chưa cần tay anh (ví dụ hoạt động AI đơn vị bạn) tách thành mục chủ đề riêng (🧠), đừng rải lẻ vào Tham khảo.
- Kết bằng ✅ TOP 3 ưu tiên cho buổi làm việc kế tiếp, chọn từ 🔴 cộng carry-over sắp deadline, mỗi dòng nói rõ vì sao nó vào TOP.
- Câu chốt cuối: một câu mời đi sâu ("muốn tôi kéo full thread X / đào sâu Y không?"). Brief là cửa vào, không phải điểm cuối.
- Không có gì ở 🔴/🟡 thì nói thẳng "Không có việc cần anh", đừng bịa để lấp. Carry-over rỗng thì bỏ mục, đừng để header trống.

## Khuôn

```markdown
---
type: track-signals
date: {YYYY-MM-DD}
generated: {ISO timestamp}
window: {from → to}
threads: [{thread đã chạm}]
---

# 📩 Signal Brief — {từ} → {đến}

{1-2 câu bối cảnh cửa sổ: khoảng thời gian, đặc điểm (lễ/cuối tuần/cao điểm), mật độ tín hiệu.}

## 🔴 Cần xử lý ngay
**1. {Tiêu đề ngắn}**
- *Nguồn:* 📧 Email từ {tên người gửi} <{địa chỉ}> — "{tiêu đề thư}" · {ngày giờ}  (hoặc 💬 Telegram · group "{tên group}" — {người nhắn} · {ngày giờ})
> *"{trích nguyên văn câu đắt nhất}"*
→ **{nhận định 1 câu}**: {việc cần làm cụ thể}.
- *Ngữ cảnh vault:* {nối project/Chess Move/GOALS/pattern — chỉ item nặng nhất}
- *Trade-off:* {đánh đổi gì}
- [mở]({link})

**2. ...**

## 🟡 Quan trọng (chưa cháy)
**{n}. {Tiêu đề}**
- *Nguồn:* {📧/💬 chi tiết như trên} · {ngày}
> *"{trích}"*
→ {nhận định + đề xuất}. · [mở]({link})

## 🧠 {Chủ đề nổi} (nếu có — vd hoạt động AI đơn vị khác)
- **{item}** ({actor}, {ngày}) — {1 dòng} → {vì sao đáng để mắt}

## 🟢 Tham khảo
- {gộp nhóm: báo cáo tự động đủ/thiếu · thư cá nhân · newsletter} — mỗi nhóm 1 dòng.

## ⚠️ Carry-over còn treo
- **{item}** — treo từ {ngày} (~{tuổi}). {trạng thái/deadline}. · [mở]({link})

## ✅ TOP {1-3} ưu tiên {buổi kế tiếp}
1. **{việc}** — {vì sao số 1: deadline hôm nay / tồn quá lâu / khoá cam kết}
2. ...

## 📥 Đã quét
Email {quét}/{ước tính của Gmail} · Meeting {n} · Telegram {n/off} · Jira {n/off} — giữ {x}/{tổng}, drop {skip}.
{⚠️ Nguồn lỗi: {source} — {lý do} (nếu có)}

{Câu mời đi sâu: "Muốn tôi kéo lại thread {X} hay đào sâu {Y} không?"}
```

## Đầu vào cho nút write-output

Cùng với `~/.config/qnos/track-signals/work/brief.md`, soạn ba file JSON:
- `~/.config/qnos/track-signals/work/surfaced.json`: mảng id của mọi Signal đã lên brief (kể cả 🟢).
- `~/.config/qnos/track-signals/work/open_items.json`: mảng item 🔴/🟡 (mới hoặc gặp lại), mỗi item `{id, title, tier, link, source, due?, note?}`.
- `~/.config/qnos/track-signals/work/resolved.json` và `~/.config/qnos/track-signals/work/expired.json`: mảng id item cũ đã xác nhận xử lý, và id item quá tuổi (lấy từ `expired_now` của carry_over.py sau khi đã đưa một lần cuối).
