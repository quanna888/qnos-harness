# Khuôn lời dẫn thuyết trình — chưng từ hai script thật

Khuôn này rút từ hai script Giám đốc TTCN đã dùng: script báo cáo kế hoạch năm 2027 trước Ban Tổng Giám đốc (42 slide, ba phần) và script tham luận sơ kết quý III/2026 trước hội nghị toàn Tổng Công ty (17 slide, 15 đến 18 phút). Ví dụ trong file này đã thay số liệu nội bộ bằng chỗ trống, vì repo harness công khai; khi viết thật thì lấy số từ nguồn chữ và số của bài.

## 1. Cấu trúc cả file

Thứ tự từ trên xuống, cả hai mẫu đều theo:

1. **Bảng thông số** ở đầu: người nghe · thời lượng · hình thức ("kịch bản lời nói theo trình tự N slide") · xưng hô. Mẫu quý III có bảng này; mẫu kế hoạch năm không có và vì thế phải đoán xưng hô, nên khuôn bắt buộc có.
2. **Tiêu đề phần** viết hoa, đứng trước nhóm slide cùng phần: "PHẦN MỞ ĐẦU", "II. MỤC TIÊU VÀ GIẢI PHÁP 2027", "III. ĐỀ XUẤT". Phần trùng với trang ngăn phần của deck.
3. **Mỗi slide một khối**, số slide và tiêu đề lấy đúng từ deck. Slide nào không có lời (slide ảnh, slide bảng Giám đốc chỉ trỏ tay) vẫn có khối với một dòng "Không nói, chỉ trỏ bảng" để người đọc biết không sót.
4. **Khối kết** là slide cuối: tóm bằng một thông điệp, rồi câu đề nghị, rồi câu chào.

## 2. Giải phẫu một khối slide

```
**Slide 12 – AI trong phát triển phần mềm**

> **Câu chốt:** AI trong phát triển phần mềm đã đi từ thử nghiệm cá nhân thành phương thức làm việc chung có thể nhân rộng.

<Lời nói, 3 đến 6 đoạn ngắn. Đoạn đầu là chính câu chốt nói ra miệng.
Đoạn giữa là bằng chứng có số: "<số> dự án, <số> trung tâm, hơn <số> người dùng".
Đoạn cuối bắc sang slide sau: "Đây là bước đi để năm 2027 chuyển sang bài toán lớn hơn: ...">

*Chuyển ý:* Nếu phải tóm sự thay đổi đó trong một hình, thì đó là ...
```

Bốn phần của khối và lý do có:

| Phần | Lấy từ mẫu nào | Vì sao giữ |
|---|---|---|
| Dòng tiêu đề `**Slide N – Tên**` | Cả hai | Người đọc dò theo deck; tên phải trùng slide để khi deck đổi thứ tự còn tra được |
| Dòng `Câu chốt` | Mẫu quý III (ô "Thông điệp cần chốt") | Đây là thứ Giám đốc duyệt ở điểm dừng 1; mẫu kế hoạch năm không tách ra nên câu chốt lẫn trong thân, khó duyệt nhanh |
| Thân lời nói | Cả hai | Chính là thứ sẽ nói |
| Dòng `Chuyển ý` | Mẫu quý III, chỉ ở slide cần bắc cầu | Giúp không bị khựng khi bấm slide; slide liệt kê liền nhau không cần |

## 3. Mạch của một thân lời nói

Thân một slide đi theo đúng thứ tự: **câu chốt → bằng chứng → bài toán tiếp theo**. Ba cách mở câu chốt thấy trong hai mẫu:

- Nêu thẳng kết luận: "Với mảng thanh toán, hệ thống vẫn giữ được chất lượng khi quy mô tiếp tục tăng mạnh."
- Nêu chuyển dịch hai vế: "Nếu 2026 chủ yếu là kết nối đối tác, đưa sản phẩm lên nền tảng, thì 2027 chúng ta sẽ tiến lên một tầng cao hơn."
- Nêu vấn đề mới: "Sau khi nền tảng đã ổn định, chúng ta nhìn thấy một vấn đề mới."

Bằng chứng luôn có số kèm mốc so sánh: "xử lý hơn <số> giao dịch, tăng <số> phần trăm so với 2025". Số đứng một mình không có mốc thì người nghe không biết là nhiều hay ít.

Câu bắc sang slide sau thường mở bằng "Như vậy", "Vì vậy", "Đây là", "Nguyên tắc là". Slide lộ trình kết bằng một nguyên tắc in đậm: "chuẩn hóa nền trước, rồi mới đưa AI vào".

## 4. Giọng và xưng hô

- **Xưng hô theo người nghe.** Trước Ban Tổng Giám đốc nội bộ: "em" khi nói về ý riêng ("Em muốn nhấn mạnh hai nhóm đầu tư lớn"), "chúng ta" khi nói về việc chung, "TTCN" khi nói về đề xuất chính thức. Trước hội nghị đông người: "tôi" và "chúng tôi". Một bài chỉ một bộ xưng hô.
- **Liệt kê bằng số đếm nói được:** "Thứ nhất, thứ hai, và cuối cùng" hoặc "Một là, hai là, ba là". Không dùng ký hiệu gạch đầu dòng làm lời nói; gạch đầu dòng chỉ xuất hiện khi Giám đốc sẽ đọc từng dòng trên slide.
- **Giải nghĩa ngay sau khi nêu ý khó** bằng "Tức là", "Nghĩa là": "Tức là nếu chỉ tiếp tục tối ưu đội công nghệ, dư địa cải thiện không còn nhiều."
- **In đậm** hai thứ: câu chốt và con số. Đứng nói liếc xuống giấy là thấy ngay.
- **Thuật ngữ tiếng Anh** giữ khi người nghe đã quen (platform, lender, campaign, decision engine) và kèm nửa câu nghĩa ở lần đầu khi chưa chắc.

## 5. Công thức mở và kết

Mở bài, slide 1: chào đúng cấp ("Kính thưa Ban Tổng Giám đốc và các đồng chí" hoặc ba dòng kính thưa cho hội nghị), rồi một câu nói hôm nay báo cáo gì. Không kể lể bối cảnh ở slide 1; bối cảnh để slide 3 hoặc 4.

Slide mục lục: "Báo cáo gồm ba phần. Thứ nhất ... Thứ hai ... Và cuối cùng ...". Mỗi phần một câu.

Slide kết: một câu "Nếu phải chốt lại bằng một thông điệp" rồi thông điệp in đậm hai vế (năm cũ đã làm gì, năm mới phải chuyển thành gì), rồi câu đề nghị Ban Tổng Giám đốc cho ý kiến, rồi "Em xin hết" hoặc "TTCN xin trân trọng cảm ơn".

## 6. Độ dài và thời lượng

Số liệu đo từ hai mẫu, dùng để ước lượng chứ không phải chuẩn cứng:

| Đại lượng | Mẫu kế hoạch năm 2027 | Mẫu sơ kết quý III |
|---|---|---|
| Số từ một slide | ít nhất 24, trung vị 95, nhiều nhất 665 | khoảng 240 trung bình |
| Tổng số từ nói | khoảng 7.000 | khoảng 4.000 |
| Thời lượng khai | không khai | 15 đến 18 phút |

Hệ số ước thời lượng mặc định của `scripts/count_slide_words.py` là **250 từ một phút**, suy từ mẫu quý III (4.000 từ cho 16 phút). Giám đốc nói chậm hơn khi có hỏi đáp xen giữa, nên khi bài có phần thảo luận thì hạ xuống 200. Slide trên 400 từ là slide gánh nhiều ý; tách ý sang slide khác hoặc cắt, đừng để một slide nói ba phút.

## 7. Lỗi hay gặp, tự soát trước khi trình

- Đọc lại gạch đầu dòng trên slide thay vì nói nghĩa của nó.
- Hai slide liền nhau cùng mở bằng "Với <mảng>, ...". Đổi một trong hai sang dạng chuyển dịch hoặc dạng vấn đề.
- Số không có mốc so sánh, hoặc số không tra được về slide hay nguồn chữ và số.
- Câu dài phải lấy hơi hai lần, thường là câu có hai dấu chấm phẩy. Cắt thành hai câu.
- Ẩn dụ người nghe không hiểu ("nền và tự do", "bánh đà"). Nói thẳng cơ chế.
- Thuật ngữ tiếng Anh trần ở lần đầu khi người nghe có người ngoài ngành.
- Tên giải pháp chỉ là cụm danh từ, người nghe không biết việc gì thay đổi. Lần nhắc đầu viết "Tên: Nghĩa", trên slide và trong lời nói, ví dụ "Chuẩn hóa dữ liệu khách hàng: gom hồ sơ khách từ năm hệ về một kho và chốt một mã khách dùng chung". Các lần nhắc sau dùng Tên là đủ.
- Slide kết thiếu câu đề nghị cụ thể Ban Tổng Giám đốc quyết cái gì.
- Lời nói mang câu lịch sử của quá trình soạn ("như bản trước đã sửa"); người nghe không cần biết.
