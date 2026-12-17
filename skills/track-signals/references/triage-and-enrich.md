# Gộp cùng chủ đề, chấm tier, làm giàu

Đọc file này khi chạy ba nút merge-same-topic, triage và enrich. Ba nút này là phán đoán của model; phần tất định (đối chiếu id với state, tuổi item) đã nằm ở `scripts/carry_over.py`.

## Gộp cùng chủ đề trong một lần chạy (nút merge-same-topic)

1. Signal cùng chủ đề hoặc cùng thực thể (ví dụ email và jira cùng ticket PG-1234, hoặc meeting note và telegram cùng một quyết định) gộp thành một Signal, ghi rõ `[2 nguồn]`.
2. Cảnh báo lặp là xu hướng, không phải sự kiện mới: alert cùng chữ ký (cùng crash signature, hoặc cùng hệ thống cộng cùng loại) xuất hiện nhiều lần trong cửa sổ, hoặc đã có trong `carry_over` của `carry_over.py`, gộp một Signal và ghi tuổi: "trending từ {first_seen} (~N tuần), chưa thấy fix". Tuổi lấy từ `age_days`; đây là thứ biến "một cảnh báo" thành "vấn đề tồn đọng".
3. Signal nằm trong `seen_again_open` (đang treo) mà có cập nhật đáng kể (tier tăng, deadline mới) thì đưa lại như item mới, ghi rõ diễn biến; không có cập nhật thì chỉ nằm ở mục Carry-over.
4. Item trong `expired_now` đưa một lần cuối gắn nhãn "quá hạn theo dõi, xử lý hay bỏ?" rồi báo cho nút write-output đánh dấu expired. Đừng nuôi zombie list vô hạn. Item có `kept_past_age` = true là item Giám đốc đã quyết giữ (có `keep_reason` trong state): vẫn ở Carry-over kèm lý do giữ, không hỏi lại.

## Chấm tier đa trục, bám ontology (nút triage)

Đây là chỗ Claude hơn tool generic. Không chấm 0 đến 10 chung chung. Chấm theo các trục, tier là hệ quả. Mặc định drop mạnh tay: đa số tín hiệu phải rớt. Từ vựng bám `06 Ontology/`: đọc enum, không hardcode nhãn. Brief phải nói cùng ngôn ngữ với pipeline `monthly-report` (NV3 ở brief là NV3 ở dashboard).

Với mỗi Signal, xác định năm trục:

1. **Thread**, luồng nào. Hai nhóm:
   - Bound ontology: code `Initiative` (2027: nhiệm vụ trọng tâm NVTT-2027-n, nhiệm vụ thường xuyên NV-2027-n; 2026: NV1..., LV) đọc từ file danh mục `03 Projects/Quản lý TTCN/08 System/(C) Danh mục tham chiếu — Đơn vị & Nhiệm vụ.md` (binding `RefSource.OrgTaskCatalog` trong `06 Ontology/bindings.md`; object type chỉ giữ schema, giá trị không hardcode trong ontology). Dùng đúng code, đừng tự chế nhãn.
   - Concern (skill-local, chưa lên ontology vì chưa có consumer thứ hai): `Man-month nghiệm thu/thanh toán` · `Nhân sự` · `Spin-off/capability` · `Điều hành/Đảng/hành chính`. Concern nào sau này có consumer thứ hai dùng mới promote lên ontology, không trước.
   - Từ viết tắt nhiều nghĩa phân giải trước khi gán thread theo `06 Ontology/entity-names.md` mục "Cặp DỄ NHẦM". Điển hình: "MM" = man-month (nghiệm thu, hợp đồng, Jira, ±20%) khác Mobile Money (kinh doanh, thuê bao, doanh thu dịch vụ); gán nhầm sẽ kéo enrich nối sai project (đã xảy ra ở brief 2026-06-05). Không đủ ngữ cảnh thì nêu cả hai, đừng đoán.
   - `none` và không cần đích danh anh thì drop.
2. **Đơn vị liên quan**: normalize text thành code `Department` theo cột "Text nguồn nhận dạng" trong cùng file danh mục trên (NTTT/NTTC/NTUD/CNL/TTS/KTDV). Ví dụ group "Teamlead - Vay" là NTTC.
3. **Needs-you**: cần đích thân Giám đốc (ký, quyết, góp ý), hay giao được, hay chỉ cần biết.
4. **Urgency**: deadline cứng, đang phân rã theo thời gian, hay không.
5. **Risk (RAG)**: canonical ở `06 Ontology/value-types.md` mục `RAGStatus` (On Track · At Risk · Blocked · Done); synonym trong text nguồn map về canonical theo `06 Ontology/vocabulary.md` mục "Trạng thái RAG". Done khác On Track.

Tier là hàm của các trục:

| Tier | Điều kiện |
|---|---|
| `action_required` | Needs-you = đích thân và (Urgency = deadline cứng hoặc Risk = Blocked) |
| `decision_needed` | Needs-you = đích thân, chưa deadline cứng, cần anh chọn hướng hoặc duyệt |
| `fyi` | Có thread nhưng không cần tay anh (tiến độ NV, tín hiệu nhân sự, rủi ro chớm) |
| `skip` | thread = none và không needs-you (newsletter, cc xã giao, báo cáo auto) |

Mỗi Signal mang theo `{tier, thread, phong[], needs_you, urgency, rag, why}`. Drop mọi Signal dưới `triage_threshold` (mặc định: bỏ `skip`).

## Làm giàu hai chiều (nút enrich)

Chỉ với tier trong `enrich_only_tiers` (mặc định action_required và decision_needed). Tier `fyi` không enrich, giữ một dòng.

**Chiều nguồn** (kéo từ chính signal, để anh quyết mà không phải mở nguồn):
- email: full thread bằng `"<email.runner>" "<email.fetch_script>" --thread <thread_id>` (trả `messages[]` có body)
- jira: mô tả, comment mới nhất, estimate so với actual
- meeting: đoạn quyết định liên quan

**Chiều vault** (thứ không tool ngoài nào làm được): soi tín hiệu ngược vào kho chiến lược của Giám đốc. Với mỗi signal tier cao, quét:
- Project liên quan? `03 Projects/*/CLAUDE.md`, kéo prime directive và state (ví dụ man-month thì Thuê ngoài PTPM: 3 điều kiện, ±20%, in-plan so với off-plan).
- Chess Move đang chạy? `02 Chess Moves (Long-Term Planning)/`, tín hiệu này thúc đẩy hay đe dọa nước cờ nào.
- Lặp lại? grep brief và journal cũ (`01 Journals/`) theo thực thể (ticket key, chủ đề); "lần thứ N quý này" là pattern, không phải sự kiện lẻ.
- `GOALS.md`: nó dịch chuyển mục tiêu quý nào.
- Risk pattern của Giám đốc: đọc mục "My Strengths & Weaknesses" trong CLAUDE.md ở gốc vault (điểm yếu khai ở đó, không chép vào skill). Tín hiệu đang mồi đúng pattern đó thì gắn cờ cảnh báo.

Output mỗi signal kèm khối `Ngữ cảnh vault`: nối sự kiện rời rạc vào bức tranh chiến lược. Đây là khác biệt giữa "một email về man-month" và "lần trượt nghiệm thu man-month thứ 3 quý này, chạm prime directive ±20%, đừng sa vào redesign quy trình".
