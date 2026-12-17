"""Bộ đề cho cơ chế nạp phép thử căn cứ theo bước (llmops/step_foundations.py và
hook load_step_foundations.py).

Skill dạng đồ thị AIP gọi tên khóa căn cứ ngay trong mô tả bước. Khi skill ghi vết
xong một bước bằng skill_run_log.py, hook tìm các bước kế tiếp (bước có depends_on
chứa bước vừa xong) và in phép thử của các khóa được gọi tên ở đó, để phép thử hiện
ra đúng lúc và đúng chỗ ra quyết định.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops import step_foundations as S

SKILL = (
    "---\nname: thu\ntechniques: [five-whys, take-vs-fact, aip-skill-graph]\n---\n"
    "```yaml\npurpose: >\n  Đồ thị (khóa `aip-skill-graph`).\ntrigger_when:\n  - x\n"
    "steps:\n"
    "  - name: start-run\n    description: Mở vết.\n"
    "  - name: find-cause\n    description: >\n      Truy gốc (khóa `five-whys`).\n"
    "    depends_on: [start-run]\n"
    "  - name: label-claims\n    description: Gắn nhãn (khóa `take-vs-fact`).\n"
    "    depends_on: [start-run]\n"
    "  - name: write\n    description: Viết.\n    depends_on: [find-cause, label-claims]\n"
    "anti_patterns:\n  - nhắc five-whys ở đây không tính\n```\n"
)

KHO = (
    "| Khóa | Tên | Nguồn | Phép thử | Dùng khi nào | Trạng thái |\n|---|---|---|---|---|---|\n"
    "| `five-whys` | Truy nguyên nhân gốc | Ohno 1988 | \"Đã hỏi vì sao tới cơ chế chưa?\" | chẩn lỗi | nháp |\n"
    "| `take-vs-fact` | Fact và take | gbrain | \"Ý nào đứng không nhãn?\" | mọi trả lời | đã chốt |\n"
)


def test_doc_buoc_va_khoa_goi_ten_trong_buoc():
    steps = S.parse_steps(SKILL)
    assert [s.name for s in steps] == ["start-run", "find-cause", "label-claims", "write"]
    by = {s.name: s for s in steps}
    assert by["find-cause"].depends_on == ("start-run",)
    assert by["write"].depends_on == ("find-cause", "label-claims")
    keys = S.skill_keys(SKILL)
    assert S.keys_named(by["find-cause"], keys) == ["five-whys"]
    assert S.keys_named(by["write"], keys) == []


def test_buoc_ke_tiep_la_buoc_phu_thuoc_vao_buoc_vua_xong():
    steps = S.parse_steps(SKILL)
    assert [s.name for s in S.next_steps(steps, "start-run")] == ["find-cause", "label-claims"]
    assert [s.name for s in S.next_steps(steps, "write")] == []


def test_doc_phep_thu_tu_kho():
    kho = S.kho_tests(KHO)
    assert kho["five-whys"] == ("Truy nguyên nhân gốc", "Đã hỏi vì sao tới cơ chế chưa?", "nháp")


def test_ban_tin_liet_ke_phep_thu_theo_buoc():
    msg, delivered = S.render_for_done("thu", SKILL, "start-run", S.kho_tests(KHO))
    assert "find-cause" in msg and "Đã hỏi vì sao tới cơ chế chưa?" in msg
    assert "label-claims" in msg and "Ý nào đứng không nhãn?" in msg
    assert "dòng chứng" in msg
    assert delivered == [("find-cause", "five-whys"), ("label-claims", "take-vs-fact")]


def test_buoc_ke_khong_goi_ten_khoa_thi_khong_in_gi():
    msg, delivered = S.render_for_done("thu", SKILL, "find-cause", S.kho_tests(KHO))
    assert msg == "" and delivered == []


def test_khoa_khong_co_trong_kho_thi_bo_qua():
    msg, delivered = S.render_for_done("thu", SKILL, "start-run", {})
    assert msg == "" and delivered == []


def test_nhan_lenh_ghi_vet_buoc():
    cmd = 'python3 scripts/skill_run_log.py step --run 2026-ab --node find-cause --status ok'
    assert S.parse_log_command(cmd) == ("step", "2026-ab", "find-cause")
    cmd2 = 'python3 "x/scripts/skill_run_log.py" start --skill write-document'
    assert S.parse_log_command(cmd2) == ("start", "write-document", None)
    assert S.parse_log_command("ls -la") is None
    assert S.parse_log_command("python3 scripts/skill_run_log.py end --run r --status ok") is None


def test_tim_skill_cua_lan_chay(tmp_path):
    runs = tmp_path / "runs.jsonl"
    runs.write_text("\n".join(json.dumps(r) for r in [
        {"event": "start", "run_id": "r1", "skill": "write-document"},
        {"event": "step", "run_id": "r1", "node": "a"},
        {"event": "start", "run_id": "r2", "skill": "build-deck"},
    ]) + "\n", encoding="utf-8")
    assert S.skill_of_run("r2", runs) == "build-deck"
    assert S.skill_of_run("r9", runs) is None


def test_lenh_start_nap_phep_thu_cua_buoc_sau_buoc_dau():
    steps = S.parse_steps(SKILL)
    assert S.first_step(steps) == "start-run"


def test_skill_that_co_buoc_goi_ten_khoa_deu_doc_duoc():
    repo = Path(__file__).resolve().parents[2]
    text = (repo / "skills" / "write-document" / "SKILL.md").read_text(encoding="utf-8")
    steps = S.parse_steps(text)
    keys = S.skill_keys(text)
    named = {s.name: S.keys_named(s, keys) for s in steps if S.keys_named(s, keys)}
    assert named.get("check-voice") == ["humanizer-signs-of-ai"]
    assert all(s.depends_on or s.name == steps[0].name for s in steps)


def test_o_nguon_co_dau_gach_dung_van_lay_dung_phep_thu():
    kho = KHO + "| `swp` | Hoạch định | Ảnh A | ảnh B | \"Đủ người chưa?\" | lập kế hoạch | nháp |\n"
    assert S.kho_tests(kho)["swp"] == ("Hoạch định", "Đủ người chưa?", "nháp")


def test_buoc_hong_thi_khong_nap():
    cmd = "python3 scripts/skill_run_log.py step --run r --node a --status fail"
    assert S.parse_log_command(cmd) is None
