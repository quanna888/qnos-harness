---
name: build-slide-from-image
description: Dựng slide PPTX giống một ảnh mẫu do Giám đốc gửi, thêm vào deck sinh từ script pptxgenjs. Dùng khi Giám đốc nói "tạo slide giống ảnh", "tạo slide giống hệt ảnh đính kèm", "dựng slide theo ảnh", "add slide vào file pptx". Ưu tiên icon vector có sẵn; chỉ bóc ảnh khi không có vector tương đương.
---

# Dựng slide PPTX từ ảnh mẫu

Quy trình chuẩn khi Giám đốc gửi một ảnh slide và yêu cầu dựng lại giống hệt rồi thêm vào deck. Nguyên tắc gốc: **slide phải sửa được** (chữ là text box, không phải ảnh chụp chữ), và **sửa nội dung là sửa script build rồi build lại**, không sửa tay file pptx.

## Hệ đỏ Viettel cho deck báo cáo TGĐ

Mọi deck trình Tổng Giám đốc dùng chung hệ style này. CLAUDE.md của từng project báo cáo chỉ trỏ về mục này và ghi thêm phần riêng của deck mình.

- Mã màu không chép vào skill này, để bảng màu chỉ nằm một nơi. Deck đã có script build thì dùng các hằng màu khai ở đầu script đó, để slide mới khớp slide cũ. Deck dựng mới thì lấy màu, phông và cỡ chữ từ `references/brand-tokens.json` của skill `build-deck`.
- Chữ Arial, nền trắng phẳng, màu đỏ nhấn (khóa `accent` trong `brand-tokens.json`) là điểm nhấn duy nhất.
- Tiêu đề slide là câu kết luận chữ đen có gạch chân đỏ. Nhãn mục màu xám. Bìa chữ đen nhấn đỏ. Trang ngăn phần và trang kết nền đỏ.
- Icon vector dùng biến thể `-red`.
- Màu lạ từ nguồn ngoài quy về bảng màu của deck: màu bão hòa về đỏ, màu tối về than, nền nhạt về hồng hoặc xám.
- Không đề xuất hệ màu khác.

## Bước 1 — Xác định deck đích và script build

- Không có deck mặc định. Giám đốc chưa nêu deck đích thì hỏi trước khi làm. Có deck đích rồi thì tìm script build trong thư mục `pptx-src/` cạnh file đó; deck không có script build thì hỏi lại trước khi làm.
- Vị trí chèn: nếu ảnh cùng chủ đề với một slide đang có thì chèn ngay sau slide đó; không rõ thì thêm vào cuối deck. Luôn báo vị trí đã chèn và mời Giám đốc ra lệnh chuyển chỗ.

## Bước 2 — Chép nội dung chữ từ ảnh

- Chép **nguyên văn** mọi chữ trong ảnh thành text box PPTX. Chữ trong ảnh là văn bản trích nguyên văn nên giữ nguyên dấu gạch, dấu mũi tên, tiếng Anh xen tiếng Việt.
- Gặp lỗi chính tả hiển nhiên trong ảnh (ví dụ "danh tình" thay vì "danh tính") thì sửa và **liệt kê rõ trong báo cáo cuối** cho Giám đốc duyệt. Chữ mờ đọc không chắc thì ghi phương án đã chọn và hỏi.

## Bước 3 — Icon và hình minh họa: vector trước, bóc ảnh sau

Thứ tự ưu tiên bắt buộc:

1. **Icon vector đã có trong project**: tra `pptx-src/icons/` (bộ Tabler Icons 3.31.0; bản màu theo hậu tố, chuẩn deck là `-red` EE0033, ngoài ra có gốc, `-grey` 777777, `-dark` 333333).
2. **Icon vector tải thêm**: icon một màu dạng nét (đồng hồ, khiên, bánh răng...) tìm tên gần nhất trong bộ Tabler outline rồi tải và sinh 4 bản màu:
   ```bash
   cd pptx-src/icons && for n in <ten-icon>; do curl -sf "https://cdn.jsdelivr.net/npm/@tabler/icons@3.31.0/icons/outline/$n.svg" -o "$n.svg" && for v in red:EE0033 grey:777777 dark:333333; do c="${v#*:}"; sd="${v%%:*}"; sed "s/currentColor/#$c/g" "$n.svg" > "$n-$sd.svg"; done; done
   ```
3. **Bóc từ ảnh gốc** (bước 4): chỉ cho hình mà vector không thay được — minh họa nhiều màu, hình phức hợp (điện thoại + QR, cọc tiền, robot có nhãn, đồ thị có mũi tên màu...). Icon quá nhỏ trong ảnh gốc (dưới khoảng 30 điểm ảnh) thì đừng bóc vì phóng lên sẽ nhòe; thay bằng vector gần nhất hoặc bỏ, và báo lại.

## Bước 4 — Bóc hình từ ảnh (khi phải bóc)

Dùng Pillow qua venv vault `"/Users/nguyenquan/Projects/AI Brain/QN OS/.venv/bin/python3"`:

1. Mở ảnh, in kích thước. Ước lượng hộp cắt (x0, y0, x1, y1) theo tỷ lệ bố cục.
2. Cắt tất cả vùng, ghép **contact sheet** có nhãn tên, Read contact sheet để soi bằng mắt, tinh chỉnh hộp cắt các mảnh dính chữ hoặc bị cụt.
3. **Lấy mã màu nền** ngay tại ảnh gốc (`im.getpixel`) cho từng vùng (thẻ, dải màu) và tô shape trên slide đúng màu đó để mảnh ghép không lộ viền.
4. Lưu PNG vào thư mục trong project cạnh script build (ví dụ `pptx-src/img-<slug>/`), KHÔNG để ở scratchpad vì scratchpad bị dọn.
5. Khi `addImage`, đặt w/h theo đúng tỷ lệ pixel của mảnh cắt (tính sẵn aspect từ Python, ghi cứng vào script) để không méo hình.

## Bước 5 — Dựng layout trong script build

- Khổ 13.33 × 7.5 inch, font Arial. Áp mục "Hệ đỏ Viettel cho deck báo cáo TGĐ" ở đầu skill này cho màu trong ảnh. Chỉ giữ màu gốc của ảnh khi Giám đốc đòi giống hệt cả màu.
- **Khổ deck đích quyết định bố cục, không phóng tỉ lệ từ khổ khác.** Mỗi deck một hệ tọa độ (13,33 × 7,5 hoặc 20 × 11,25 inch): dựng slide theo tọa độ gốc của khổ đích. Nhân toàn bộ tọa độ và cỡ chữ của một slide khổ nhỏ bằng một hệ số cho ra chữ nhỏ và ô thừa trắng, vì khuôn tiêu đề của deck đích đã chiếm phần trên.
- **Cỡ chữ lấy từ ảnh mẫu, không chốt số pt trong luật.** Đo trên ảnh: chiều cao chữ thân, chữ ô, tiêu đề so với chiều cao slide trong ảnh; nhân với chiều cao khổ đích để ra cỡ chữ cho từng tầng, giữ đúng tỷ lệ giữa các tầng như ảnh. Cỡ đúng là cỡ làm bố cục vừa khít như ảnh.
- **Lấp đầy ô như ảnh.** Mỗi ô chỉ cao bằng nội dung bên trong cộng lề như trong ảnh; vùng trống còn lại chia cho ô có nhiều chữ nhất hoặc cho cỡ chữ, không để trống dưới đáy ô.
- Bẫy pptxgenjs đã gặp: shape tam giác là `ISOSCELES_TRIANGLE` (không có `TRIANGLE`); mũi tên khối là `RIGHT_ARROW`; LINE không nhận w/h âm, vẽ chéo đi lên thì dùng `y: Math.min`, `h: Math.abs`, `flipV: true`; SVG nhúng qua `addImage({path})`.

## Bước 6 — Build và kiểm máy

- Build: `NODE_PATH="<scratchpad>/pptx-mau/node_modules" node pptx-src/build-deck.js "<tên file>.pptx"`. Lỗi `Cannot find module 'pptxgenjs'` nghĩa là scratchpad bị dọn, chạy `npm install pptxgenjs` trong thư mục đó rồi build lại.
- **Render rồi đặt cạnh ảnh mẫu trước khi báo xong**: xuất PDF bằng Keynote qua osascript (PowerPoint MCP báo thành công nhưng không ghi file), `pdftoppm -f N -l N -png -r 80` lấy đúng trang, đọc ảnh và so với ảnh mẫu. Ô nào trắng nhiều hơn ảnh thì tăng chữ hoặc co ô; chữ nào tràn hay chạm ô kề thì giảm chữ hoặc nới ô; lặp tới khi vùng trắng và cỡ chữ tương đương ảnh. Keynote không vẽ icon SVG, nên deck dùng icon SVG kiểm icon bằng PowerPoint; deck dùng icon PNG thì Keynote đủ.
- Kiểm bằng python-pptx (venv vault): đúng số slide, đủ số ảnh nhúng trên slide mới, và **quét tràn khổ**: mọi shape phải có mép phải ≤ 13.34 và mép dưới ≤ 7.51 inch.

## Bước 7 — Giao và báo cáo

- Gửi file bằng SendUserFile.
- Báo cáo phải nêu: vị trí slide trong deck, các điểm làm **khác ảnh** (lỗi chính tả đã sửa, icon thay bằng vector nào, phần chủ động không bóc), kết quả kiểm máy.
- KHÔNG commit. Chỉ commit khi Giám đốc ra lệnh, message tiếng Việt không dấu kèm trailer chuẩn.
