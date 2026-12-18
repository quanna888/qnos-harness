---
name: build-slide-from-image
description: Dựng slide PPTX sửa được giống một hoặc nhiều ảnh mẫu (screenshot, infographic, sơ đồ kiến trúc, ảnh chụp deck Canva). Deck có script build pptxgenjs thì thêm slide vào script; deck không có script build hoặc dựng lại cả deck từ loạt ảnh thì chạy chế độ python-pptx (chữ thành text box, khung thành shape, hình minh họa cắt rời đặt đúng tọa độ gốc). Dùng khi Giám đốc nói "tạo slide giống ảnh", "tạo slide giống hệt ảnh đính kèm", "dựng slide theo ảnh", "add slide vào file pptx", "chuyển ảnh thành slide", "bóc tách ảnh thành pptx editable", "dựng lại deck Canva thành pptx". Ưu tiên icon vector có sẵn; chỉ bóc ảnh khi không có vector tương đương.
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

## Chế độ python-pptx: slide dày đặc hoặc cả deck từ nhiều ảnh

Bảy bước ở trên dành cho deck đã có script build pptxgenjs. Chế độ này dành cho hai ca khác: tái tạo một slide dày đặc (sơ đồ kiến trúc, infographic nhiều tầng) vào một deck PowerPoint không có script build, và dựng lại cả một deck từ loạt ảnh (ảnh user gửi hoặc ảnh chụp từ link Canva). Chữ thành text box, khung và pill thành shape, hình minh họa cắt rời đặt đúng tọa độ gốc. Chế độ chạy sáu bước dưới đây bằng bộ đồ nghề python-pptx trong `scripts/`.

### Bộ đồ nghề trong skill

| Đường dẫn | Dùng để làm gì |
|---|---|
| `scripts/pptx_kit.py` | Bộ đồ nghề chính: lưới tọa độ, cắt hình, đo màu, dựng shape và text box, nghiệm thu (PIL + python-pptx, không cần LibreOffice). Thêm thư mục này vào `sys.path` rồi `import pptx_kit`. |
| `scripts/capture_canva.js` | Chụp từng slide của một deck Canva thành PNG bằng Playwright, khi nguồn là link Canva chứ không phải ảnh user gửi. |
| `scripts/crop_slides.py` | Cắt viền loạt ảnh vừa chụp thành ảnh nguồn sạch, đo hộp cắt một lần rồi áp cho cả loạt. |
| `templates/multi-slide-deck/` | Khung dựng deck NHIỀU slide, chép cả thư mục ra chỗ làm việc rồi sửa. Xem mục "Dựng deck nhiều slide" ở cuối. |

### Nguyên tắc phân vai đối tượng

| Trong ảnh | Trên slide | Cách làm |
|---|---|---|
| Chữ (nhãn, tiêu đề, mô tả) | Text box editable | Gõ lại, không bao giờ để chữ nằm trong ảnh |
| Khung, panel, pill, card, đường kẻ, mũi tên | Shape native | `rect` / `pill` / connector, màu lấy bằng `mode_color` |
| Icon, hình minh họa (mockup, ảnh sản phẩm) | Ảnh PNG cắt rời | Mỗi hình một file, đặt đúng tọa độ gốc |

### Sáu bước

#### Bước 1 — Cứu nguồn ngay lập tức

Copy ảnh user gửi từ image-cache vào scratchpad TRƯỚC KHI làm gì khác. Cache ảnh (`~/.claude/image-cache/...`) bị dọn giữa các lượt — mất nguồn là mất khả năng cắt lại.

Nếu lỡ mất nguồn mà còn bản đã phủ lưới tự vẽ: gỡ lưới được (mình biết chính xác vị trí + màu đường kẻ — thay dải đường bằng cột/hàng sạch kế bên).

#### Bước 2 — Calibrate bằng lưới tọa độ

`grid_overlay(src, out)` phủ lưới pixel có nhãn, đọc bằng mắt để đo panel / hàng / cột. Vùng nhỏ khó đọc thì zoom cục bộ với lưới bước 10–25 px. Mọi tọa độ trong script dùng HỆ PIXEL ẢNH GỐC — `SlideKit` lo quy đổi.

#### Bước 3 — Bóc hình minh họa

Bốn ca, chọn đúng cách:

1. **Icon màu trên nền trắng** (đa số): `crop_batch` với predicate màu (`pred_red` cho brand đỏ). Cửa sổ dò đặt RỘNG thoải mái — chữ đen và mép card xám bị predicate bỏ qua, chỉ pixel màu brand được nhận. Thấy `CLIPPED` trong output = hình lớn hơn cửa sổ, nới cửa sổ chạy lại; không được bỏ qua.
2. **Hình sáng màu / trắng** (loa trắng, sóng nhạt): dò tự động bỏ sót vì lẫn nền — đo tay, đưa vào tham số `manual`.
3. **Icon nằm trên pill/nền màu**: crop xong gọi `make_transparent` — nền tính bằng MODE màu của crop (trung bình 4 góc cho màu pha, xóa hụt). Icon trong suốt đặt lên shape là liền mạch tuyệt đối.
4. **Ảnh phức tạp** (mockup điện thoại, laptop): dùng `pred_nonwhite`, khung bao trọn cả bóng đổ.

**Bắt buộc:** ghép `contact_sheet` và NHÌN từng crop trước khi dựng. Crop cụt góc / dính chữ hàng xóm phát hiện ở đây rẻ hơn nhiều so với phát hiện trên slide.

#### Bước 4 — Lấy màu shape từ ảnh

`mode_color(src, vùng)` — màu phổ biến nhất của cả vùng. CẤM lấy màu 1 pixel: một pixel dễ trúng chữ, icon, anti-alias (đã từng cho pill trắng và pill đỏ sẫm sai hoàn toàn). Vùng lẫn nhiều màu thì thêm predicate (vd `pred_red` cho pill đỏ giữa nền trắng).

#### Bước 5 — Dựng slide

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

#### Bước 6 — Nghiệm thu vòng lặp, rồi mới ghi file đích

1. `quicklook(OUT, scratch_dir)` → PNG; **so mắt với ảnh gốc** từng vùng. QuickLook chỉ chụp slide đầu nên hàm tự đưa slide mới lên đầu bản preview — GIỮ template deck thật (preview bằng template trắng từng che mất lỗi đồ họa nền).
2. `text_overlaps(OUT, idx)` → QA chồng chữ; mảnh giao dưới 0.05 inch là bounding-box vô hình, tự cân nhắc.
3. Sửa → build lại → render lại, đến khi khớp. Sửa tọa độ trong script chứ không sửa file pptx.
4. Ghi vào deck đích: backup bản gốc một lần (`.bak`), rồi copy đè.

**Kiểm file khóa trước khi báo xong:** `lockfile_of(deck)` — file `~$...` tồn tại nghĩa là PowerPoint ĐANG MỞ deck; user bấm lưu bản đang mở là mất slide vừa ghi. Báo user đóng-không-lưu rồi mở lại.

### Bẫy đã trả giá (đừng lặp)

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

### Dựng deck nhiều slide

Sáu bước của chế độ này là đường một slide một lượt. Deck từ khoảng mười slide trở lên thì dùng khung trong `templates/multi-slide-deck/`, đã chạy thật trên một deck 38 slide.

Cách chạy:

1. Chép cả thư mục `templates/multi-slide-deck/` ra thư mục làm việc, đặt ảnh nguồn vào `src/slide-NN.png`.
2. Sửa khối `CAU HINH` trong `common.py`: kích thước ảnh nguồn, tổng số slide, bảng màu brand đo từ ảnh, font.
3. Điền các chỗ `{...}` trong `BRIEF.md` rồi giao mỗi agent 3 đến 4 slide, mỗi slide là một module `slides/sNN.py` có đúng một hàm `build(kit)`.
4. `test_one.py` dựng và soi một slide để tự kiểm; `assemble.py` ghép cả deck và chạy quét chồng chữ.

Khung này chỉ lo phần chia việc và ghép; mọi luật dựng slide vẫn là sáu bước của chế độ này.

### Giới hạn

- Chỉ chạy trên macOS (render kiểm bằng `qlmanage`). Không có QuickLook thì vẫn build được nhưng mất vòng nghiệm thu bằng mắt.
- Ảnh nguồn cần đủ nét để icon cắt ra không vỡ (chiều rộng ảnh nên từ 1000 px).
- Chữ trong ảnh phải gõ lại — skill không OCR; đọc ảnh bằng mắt khi viết nội dung text box.
