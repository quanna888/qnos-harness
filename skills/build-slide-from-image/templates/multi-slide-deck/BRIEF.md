# Brief cho agent dựng slide — deck {TÊN DECK} {N} slide

(Mẫu brief cho fan-out agent. Điều phối viên: điền các chỗ {...}, rồi giao mỗi agent
3–4 slide bằng một prompt "Đọc {WORK}/BRIEF.md rồi dựng slide NN, NN, NN".)

Bạn dựng lại MỘT SỐ slide (được giao trong prompt) từ ảnh chụp thành slide PPTX
editable, theo đúng chế độ python-pptx của skill build-slide-from-image.

## Đọc trước khi làm

1. `SKILL.md` của skill build-slide-from-image (thư mục cha của `scripts/`), mục "Chế độ python-pptx": quy trình 6 bước + bẫy đã trả giá.
2. `common.py` trong thư mục làm việc — hằng số màu, đường dẫn, hàm tiện ích.

Thư mục làm việc (WORK): `{WORK}`

## Nguyên liệu

- Ảnh nguồn slide N: `WORK/src/slide-NN.png` ({W}x{H} px, đã crop sạch, KHÔNG cần
  cứu nguồn nữa — ảnh đã nằm ngoài image-cache).
- Bộ đồ nghề: `scripts/pptx_kit.py` của skill (đường dẫn `KIT_DIR` trong `common.py`, đã có sẵn trên sys.path
  khi import `common`).

## Hợp đồng đầu ra (BẮT BUỘC đúng khuôn)

Cho mỗi slide N được giao:

1. Module `WORK/slides/sNN.py` (NN hai chữ số) chứa đúng một hàm public:
   ```python
   import common

   def build(kit):
       # kit là SlideKit đã gắn sẵn slide mới + nền trắng,
       # hệ tọa độ pixel ảnh gốc {W}x{H}
       ...
   ```
   - KHÔNG tạo Presentation, KHÔNG save file trong module — harness lo.
   - Màu dùng hằng của `common` khi khớp; màu khác lấy bằng `mode_color` từ ảnh.
   - Font: để mặc định của kit; tiêu đề bold. Cỡ chữ tự cân sao cho vừa khung khi render.
   - Chữ tiếng Việt gõ lại CHÍNH XÁC từng dấu từ ảnh (đọc ảnh bằng mắt, không OCR).
     Không emoji.
2. Icon/hình minh họa cắt rời vào `WORK/assets/sNN/` bằng `crop_batch` (predicate
   phù hợp), đặt lên slide bằng `kit.pics(boxes)` đúng tọa độ dò được. Khung/pill/
   đường kẻ thì dùng shape native (`kit.rect`/`kit.pill`), KHÔNG cắt ảnh cho thứ
   vẽ được bằng shape. Chữ tuyệt đối không nằm trong ảnh.
3. Nghiệm thu từng slide:
   ```bash
   cd WORK && python3 test_one.py NN
   ```
   → in đường dẫn PNG render. Dùng Read xem PNG đó, SO VỚI ảnh gốc từng vùng,
   sửa module, chạy lại. Lặp đến khi khớp bố cục + không sót nội dung, tối đa
   4 vòng mỗi slide. Dòng `OVERLAP:` phải xử lý (giao dưới 0.05 inch được phép
   bỏ qua có ghi chú).

## Quy trình gợi ý mỗi slide

1. Read ảnh nguồn để hiểu bố cục + chép nội dung chữ.
2. `grid_overlay(src, out)` khi cần đo tọa độ chính xác (ghi file lưới vào
   `WORK/build/qa-sNN/`).
3. Cắt hình minh họa (nếu có) — nhớ contact_sheet và xem bằng mắt trước khi dựng.
4. Viết module, test, so mắt, sửa.

## Báo cáo khi xong

Trả về cho điều phối viên (text thuần, không dump file):

- Danh sách slide đã xong, mỗi slide 1 dòng: nội dung chính + số vòng lặp + kết quả overlap.
- Slide nào KHÔNG đạt (còn lệch gì, vì sao dừng).
- Điểm bất thường trong ảnh nguồn (chữ mờ không đọc được, phần tử lạ).
