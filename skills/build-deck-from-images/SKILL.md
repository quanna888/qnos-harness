---
name: build-deck-from-images
description: Tái tạo slide/sơ đồ từ một ảnh (screenshot, infographic, sơ đồ kiến trúc) thành slide PPTX editable — chữ thành text box, khung/pill thành shape, hình minh họa cắt rời từng ảnh đặt đúng tọa độ gốc. Dùng khi user gửi ảnh và muốn thêm/dựng slide editable trong một deck PowerPoint. Trigger "chuyển ảnh thành slide", "tạo slide giống ảnh", "bóc tách ảnh thành pptx editable".
type: workflow
status: ready
version: 0.1.1
inputs:
  - "ảnh gốc user gửi, hoặc link Canva để script chụp"
  - "deck PPTX đích nếu chèn vào deck có sẵn"
nap_bat_buoc:
  - "scripts/pptx_kit.py trong skill (bộ đồ nghề lưới tọa độ · cắt hình · dựng shape và text box)"
---

# build-deck-from-images — Ảnh sang slide PPTX editable

Quy trình 6 bước tái tạo một slide dày đặc (sơ đồ kiến trúc, infographic nhiều tầng) từ ảnh thành slide PowerPoint native: người nhận sửa được từng chữ, kéo được từng icon.

## Bộ đồ nghề trong skill

| Đường dẫn | Dùng để làm gì |
|---|---|
| `scripts/pptx_kit.py` | Bộ đồ nghề chính: lưới tọa độ, cắt hình, đo màu, dựng shape và text box, nghiệm thu (PIL + python-pptx, không cần LibreOffice). Thêm thư mục này vào `sys.path` rồi `import pptx_kit`. |
| `scripts/capture_canva.js` | Chụp từng slide của một deck Canva thành PNG bằng Playwright, khi nguồn là link Canva chứ không phải ảnh user gửi. |
| `scripts/crop_slides.py` | Cắt viền loạt ảnh vừa chụp thành ảnh nguồn sạch, đo hộp cắt một lần rồi áp cho cả loạt. |
| `templates/multi-slide-deck/` | Khung dựng deck NHIỀU slide, chép cả thư mục ra chỗ làm việc rồi sửa. Xem mục "Dựng deck nhiều slide" ở cuối. |

## Nguyên tắc phân vai đối tượng

| Trong ảnh | Trên slide | Cách làm |
|---|---|---|
| Chữ (nhãn, tiêu đề, mô tả) | Text box editable | Gõ lại, không bao giờ để chữ nằm trong ảnh |
| Khung, panel, pill, card, đường kẻ, mũi tên | Shape native | `rect` / `pill` / connector, màu lấy bằng `mode_color` |
| Icon, hình minh họa (mockup, ảnh sản phẩm) | Ảnh PNG cắt rời | Mỗi hình một file, đặt đúng tọa độ gốc |

## Sáu bước

### Bước 1 — Cứu nguồn ngay lập tức

Copy ảnh user gửi từ image-cache vào scratchpad TRƯỚC KHI làm gì khác. Cache ảnh (`~/.claude/image-cache/...`) bị dọn giữa các lượt — mất nguồn là mất khả năng cắt lại.

Nếu lỡ mất nguồn mà còn bản đã phủ lưới tự vẽ: gỡ lưới được (mình biết chính xác vị trí + màu đường kẻ — thay dải đường bằng cột/hàng sạch kế bên).

### Bước 2 — Calibrate bằng lưới tọa độ

`grid_overlay(src, out)` phủ lưới pixel có nhãn, đọc bằng mắt để đo panel / hàng / cột. Vùng nhỏ khó đọc thì zoom cục bộ với lưới bước 10–25 px. Mọi tọa độ trong script dùng HỆ PIXEL ẢNH GỐC — `SlideKit` lo quy đổi.

### Bước 3 — Bóc hình minh họa

Bốn ca, chọn đúng cách:

1. **Icon màu trên nền trắng** (đa số): `crop_batch` với predicate màu (`pred_red` cho brand đỏ). Cửa sổ dò đặt RỘNG thoải mái — chữ đen và mép card xám bị predicate bỏ qua, chỉ pixel màu brand được nhận. Thấy `CLIPPED` trong output = hình lớn hơn cửa sổ, nới cửa sổ chạy lại; không được bỏ qua.
2. **Hình sáng màu / trắng** (loa trắng, sóng nhạt): dò tự động bỏ sót vì lẫn nền — đo tay, đưa vào tham số `manual`.
3. **Icon nằm trên pill/nền màu**: crop xong gọi `make_transparent` — nền tính bằng MODE màu của crop (trung bình 4 góc cho màu pha, xóa hụt). Icon trong suốt đặt lên shape là liền mạch tuyệt đối.
4. **Ảnh phức tạp** (mockup điện thoại, laptop): dùng `pred_nonwhite`, khung bao trọn cả bóng đổ.

**Bắt buộc:** ghép `contact_sheet` và NHÌN từng crop trước khi dựng. Crop cụt góc / dính chữ hàng xóm phát hiện ở đây rẻ hơn nhiều so với phát hiện trên slide.

### Bước 4 — Lấy màu shape từ ảnh

`mode_color(src, vùng)` — màu phổ biến nhất của cả vùng. CẤM lấy màu 1 pixel: một pixel dễ trúng chữ, icon, anti-alias (đã từng cho pill trắng và pill đỏ sẫm sai hoàn toàn). Vùng lẫn nhiều màu thì thêm predicate (vd `pred_red` cho pill đỏ giữa nền trắng).

### Bước 5 — Dựng slide

```python
from pptx import Presentation
from pptx_kit import SlideKit, drop_last_slide

prs = Presentation(DECK)
# rebuild idempotent: đã có bản cũ của slide này ở cuối deck thì gỡ trước
# (đếm slide hoặc đánh dấu để nhận biết)
kit = SlideKit(prs, src_size=(W, H), asset_dir=ASSETS)
kit.rect(...); kit.pill(...); kit.text(...)   # shape + chữ trước
kit.pics(boxes)                                # icon đặt sau cùng, đúng tọa độ dò được
prs.save(OUT)
```

- `SlideKit` tự thêm **nền trắng phủ kín slide** — template deck thường có đồ họa trang trí (watermark, hình chìm) sẽ lộ ra sau shape nếu không che.
- Text box mặc định `auto_size NONE` — không cho box tự phình cao (nguồn chồng-chữ ảo khi QA).
- **Icon đặt đúng tọa độ khung dò được** (`kit.pics(boxes)`) — không tự tính tâm/căn giữa lại; mọi lần "ước lượng lại vị trí" đều từng gây lệch.
- Chữ đặt theo tọa độ chữ trong ảnh gốc; nếu icon dò được lấn sang phải hơn dự kiến, dời text theo (text bắt đầu sau mép phải icon + đệm).

### Bước 6 — Nghiệm thu vòng lặp, rồi mới ghi file đích

1. `quicklook(OUT, scratch_dir)` → PNG; **so mắt với ảnh gốc** từng vùng. QuickLook chỉ chụp slide đầu nên hàm tự đưa slide mới lên đầu bản preview — GIỮ template deck thật (preview bằng template trắng từng che mất lỗi đồ họa nền).
2. `text_overlaps(OUT, idx)` → QA chồng chữ; mảnh giao dưới 0.05 inch là bounding-box vô hình, tự cân nhắc.
3. Sửa → build lại → render lại, đến khi khớp. Sửa tọa độ trong script chứ không sửa file pptx.
4. Ghi vào deck đích: backup bản gốc một lần (`.bak`), rồi copy đè.

**Kiểm file khóa trước khi báo xong:** `lockfile_of(deck)` — file `~$...` tồn tại nghĩa là PowerPoint ĐANG MỞ deck; user bấm lưu bản đang mở là mất slide vừa ghi. Báo user đóng-không-lưu rồi mở lại.

## Bẫy đã trả giá (đừng lặp)

| Bẫy | Hậu quả đã gặp | Phòng |
|---|---|---|
| Không copy ảnh nguồn ngay | Cache bị dọn, phải tái tạo nguồn từ ảnh lưới | Bước 1 làm ĐẦU TIÊN |
| Lấy màu 1 pixel | Pill trắng (trúng chữ), pill đỏ sẫm (trúng icon) | `mode_color` cả vùng |
| Cửa sổ dò hẹp | Icon cụt nửa (điện thoại NFC, Smart OTP) | Cửa sổ rộng + soi cờ CLIPPED |
| Crop dính mép card | Vệt xám dọc cạnh icon trên slide | Predicate màu brand, bỏ xám |
| Trung bình 4 góc làm màu nền | Nền pha không xóa được, icon còn mảng đỏ | MODE màu của crop |
| Preview bằng template trắng | Đồ họa template thật lộ ra trong PowerPoint mà preview sạch | Preview từ chính deck |
| Quên nền trắng phủ slide | Hình trang trí template hiện xuyên sơ đồ | `SlideKit` tự che |
| Ghi file khi PowerPoint đang mở | User lưu bản cũ, mất slide mới | `lockfile_of` + báo user |
| Lấy mode màu phần tử MẢNH (thanh dọc, vạch kẻ) bằng dải đo ước lượng | Dải lệch vài px ra nền → mode ra trắng, thanh màu biến mất | Soi một hàng pixel ngang qua phần tử (`px[x,y]` từng bước) xác nhận vị trí thật rồi mới đặt box lấy mode |

## Dựng deck nhiều slide

Sáu bước trên là đường một slide một lượt. Deck từ khoảng mười slide trở lên thì dùng khung trong `templates/multi-slide-deck/`, đã chạy thật trên một deck 38 slide.

Cách chạy:

1. Chép cả thư mục `templates/multi-slide-deck/` ra thư mục làm việc, đặt ảnh nguồn vào `src/slide-NN.png`.
2. Sửa khối `CAU HINH` trong `common.py`: kích thước ảnh nguồn, tổng số slide, bảng màu brand đo từ ảnh, font.
3. Điền các chỗ `{...}` trong `BRIEF.md` rồi giao mỗi agent 3 đến 4 slide, mỗi slide là một module `slides/sNN.py` có đúng một hàm `build(kit)`.
4. `test_one.py` dựng và soi một slide để tự kiểm; `assemble.py` ghép cả deck và chạy quét chồng chữ.

Khung này chỉ lo phần chia việc và ghép; mọi luật dựng slide vẫn là sáu bước trên.

## Giới hạn

- Chỉ chạy trên macOS (render kiểm bằng `qlmanage`). Không có QuickLook thì vẫn build được nhưng mất vòng nghiệm thu bằng mắt.
- Ảnh nguồn cần đủ nét để icon cắt ra không vỡ (chiều rộng ảnh nên từ 1000 px).
- Chữ trong ảnh phải gõ lại — skill không OCR; đọc ảnh bằng mắt khi viết nội dung text box.
