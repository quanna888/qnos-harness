---
name: write-job-post
description: Viết tin tuyển dụng (JD) cho một vị trí của TTCN — theo khuôn tin thật đang đăng trên thị trường Việt Nam, không theo khuôn kế hoạch tuyển nội bộ. Dùng khi user nói "viết JD", "viết tin tuyển dụng", "mô tả công việc cho vị trí", "đăng tuyển vị trí", hoặc chê một bản JD sai format.
vong_nghien_cuu: co
nap_bat_buoc:
  - "references/mau-tin-tuyen-2026.md (bộ mẫu tin thật + khuôn rút ra)"
gates: []
techniques: [e-cf-competences, behavioural-anchors]
inputs:
  - "dữ kiện vị trí do Giám đốc chốt ở bước chốt dữ kiện"
  - "tin tuyển thị trường cùng vai — vòng nghiên cứu kéo về trong lượt"
---

# Viết tin tuyển dụng — chốt dữ kiện → đối chiếu thị trường → viết theo khuôn → soát

Skill này đóng khuôn loại việc viết tin tuyển dụng. Nội dung chính của nó là một ranh giới hay bị vi phạm: **tin tuyển là văn bản đăng cho ứng viên đọc, khác hoàn toàn kế hoạch tuyển dụng là văn bản cho hội đồng tuyển dùng.** Trộn hai thứ vào một file là lỗi thường gặp nhất, và người đọc nhận ra ngay vì tin tuyển hiện ra không giống bất cứ tin nào họ từng thấy.

Bản MÁY-SINH từ qnos-harness (`skills/write-job-post/SKILL.md`). Sửa ở đó rồi `make release`.

## Ranh giới: cái gì thuộc tin tuyển, cái gì thuộc kế hoạch tuyển

| Thuộc TIN TUYỂN (đăng ra ngoài) | Thuộc KẾ HOẠCH TUYỂN (giữ trong nhà) |
|---|---|
| Nhóm trách nhiệm thường xuyên của vị trí | Mốc kết quả 30 / 60 / 90 ngày kèm cột nghiệm thu |
| Yêu cầu trình độ, kinh nghiệm, kiến thức, năng lực | Bài đánh giá ứng viên và thang chấm |
| Mục ưu tiên | Danh sách dấu hiệu loại hồ sơ, cờ đỏ khi phỏng vấn |
| Quyền lợi, thu nhập, phúc lợi | Mục "không yêu cầu" và lý do cắt yêu cầu |
| Địa điểm, cấp bậc, hạn nộp, cách nộp hồ sơ | Việc lãnh đạo phải làm song song để tin tuyển có hiệu lực |
| | Bảng đối chiếu chức danh và mức lương của đối thủ |

Khi user đưa một việc gồm cả hai phần: viết HAI văn bản, nói rõ văn bản nào đăng, văn bản nào nội bộ. Không gộp.

## Khuôn tin tuyển — bảy mục, đúng thứ tự này

Khuôn rút từ tin thật đang đăng của các tập đoàn Việt Nam và khu vực (mẫu nguyên văn ở `references/mau-tin-tuyen-2026.md`):

1. **Tên vị trí** — tiếng Việt trước, tên tiếng Anh trong ngoặc nếu vai này thị trường gọi bằng tiếng Anh. Kèm mã tin nếu tổ chức có hệ mã.
2. **Khối thông tin hành chính** — mức lương, kinh nghiệm yêu cầu, cấp bậc, hình thức làm việc, địa điểm, hạn nộp. Đặt thành khối ngắn, không viết thành đoạn văn.
3. **Phúc lợi** — liệt kê ngắn, mỗi mục vài từ.
4. **Mô tả công việc** — chia tối đa BỐN nhóm trách nhiệm, mỗi nhóm một tiêu đề đánh số, dưới đó là các dòng nhiệm vụ. Có thể mở bằng một đoạn hai tới ba câu nói vị trí này chịu trách nhiệm gì tổng thể.
5. **Yêu cầu công việc** — chia bốn mục con: Trình độ · Kinh nghiệm · Kiến thức bổ trợ · Năng lực. Mục ưu tiên đặt cuối.
6. **Quyền lợi ứng viên** — con số cụ thể, tên đối tác cụ thể, quy mô cụ thể. Câu chung chung không có sức hút.
7. **Cách nộp hồ sơ** — đúng kênh chính thức của tổ chức.

## Cách viết một dòng nhiệm vụ

Khuôn: **động từ + đối tượng + tiêu chuẩn hoặc mục đích.**

Đúng: "Thiết kế và quản trị kiến trúc tổng thể cho nền tảng AI, đảm bảo tính mở rộng, bảo mật, khả năng tích hợp và tối ưu chi phí vận hành."

Sai, vì liệt kê cấu phần thay vì nói việc: "Định tuyến mô hình, sổ đăng ký skill, hộp cát chạy mã, nhật ký bất biến." Đây là văn của bảng năng lực nội bộ, không phải văn tin tuyển. Ứng viên đọc dòng đó không biết mình sẽ làm gì với nó.

Sai, vì gắn mốc thời gian: "Tuần 3 tới tuần 8: đưa việc cấp hạn mức thành cơ chế." Mốc thuộc kế hoạch tuyển.

## Không đưa số liệu và hiện trạng nội bộ vào tin tuyển

Tin tuyển là văn bản công khai, người ngoài đọc được, gồm cả đối thủ và khách hàng. Bốn loại thông tin sau thuộc tài liệu nội bộ, không thuộc tin tuyển:

| Loại thông tin | Ví dụ viết sai | Cách viết đúng trong tin |
|---|---|---|
| Quy mô nhân sự | "để đội ngũ 120 kỹ sư sản xuất phần mềm bằng agent" | "phục vụ toàn bộ đội ngũ phát triển của Trung tâm" |
| Hiện trạng còn yếu | "hiện chưa có lớp kiểm soát và chấm chất lượng" | phát biểu thành phạm vi công việc: "xây dựng lớp kiểm soát và chấm chất lượng" |
| Tên khách hàng cụ thể | tên riêng của một ngân hàng đang là khách | gọi theo phân khúc: "ngân hàng, ví điện tử, công ty tài chính tiêu dùng" |
| Ngân sách, doanh thu, chi phí nội bộ | mức chi công cụ, quỹ lương, doanh thu từng mảng | bỏ hẳn |

Ngoại lệ một chiều: con số thu nhập và con số quy mô đầu tư đã được duyệt công bố thì đưa vào mục Quyền lợi, vì đó là thứ kéo ứng viên nộp hồ sơ.

## Bước 1 — CHỐT DỮ KIỆN, không tự bịa

Bốn dữ kiện chỉ user quyết được, thiếu cái nào thì hỏi trước khi viết (một câu một lượt, option đánh số, luôn mời tự gõ):

1. Chức danh và cấp bậc theo hệ chức danh của tổ chức.
2. Dải thu nhập được phép công bố.
3. Vị trí này báo cáo cho ai, và có quyền quyết cái gì.
4. Số lượng tuyển.

Hai ô hành chính KHÔNG hỏi user vì bộ phận nhân sự điền theo quy trình của họ: hạn nộp hồ sơ và kênh nộp hồ sơ. Để trống hai ô đó kèm ghi chú "bộ phận nhân sự điền theo quy trình", đừng chặn việc giao bản tin vì thiếu chúng.

## Bước 2 — ĐỐI CHIẾU THỊ TRƯỜNG (vòng nghiên cứu bắt buộc)

Trước khi viết, quét tối thiểu **ba tin đang tuyển cùng vai, đăng trong vòng ba tháng**, trong đó ít nhất một tin của tổ chức Việt Nam cùng ngành. Ghi lại: tên tổ chức · chức danh nguyên văn · cấp bậc · số năm kinh nghiệm · mức lương công bố · nguồn.

Nguồn hay có tin: careerviet.vn · vietnamworks.com · topdev.vn · saramin.vn · trang tuyển dụng riêng của tổ chức. Bộ mẫu đã gom sẵn ở `references/mau-tin-tuyen-2026.md`; nếu bộ mẫu cũ hơn ba tháng thì quét mới, không dùng lại số cũ.

Ba điều bảng đối chiếu này quyết định: chức danh đặt thế nào cho hồ sơ đúng bậc chịu nộp · số năm kinh nghiệm đòi bao nhiêu là đúng thị trường · dải thu nhập của mình đứng đâu so với đối thủ.

Cảnh báo một bẫy đã gặp: trong cùng một tập đoàn, vai làm nền tảng AI có thể đang được đăng ở bậc nhân viên với hai năm kinh nghiệm. Dùng lại chức danh đó cho một vai chuyên gia sẽ hút đúng lớp ứng viên hai năm.

## Bước 3 — VIẾT

Viết theo bảy mục ở trên. Ngôn ngữ theo giao thức chung của vault: câu ngắn, không dấu gạch ngang dài trong thân câu, thuật ngữ tiếng Anh giữ nguyên khi thị trường dùng tiếng Anh (Kubernetes, MLOps, RAG) nhưng khái niệm thì gọi bằng tiếng Việt kèm tên gốc trong ngoặc lần đầu.

Tin tuyển được phép dày đặc thuật ngữ công nghệ, đó là tín hiệu để ứng viên tự lọc. Đây là ngoại lệ có chủ đích so với luật giải nghĩa mọi thuật ngữ áp cho tài liệu nội bộ.

## Bước 4 — SOÁT, sáu phép thử

1. Có dòng nào gắn mốc thời gian, thang chấm, hoặc dấu hiệu loại hồ sơ không? Có thì cắt sang kế hoạch tuyển.
2. Mỗi dòng nhiệm vụ có đủ động từ, đối tượng, và tiêu chuẩn không?
3. Số nhóm trách nhiệm có vượt bốn không?
4. Mục Quyền lợi có ít nhất một con số hoặc một tên riêng cụ thể không?
5. Chức danh và số năm kinh nghiệm có khớp bảng đối chiếu thị trường ở bước 2 không?
6. Đọc riêng phần Yêu cầu: một người ngoài có tự chấm được mình đạt hay không đạt không? Yêu cầu không tự chấm được là yêu cầu vô nghĩa.
7. Có con số hoặc hiện trạng nội bộ nào lọt vào không (quy mô nhân sự, hệ thống còn thiếu, tên khách hàng, ngân sách)? Trừ con số thu nhập đã duyệt công bố, còn lại cắt hết.

## Xong khi

Tin tuyển đủ bảy mục · zero dòng thuộc kế hoạch tuyển lẫn vào · bảng đối chiếu tối thiểu ba tin thị trường có nguồn · nếu việc gốc có phần nội bộ thì phần đó nằm ở văn bản riêng.

## Chỗ lưu kết quả

Tin tuyển là văn bản đăng ra ngoài, không phải artifact tri thức của vault, nên **mặc định trả trong phiên để chuyển cho nhân sự đăng**. Vault hiện chưa có giá trị `loai:` nào cho loại văn bản này trong chuẩn viết file `(C)`, nên đừng tự gán một `loai` sai để lách hàng rào lint. Muốn lưu thành file `(C)` trong project sở hữu việc tuyển thì phải xin Giám đốc bổ sung một giá trị `loai` mới cho chuẩn văn bản trước.
