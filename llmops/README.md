# llmops: vòng đánh giá việc và tự cải tiến của harness

Khối này trả lời một câu hỏi: việc Claude làm cho Giám đốc đạt hay hỏng, hỏng vì đâu, và bản sửa có tác dụng không. Đơn vị đánh giá là việc trọn vẹn, không phải từng lượt. File này là bản thiết kế của khối; sửa cách khối chạy thì sửa ở đây cùng lúc với mã.

## Vòng sáu bước

Khối đi theo vòng sáu bước của việc đánh giá và tự cải tiến một hệ AI: ghi log, chấm điểm, tìm nguyên nhân, viết bản sửa, test lại, release. Mỗi bước có một thành phần giữ.

| Bước | Thành phần | Làm gì | Kho ghi |
|---|---|---|---|
| Ghi log | `jobs.py` | Máy duy nhất đọc transcript. Ghi ba tầng: việc, yêu cầu, lượt | `traces/jobs.jsonl` |
| Ghi log | `step_judge.py` | Model rẻ đọc câu trả lời trước và câu kế tiếp: còn cùng việc không, có phải lời sửa không | `traces/step-judge.json` |
| Chấm điểm | `signals.py` | Gắn tín hiệu, cho mỗi việc một trong bốn kết luận | cùng `traces/jobs.jsonl`; sổ soát `traces/reviews.jsonl` |
| Chấm điểm | `error_groups.py` | Xếp loại việc; đưa mỗi lỗi đã xác nhận vào một nhóm lỗi | `traces/error-groups.json` |
| Tìm nguyên nhân | `diagnosis.py` | Chẩn đoán một nhóm lỗi bằng bảng mắt xích có ca đối chứng | cùng sổ nhóm lỗi |
| Viết bản sửa | `diagnosis.py`, `weekly_sheet.py` | Phiếu sửa một màn hình; Giám đốc chọn cách chữa ở trang phiếu tuần | cùng sổ nhóm lỗi; trang trong vault |
| Test lại, release | `fixes.py` | Theo dõi bản sửa trên việc thật sau phát hành, kết luận có điều kiện | `traces/fixes.jsonl` |

Chi tiết từng file sẽ sửa không nằm trong phiếu sửa. Sau khi Giám đốc chọn cách chữa, skill `improve-harness` lập bảng gỡ, nhập, giữ và trình duyệt.

## Khái niệm

| Thuật ngữ | Nghĩa | Ví dụ |
|---|---|---|
| Lượt | Từ một câu Giám đốc gõ tới khi Claude dừng lại chờ | Một câu lệnh và mọi lần gọi công cụ sau nó |
| Yêu cầu | Một câu giao việc cùng các lời đáp ngắn và tin gửi giữa lượt đi sau nó | "Viết báo cáo tháng", rồi "1", rồi "ok" |
| Việc | Mọi yêu cầu cùng làm ra một sản phẩm | Viết một văn bản, kể cả các lần sửa theo góp ý |
| Tín hiệu | Một dữ kiện trong hồ sơ việc gợi ý việc đạt hay hỏng | Câu Giám đốc gõ ngay sau câu trả lời |
| Kết luận của việc | Một trong bốn mức: hỏng đã xác nhận, nghi hỏng, đạt, chưa đủ tín hiệu | Việc có dấu `#sua` là hỏng đã xác nhận |
| Loại việc | Cặp hoạt động và sản phẩm của một việc, theo ba mặt ở điều 8 của `CLAUDE.md` | Tạo mới · file |
| Nhóm lỗi | Các lỗi cùng một kiểu, sửa được bằng một bản sửa | Báo kết quả thiếu ca cụ thể có số |
| Mắt xích | Một khâu việc đi qua, từ câu lệnh của Giám đốc tới lúc Giám đốc chấm; có tám mắt xích | Mắt xích 2: cửa vào chọn hoạt động |
| Thang chữa | Bốn bậc cách chữa, từ chắc tới lỏng: cấu trúc, máy kiểm, bài kiểm, lời dặn | Thêm một bước vào đồ thị skill là bậc cấu trúc |

## Luật của khối

1. **Một máy đọc transcript.** Mọi thành phần khác đọc `traces/jobs.jsonl`. Lý do: hai máy đọc cho hai con số lệch nhau.
2. **Việc cắt theo sản phẩm.** Máy mở việc mới ở yêu cầu đầu phiên, khi Claude khai việc mới trong danh sách việc, hoặc khi máy phán bước nối nói yêu cầu này khác việc. Phiên rẽ nhánh nối tiếp việc cuối của phiên mẹ. Lý do: câu sửa phải nằm cùng hồ sơ với sản phẩm bị sửa.
3. **Xác nhận rồi mới sửa.** Tín hiệu của người (dấu `#sua`, mục sổ bài học có mã phiên, lời bấm ở phiếu soát) hoặc của code (hai phép kiểm nói về việc Claude làm: chạm vùng cấm hoặc bảo mật, và ghi file khi chưa tra nguồn mà sau đó không ghi lại) cho "hỏng đã xác nhận". Vi phạm định dạng không tính: hook lúc ghi file đã bắt Claude tự sửa. Tín hiệu do AI chấm chỉ cho "nghi hỏng" và vào phiếu soát. AI chấm được tin khi đúng từ 80% ở hai phiếu soát liền nhau. Lý do: phiếu sửa sinh từ tín hiệu chưa xác nhận thì không ai quyết được.
4. **Nhóm lỗi lớn dần từ ca thật.** Hai lỗi là một nhóm khi bỏ tên file, con số, chủ đề đi thì cùng một câu mô tả đúng cho cả hai và một bản sửa chặn được cả hai. Ca chưa khớp nằm ở hàng chưa xếp nhóm cho tới khi Giám đốc duyệt mở nhóm mới, xếp vào nhóm có sẵn, hoặc bỏ; ca đã bỏ không quay lại. Nhóm đủ 3 ca mới sang tìm nguyên nhân.
5. **Chẩn đoán theo nhóm, có đối chứng.** Script dựng bảng mỗi dòng một việc, mỗi cột một mắt xích, gồm cả việc đạt cùng loại. Model trả lời ba câu: loại nguyên nhân (lỗi harness, giới hạn model, thay đổi bên ngoài), mắt xích sớm nhất khác nhau, bằng chứng mấy trên mấy ca. "Máy soát không bắt" chỉ là nguyên nhân khi đã có phép kiểm cho đúng lỗi đó. Kết luận là take của máy cho tới khi Giám đốc xác nhận.
6. **Hai nấc quyết, hàng chờ có trần.** Nấc một là phiếu soát dữ kiện. Nấc hai là phiếu sửa, chỉ viết cho nhóm đã xác nhận nguyên nhân, tối đa 3 phiếu chờ. Phiếu bị bác chỉ mở lại khi nhóm có thêm 3 ca.
7. **Giữ bản sửa có điều kiện.** Mỗi nhóm lỗi một bản sửa đang theo dõi. Khi đủ 10 việc cùng loại hoặc hết 14 ngày, bản sửa nhận kết luận: có tác dụng (nhóm lỗi đóng), không tác dụng (đề xuất gỡ, mở lại phiếu ở bậc chữa cao hơn), hoặc chưa đủ việc. Cổng trước phát hành là bộ đề máy; khối không chạy lại agent trên bài dựng sẵn.
8. **Ba nhịp.** Đêm máy chạy lặng, tuần Giám đốc quyết, còn lại chạy khi cần. Khối không viết báo cáo hằng ngày.

Các ngưỡng (7 ngày để coi việc là dừng, 20 cặp mỗi phiếu soát, 80%, 3 ca, 3 phiếu, 10 việc, 14 ngày) là số đề xuất, khai thành hằng số ở đầu từng file, chưa đo.

## Cơ chế: một việc đi qua khối

Ví dụ: Giám đốc giao viết một báo cáo, Claude viết, Giám đốc gõ "số ở mục hai sai", Claude sửa, Giám đốc bảo commit.

1. Đêm đó `jobs.py` đọc transcript và ghi một việc gồm hai yêu cầu. Lượt ghi file mang kết quả phép kiểm file của `turn_checks.py`. Việc mang mã commit của lần phát hành harness có hiệu lực lúc mở việc.
2. `step_judge.py` cho model rẻ đọc cặp "câu trả lời, câu kế tiếp". Nó ghi: cùng việc, là lời sửa, lỗi là "Claude báo một con số chưa kiểm".
3. `signals.py` thấy tín hiệu này do AI chấm nên kết luận việc là "nghi hỏng". Cặp đó vào phiếu soát của tuần.
4. Đầu tuần, ca đêm dựng trang phiếu tuần trong vault. Giám đốc bấm "đúng" ở cặp đó, bấm "Gom câu lệnh" và gửi câu lệnh vào chat. Câu lệnh mang mã lần dựng trang; trang đã dựng lại thì câu lệnh của trang cũ bị từ chối. Claude chạy `python3 -m llmops.weekly_sheet --apply "<câu lệnh>"`.
5. Đêm kế, việc thành "hỏng đã xác nhận". `error_groups.py` đưa ca vào nhóm lỗi khớp mô tả, hoặc vào hàng chưa xếp nhóm.
6. Khi nhóm đủ 3 ca, `diagnosis.py` dựng bảng mắt xích và cho model mạnh chẩn đoán. Giám đốc xác nhận nguyên nhân ở phiếu tuần kế. Tuần sau đó nhóm có phiếu sửa; Giám đốc chọn một cách chữa.
7. Claude sửa harness qua skill `improve-harness`, phát hành, rồi ghi bản sửa: `python3 -m llmops.fixes --add --group <mã nhóm> --rung "<bậc>" --what "<cách chữa>" --type "<loại việc>" --commit <mã>`.
8. `fixes.py` đếm mỗi đêm. Đủ việc cùng loại thì bản sửa có kết luận, hiện ở phiếu tuần.

## Nhịp chạy

| Nhịp | Việc máy làm | Giám đốc thấy gì | Gọi model |
|---|---|---|---|
| Mỗi đêm | Gom hồ sơ việc, gắn tín hiệu, xếp loại và nhóm lỗi, đếm tác dụng bản sửa | Một dòng lúc mở phiên, chỉ khi có cờ đỏ hoặc mục chờ | Model rẻ, tối đa 300 bước nối mới, 60 loại việc, 40 ca |
| Mỗi tuần | Chẩn đoán tối đa 3 nhóm, viết phiếu sửa trong trần, dựng trang phiếu tuần | Trang phiếu tuần | Model mạnh, chỉ ở nhịp này |
| Khi cần | `make tables`: bảng điểm skill, bảng điểm luật, điểm mù, sức khỏe ontology, thang đo trưởng thành | Kết quả ngay trong phiên | Không |

`night_shift.py` chạy lúc 02:17 qua launchd (`workflows/com.qnos.night-shift.plist`); hook `catch_up_night_shift.py` chạy bù lúc mở phiên và in dòng trạng thái. Dấu `traces/night-shift-marker.json` chống chạy trùng. `QNOS_NIGHT_LLM=0` tắt mọi lần gọi model. Cờ đỏ gồm ba loại: một bước của ca đêm hỏng, vi phạm vùng cấm hoặc bảo mật trong 24 giờ, tỉ lệ đạt của một loại việc tụt sau lần phát hành gần nhất.

## Thành phần làm việc khác, đặt trong cùng thư mục

| File | Việc |
|---|---|
| `turn_checks.py`, `rule_matcher.py`, `ignore_zone.py` | Phép kiểm file của một lượt; hook lint khi ghi file và hook tổng kiểm cuối phiên gọi trực tiếp |
| `learning_loop.py` | Kho lời dặn và cách chọn bài nạp vào phiên (`docs/learning-loop.md`) |
| `skill_scorecard.py`, `rule_scorecard.py`, `maturity_scale.py` | Ba bảng đo chạy khi cần, đọc lượt từ kho hồ sơ việc |
| `blind_spots.py`, `wikilink_adjacency.py`, `standard_ledger.py`, `ontology_health.py` | Dò sức khỏe vault |
| `review_scope.py`, `step_foundations.py`, `contract.py` | Phục vụ skill soát văn bản, hook nạp phép thử căn cứ, bài kiểm hợp đồng agent |
| `config.py` | Đường dẫn và hằng số chung |

## Nguyên tắc viết mã

- Python thuần thư viện chuẩn. Hàm chấm là hàm thuần, không sửa dữ liệu đầu vào, để bộ đề trong `evals/deterministic/` kiểm được.
- Mọi lần gọi model đi qua một hàm có thể thay bằng hàm giả trong bài kiểm, có trần số lần gọi và có bộ nhớ kết quả.
- Mọi sổ ghi qua file tạm rồi đổi tên. Bước có gọi model nạp lại sổ sau khi model trả lời rồi mới ghi, để lựa chọn Giám đốc ghi trong lúc đó không bị đè.
- Dữ liệu trong `traces/` là của máy này, không vào git. Trang phiếu tuần chứa câu thật của vault nên nằm trong vault, không nằm trong kho này.
