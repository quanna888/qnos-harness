"""Script của skill solve-problem: soát tờ phân tích vấn đề và dựng bản một trang cho người đọc."""
import copy
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "skills" / "solve-problem" / "scripts"))

import check_problem_sheet as c  # noqa: E402

TRIM = {"requirements": "Bỏ yêu cầu báo cáo tuần, không ai nhận là mình đặt", "delete": "Xóa bước duyệt thứ hai",
        "simplify": "Gộp hai biểu mẫu", "accelerate": "Không đổi", "automate": "Chưa tự động hóa"}

SHEET = {
    "problem": "Nghiệm thu một hạng mục mất sáu tuần.",
    "goal": "Hạng mục đạt chuẩn được nghiệm thu trong hai tuần.",
    "tool_assumed": "Thêm người vào tổ nghiệm thu",
    "beliefs": [
        {"id": "b1", "text": "Hồ sơ nghiệm thu gồm bốn biên bản", "status": "checked", "evidence": "Quy trình nghiệm thu, mục 3"},
        {"id": "b2", "text": "Phải duyệt qua hai cấp", "status": "inherited", "evidence": ""},
    ],
    "limits": [
        {"text": "Biên bản phải có chữ ký bên nhận", "origin": "Hợp đồng, điều 7", "set_by": "", "kind": "real"},
        {"text": "Họp nghiệm thu mỗi tháng một lần", "origin": "Lịch đã quen từ trước", "set_by": "", "kind": "inherited"},
    ],
    "options": [
        {"name": "Thêm người vào tổ nghiệm thu", "built_from": ["b1"], "in_use": True,
         "small_test": "Thử một hạng mục trong tháng tới", "trim": TRIM},
        {"name": "Nghiệm thu theo từng biên bản ngay khi xong", "built_from": ["b1"], "in_use": False,
         "small_test": "Thử với một hạng mục nhỏ", "trim": TRIM},
    ],
}


def _sheet(**changes) -> dict:
    return {**copy.deepcopy(SHEET), **changes}


def _co_loi(errors: list[str], doan: str) -> bool:
    return any(doan in e for e in errors)


def test_to_phan_tich_du_thi_khong_co_loi():
    assert c.check_sheet(SHEET) == []


def test_thieu_van_de_hoac_muc_tieu_thi_bao():
    errors = c.check_sheet(_sheet(problem=" ", goal=""))
    assert _co_loi(errors, "problem") and _co_loi(errors, "goal")


def test_muc_tieu_trung_cong_cu_dinh_dung_thi_bao():
    """Lỗi tài liệu nêu ở Section 07: ghi công cụ vào chỗ của kết quả cần đạt."""
    errors = c.check_sheet(_sheet(goal="Thêm người vào tổ nghiệm thu"))
    assert _co_loi(errors, "công cụ")


def test_dong_niem_tin_chua_danh_dau_thi_bao():
    beliefs = copy.deepcopy(SHEET["beliefs"])
    beliefs[1]["status"] = ""
    assert _co_loi(c.check_sheet(_sheet(beliefs=beliefs)), "b2")


def test_dong_da_kiem_ma_thieu_nguon_thi_bao():
    beliefs = copy.deepcopy(SHEET["beliefs"])
    beliefs[0]["evidence"] = "  "
    assert _co_loi(c.check_sheet(_sheet(beliefs=beliefs)), "nguồn")


def test_khong_tim_ra_dong_thua_huong_nao_thi_bao():
    beliefs = [copy.deepcopy(SHEET["beliefs"][0])]
    assert _co_loi(c.check_sheet(_sheet(beliefs=beliefs)), "thừa hưởng")


def test_ma_dong_niem_tin_trung_nhau_thi_bao():
    beliefs = copy.deepcopy(SHEET["beliefs"])
    beliefs[1]["id"] = "b1"
    assert _co_loi(c.check_sheet(_sheet(beliefs=beliefs)), "trùng")


def test_gioi_han_thieu_nguon_goc_hoac_sai_loai_thi_bao():
    limits = copy.deepcopy(SHEET["limits"])
    limits[0]["origin"] = ""
    limits[1]["kind"] = "that"
    errors = c.check_sheet(_sheet(limits=limits))
    assert _co_loi(errors, "nguồn gốc") and _co_loi(errors, "kind")


def test_phuong_an_dung_tren_dong_thua_huong_thi_bao():
    options = copy.deepcopy(SHEET["options"])
    options[1]["built_from"] = ["b2"]
    assert _co_loi(c.check_sheet(_sheet(options=options)), "b2")


def test_phuong_an_tro_toi_dong_khong_ton_tai_thi_bao():
    options = copy.deepcopy(SHEET["options"])
    options[1]["built_from"] = ["b9"]
    assert _co_loi(c.check_sheet(_sheet(options=options)), "b9")


def test_built_from_chua_gia_tri_khong_phai_chuoi_thi_bao_chu_khong_vo():
    options = copy.deepcopy(SHEET["options"])
    options[1]["built_from"] = [["b1"], 3]
    assert _co_loi(c.check_sheet(_sheet(options=options)), "không có trong beliefs")


def test_khong_co_phuong_an_nao_khac_cach_dang_dung_thi_bao():
    options = [copy.deepcopy(SHEET["options"][0])]
    assert _co_loi(c.check_sheet(_sheet(options=options)), "chưa ai dùng")


def test_phuong_an_thieu_phep_thu_nho_thi_bao():
    options = copy.deepcopy(SHEET["options"])
    options[1]["small_test"] = ""
    assert _co_loi(c.check_sheet(_sheet(options=options)), "phép thử")


def test_phuong_an_thieu_mot_trong_nam_buoc_thi_bao():
    options = copy.deepcopy(SHEET["options"])
    options[1]["trim"] = {k: v for k, v in TRIM.items() if k != "delete"}
    assert _co_loi(c.check_sheet(_sheet(options=options)), "delete")


def test_to_sai_kieu_du_lieu_thi_bao_chu_khong_vo():
    errors = c.check_sheet({"problem": "x", "goal": "y", "beliefs": "không phải danh sách"})
    assert _co_loi(errors, "beliefs: phải là một danh sách")
    assert c.check_sheet([]) == ["tờ phân tích phải là một đối tượng JSON"]


def test_dong_khong_phai_doi_tuong_thi_bao_chu_khong_bo_qua():
    """Ca đã gặp khi soát mã: dòng là một chuỗi bị lặng lẽ bỏ, tờ vẫn qua cửa."""
    for key in ("beliefs", "limits", "options"):
        rows = copy.deepcopy(SHEET[key]) + ["một dòng viết thành chuỗi"]
        assert _co_loi(c.check_sheet(_sheet(**{key: rows})), f"{key} dòng {len(rows)}"), key


def test_dong_niem_tin_thieu_ma_thi_bao():
    beliefs = copy.deepcopy(SHEET["beliefs"])
    del beliefs[1]["id"]
    assert _co_loi(c.check_sheet(_sheet(beliefs=beliefs)), "thiếu mã")


def test_khong_co_gioi_han_nao_thi_bao():
    assert _co_loi(c.check_sheet(_sheet(limits=[])), "limits: chưa có")
    sheet = _sheet()
    del sheet["limits"]
    assert _co_loi(c.check_sheet(sheet), "limits: chưa có")


def test_in_use_phai_la_true_hoac_false():
    for value in (None, "false", 0):
        options = copy.deepcopy(SHEET["options"])
        options[1]["in_use"] = value
        assert _co_loi(c.check_sheet(_sheet(options=options)), "in_use"), value
    options = copy.deepcopy(SHEET["options"])
    del options[0]["in_use"]
    assert _co_loi(c.check_sheet(_sheet(options=options)), "in_use")


def test_muc_tieu_trung_cong_cu_du_khac_dau_cham_va_khoang_trang():
    errors = c.check_sheet(_sheet(goal="  thêm người  vào tổ nghiệm thu. "))
    assert _co_loi(errors, "công cụ")


def test_status_va_kind_sai_kieu_thi_bao_chu_khong_vo():
    beliefs = copy.deepcopy(SHEET["beliefs"])
    beliefs[0]["status"] = ["checked"]
    limits = copy.deepcopy(SHEET["limits"])
    limits[0]["kind"] = {"real": True}
    errors = c.check_sheet(_sheet(beliefs=beliefs, limits=limits))
    assert _co_loi(errors, "beliefs b1") and _co_loi(errors, "kind")


def test_o_bang_va_ten_phuong_an_khong_lam_vo_markdown():
    options = copy.deepcopy(SHEET["options"])
    options[1]["name"] = "Nghiệm thu\ntheo từng biên bản"
    page = c.render_sheet(_sheet(problem="a\\|b\rc\nd", options=options))
    assert "| Vấn đề | a\\\\\\|b c d |" in page
    assert "### Nghiệm thu theo từng biên bản" in page


def test_ban_mot_trang_co_du_bon_phan_va_danh_dau_tung_dong():
    page = c.render_sheet(SHEET)
    for doan in ("Nghiệm thu một hạng mục mất sáu tuần.", "Hạng mục đạt chuẩn", "Đã kiểm", "Thừa hưởng",
                 "Quy trình nghiệm thu, mục 3", "Hợp đồng, điều 7", "Chưa ai dùng", "Thử với một hạng mục nhỏ"):
        assert doan in page, doan
    assert c.STEP_LABELS["delete"] in page


def test_o_bang_co_dau_gach_dung_khong_lam_vo_bang():
    page = c.render_sheet(_sheet(problem="Chọn A | B"))
    assert "Chọn A \\| B" in page


def test_dong_lenh_tra_ma_0_khi_sach_1_khi_loi_2_khi_khong_doc_duoc(tmp_path, capsys):
    tot = tmp_path / "tot.json"
    tot.write_text(json.dumps(SHEET, ensure_ascii=False), encoding="utf-8")
    assert c.main(["check", str(tot)]) == 0
    loi = tmp_path / "loi.json"
    loi.write_text(json.dumps(_sheet(goal=""), ensure_ascii=False), encoding="utf-8")
    assert c.main(["check", str(loi)]) == 1
    hong = tmp_path / "hong.json"
    hong.write_text("{không phải json", encoding="utf-8")
    assert c.main(["check", str(hong)]) == 2
    assert c.main(["check", str(tmp_path / "khong-co.json")]) == 2
    capsys.readouterr()
    assert c.main(["render", str(tot)]) == 0
    assert "Hạng mục đạt chuẩn" in capsys.readouterr().out
    assert c.main(["render", str(loi)]) == 1
    captured = capsys.readouterr()
    assert captured.out == "" and "goal" in captured.err
    mang = tmp_path / "mang.json"
    mang.write_text("[]", encoding="utf-8")
    assert c.main(["render", str(mang)]) == 1


def test_khuon_to_phan_tich_trong_skill_doc_duoc_va_chua_qua_cua():
    """Bộ xương chép ra rồi sửa: đủ khóa, nhưng để trống nên máy phải chặn."""
    khuon = json.loads((REPO / "skills" / "solve-problem" / "templates" / "problem-sheet" / "problem-sheet.json")
                       .read_text(encoding="utf-8"))
    assert set(khuon) >= {"problem", "goal", "tool_assumed", "beliefs", "limits", "options"}
    assert set(khuon["beliefs"][0]) == {"id", "text", "status", "evidence"}
    assert set(khuon["limits"][0]) == {"text", "origin", "set_by", "kind"}
    assert set(khuon["options"][0]) == {"name", "built_from", "in_use", "small_test", "trim"}
    assert tuple(khuon["options"][0]["trim"]) == c.TRIM_STEPS
    errors = c.check_sheet(khuon)
    for doan in ("problem", "goal", "status", "origin", "in_use", "small_test", "trim"):
        assert _co_loi(errors, doan), doan
