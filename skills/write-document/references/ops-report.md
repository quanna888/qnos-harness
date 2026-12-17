# Khuôn báo cáo vận hành

Gói khuôn `ops-report` của skill write-document: báo cáo kỳ và báo cáo tổng hợp số liệu từ nguồn đang sống. Số chỉ được kéo tươi từ nguồn trong cùng lượt; văn bản trỏ nguồn, không chép bảng số chết. Gói chưa đủ: khối bắt buộc, thể thức và bài học của loại sẽ rút từ ba báo cáo thật đã gửi.

## 1. Chạy loại này trong write-document

| Nút của write-document | Việc riêng của báo cáo vận hành |
|---|---|
| state-purpose | Đọc CLAUDE.md của project sở hữu báo cáo để biết nguồn dữ liệu sống (GSheet, dashboard, kho vết, bản xuất từ cơ sở dữ liệu) và script kéo số có sẵn. Kỳ thứ hai trở đi chạy chế độ recurring. |
| pull-live-data | Project có script kéo số thì dùng đúng script đó, không tự viết lại đường kéo dữ liệu. Mọi con số kéo trong cùng lượt; mỗi dòng evidence.json ghi link nguồn và giờ kéo. Số không kéo được thì dòng đó mang status waiting, owner là nguồn không truy cập được, và bài ghi ⟨chờ chốt⟩. |
| draft-document | Giao agent report-writer. Tạo mới thì chép template của vault `99 Templates/(C) Template — Báo cáo.md`, không viết tay từ đầu và không sửa template gốc. Bảng khai khuôn cột trước, đổ dữ liệu sau; mỗi khối số kèm dòng nguồn (link và thời điểm kéo); nhận định tách khỏi số. File để status nháp. |
| check-numbers | Số trong bài phải có dòng trong evidence.json; số lệch thì kéo lại từ nguồn, không sửa từ trí nhớ. |

## 2. Xong khi

Mọi số truy được về lệnh kéo trong lượt, mọi bảng có dòng nguồn, lint máy sạch, bản nháp chờ Giám đốc duyệt.
