"""Ca kiểm cho llmops/skill_corrections.py: tỷ lệ việc thật bị Giám đốc sửa, theo skill và theo tuần."""

from datetime import datetime, timezone

from llmops import skill_corrections as S

NOW = datetime(2026, 12, 17, 12, tzinfo=timezone.utc)


def _ep(day, skills, corrections):
    return {"started": f"2026-12-{day:02d}T03:00:00Z", "skills": skills, "n_corrections": corrections}


def test_dem_viec_va_viec_bi_sua_theo_skill_va_tuan():
    eps = [_ep(16, ["write-document"], 2), _ep(15, ["write-document", "build-deck"], 0),
           _ep(8, ["write-document"], 0), _ep(1, ["build-deck"], 1), _ep(16, [], 3)]
    rows = S.tally(eps, NOW, weeks=2)
    assert rows["write-document"] == [{"viec": 2, "bi_sua": 1}, {"viec": 1, "bi_sua": 0}]
    assert rows["build-deck"] == [{"viec": 1, "bi_sua": 0}, {"viec": 0, "bi_sua": 0}]
    assert S.NO_SKILL in rows and rows[S.NO_SKILL][0] == {"viec": 1, "bi_sua": 1}


def test_bang_markdown_xep_skill_nhieu_viec_truoc():
    eps = [_ep(16, ["a"], 1), _ep(16, ["b"], 0), _ep(15, ["b"], 0)]
    lines = S.table(S.tally(eps, NOW, weeks=2), weeks=2)
    assert lines[0].startswith("| Skill |") and lines[1].startswith("|---")
    assert lines[2].startswith("| b | 2 việc, 0 bị sửa")
    assert lines[3].startswith("| a | 1 việc, 1 bị sửa (100%)")


def test_dong_ngay_hong_bi_bo_qua():
    assert S.tally([{"started": "x", "skills": ["a"], "n_corrections": 1}], NOW, weeks=1) == {}


def _seg_ep(eid, skills, follows="", corrections=0, day=16):
    return {"id": eid, "started": f"2026-12-{day:02d}T03:00:00Z", "skills": skills,
            "n_corrections": corrections,
            "segments": [{"id": eid, "follows": follows, "started": f"2026-12-{day:02d}T03:00:00Z"}]}


def test_viec_tiep_noi_nhan_skill_san_pham_cua_viec_truoc():
    eps = [_seg_ep("s-1", ["write-document"]), _seg_ep("s-5", [], "s-1"), _seg_ep("s-9", [], "s-5", 2)]
    assert S.attribute(eps) == [["write-document"], ["write-document"], ["write-document"]]
    assert S.tally(eps, NOW, weeks=1)["write-document"] == [{"viec": 3, "bi_sua": 1}]


def test_skill_tro_giup_khong_truyen_nhung_chuoi_van_di_qua():
    eps = [_seg_ep("s-1", ["build-deck"]), _seg_ep("s-3", ["in-your-own-words"], "s-1"),
           _seg_ep("s-4", [], "s-3"), _seg_ep("t-1", ["explain-options"]), _seg_ep("t-2", [], "t-1")]
    assert S.attribute(eps) == [["build-deck"], ["build-deck", "in-your-own-words"], ["build-deck"],
                                ["explain-options"], []]


def test_ten_skill_rac_bi_bo_va_chuoi_vong_khong_treo():
    eps = [_seg_ep("a-1", ["$s", "<ten>", "([^"], "a-2"), _seg_ep("a-2", [], "a-1"),
           _seg_ep("b-1", ["$s", "write-document"])]
    assert S.attribute(eps) == [[], [], ["write-document"]]
    assert S.NO_SKILL in S.tally(eps, NOW, weeks=1)


def test_chuoi_dung_o_buoc_may_phan_khac_viec():
    eps = [_seg_ep("s-1", ["write-document"]), _seg_ep("s-5", [], "s-1"), _seg_ep("s-9", [], "s-5")]
    assert S.attribute(eps, same={"s-5": True, "s-9": False}) == [["write-document"], ["write-document"], []]
    assert S.attribute(eps, same={"s-5": False}) == [["write-document"], [], []]
    assert S.attribute(eps, same={}) == [["write-document"], ["write-document"], ["write-document"]]
