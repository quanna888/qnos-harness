"""Ca kiểm việc nối Episode qua nhiều phiên. Dữ liệu tự dựng, không chép phiên thật."""

import json

from llmops import episode_links as el


def _seg(session, seq, started, spawns=(), turns=1):
    return {"id": f"{session[:8]}-{seq}", "session": session, "scope": "first_task", "follows": "",
            "started": started, "ended": started, "title": f"việc {session}-{seq}", "n_turns": turns,
            "files": [f"/{session}.md"], "commits": 1, "n_hook_blocks": 0, "n_corrections": 0,
            "turns": [{"seq": seq, "spawns": list(spawns)}], "candidates": [{"kind": "sua", "turn": seq}]}


def _record(tmp_path, local, cli, **extra):
    folder = tmp_path / "org" / "acct"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"local_{local}.json").write_text(
        json.dumps({"sessionId": f"local_{local}", "cliSessionId": cli, **extra}), encoding="utf-8")


def test_doc_quan_he_phien_tu_ban_ghi_cua_app(tmp_path):
    _record(tmp_path, "a", "cli-a")
    _record(tmp_path, "b", "cli-b", spawnedFrom={"sessionId": "local_a", "handOff": True, "title": "Sửa X"})
    _record(tmp_path, "c", "cli-c", spawnedFrom={"sessionId": "local_a", "title": "Làm Y"})
    _record(tmp_path, "d", "cli-d", forkedFromSessionId="local_a")
    _record(tmp_path, "e", "cli-e", spawnedFrom={"sessionId": "local_mat"})
    links = el.app_links(tmp_path)
    assert links == {"cli-b": {"parent": "cli-a", "kind": "handoff", "title": "Sửa X"},
                     "cli-c": {"parent": "cli-a", "kind": "spawn", "title": "Làm Y"},
                     "cli-d": {"parent": "cli-a", "kind": "fork", "title": ""}}


def test_thu_muc_ban_ghi_khong_co_thi_khong_loi(tmp_path):
    assert el.app_links(tmp_path / "khong-co") == {}


def test_phien_re_nhanh_nhan_ra_tu_ma_phien_trong_ban_ghi_chep_sang():
    lines = [json.dumps({"uuid": "1", "sessionId": "me"}), json.dumps({"uuid": "2", "sessionId": "me"}),
             json.dumps({"uuid": "3", "sessionId": "con"}), "rác"]
    assert el.fork_parent(lines, "con") == "me"
    assert el.fork_parent(lines[2:], "con") == ""


def test_chuyen_viec_gop_vao_episode_dang_mo_cua_phien_me():
    segs = [_seg("cli-a", 1, "2026-12-15T01:00:00Z"), _seg("cli-a", 5, "2026-12-15T02:00:00Z"),
            _seg("cli-a", 9, "2026-12-15T04:00:00Z"), _seg("cli-b", 1, "2026-12-15T03:00:00Z")]
    episodes = el.link(segs, {"cli-b": {"parent": "cli-a", "kind": "handoff", "title": ""}})
    merged = [e for e in episodes if len(e["segments"]) == 2][0]
    assert [s["id"] for s in merged["segments"]] == ["cli-a-5", "cli-b-1"]
    assert merged["id"] == "cli-a-5" and merged["sessions"] == ["cli-a", "cli-b"]
    assert merged["n_turns"] == 2 and merged["commits"] == 2 and len(merged["candidates"]) == 2
    assert merged["files"] == ["/cli-a.md", "/cli-b.md"] and merged["link"] == "handoff"
    assert len(episodes) == 3


def test_chuyen_viec_khop_theo_ten_trong_lenh_chuyen_viec():
    handoff = {"title": "Sửa X", "initiation": "handoff"}
    segs = [_seg("cli-a", 1, "2026-12-15T01:00:00Z", spawns=[handoff]), _seg("cli-a", 2, "2026-12-15T02:00:00Z"),
            _seg("cli-b", 1, "2026-12-15T03:00:00Z")]
    episodes = el.link(segs, {"cli-b": {"parent": "cli-a", "kind": "handoff", "title": "Sửa X"}})
    assert [[s["id"] for s in e["segments"]] for e in episodes] == [["cli-a-1", "cli-b-1"], ["cli-a-2"]]


def test_phien_moi_mo_theo_yeu_cau_cua_nguoi_dung_thi_gop_vao_luot_giao_viec():
    spawn = {"title": "Làm Y", "initiation": "offer"}
    segs = [_seg("cli-a", 1, "2026-12-15T01:00:00Z", spawns=[spawn]), _seg("cli-a", 3, "2026-12-15T02:00:00Z"),
            _seg("cli-c", 1, "2026-12-15T05:00:00Z")]
    episodes = el.link(segs, {"cli-c": {"parent": "cli-a", "kind": "spawn", "title": "Làm Y"}})
    assert [[s["id"] for s in e["segments"]] for e in episodes] == [["cli-a-1", "cli-c-1"], ["cli-a-3"]]


def test_ten_viec_co_duoi_fork_van_khop_lenh_mo_phien():
    spawn = {"title": "Làm Y", "initiation": "user_asked"}
    segs = [_seg("cli-a", 1, "2026-12-15T01:00:00Z", spawns=[spawn]), _seg("cli-c", 1, "2026-12-15T05:00:00Z")]
    episodes = el.link(segs, {"cli-c": {"parent": "cli-a", "kind": "spawn", "title": "Làm Y (fork)"}})
    assert len(episodes) == 1


def test_phien_do_claude_tu_de_xuat_chi_ghi_nguon_khong_gop():
    spawn = {"title": "Việc phụ", "initiation": "own_initiative"}
    segs = [_seg("cli-a", 1, "2026-12-15T01:00:00Z", spawns=[spawn]), _seg("cli-c", 1, "2026-12-15T05:00:00Z")]
    episodes = el.link(segs, {"cli-c": {"parent": "cli-a", "kind": "spawn", "title": "Việc phụ"}})
    assert len(episodes) == 2
    child = [e for e in episodes if e["id"] == "cli-c-1"][0]
    assert child["spawned_by"] == "cli-a-1" and child["link"] == "spawn"


def test_re_nhanh_khong_phai_chuyen_viec_chi_ghi_nguon():
    segs = [_seg("cli-a", 1, "2026-12-15T01:00:00Z"), _seg("cli-d", 1, "2026-12-15T02:00:00Z")]
    episodes = el.link(segs, {"cli-d": {"parent": "cli-a", "kind": "fork", "title": ""}})
    assert len(episodes) == 2 and episodes[1]["spawned_by"] == "cli-a-1" and episodes[1]["link"] == "fork"


def test_nguon_cua_episode_khong_phu_thuoc_thu_tu_duyet():
    segs = [_seg("cli-x", 1, "2026-12-15T01:00:00Z"), _seg("cli-b", 1, "2026-12-15T02:00:00Z"),
            _seg("cli-c", 1, "2026-12-15T03:00:00Z")]
    spawn = {"parent": "cli-x", "kind": "spawn", "title": ""}
    handoff = {"parent": "cli-b", "kind": "handoff", "title": ""}
    for links in ({"cli-b": spawn, "cli-c": handoff}, {"cli-c": handoff, "cli-b": spawn}):
        episode = [e for e in el.link(segs, links) if e["id"] == "cli-b-1"][0]
        assert [s["id"] for s in episode["segments"]] == ["cli-b-1", "cli-c-1"]
        assert episode["spawned_by"] == "cli-x-1"


def test_nguon_tro_vao_episode_goc_khi_doan_me_da_bi_gop():
    segs = [_seg("cli-a", 1, "2026-12-15T01:00:00Z"), _seg("cli-b", 1, "2026-12-15T02:00:00Z"),
            _seg("cli-d", 1, "2026-12-15T03:00:00Z")]
    links = {"cli-b": {"parent": "cli-a", "kind": "handoff", "title": ""},
             "cli-d": {"parent": "cli-b", "kind": "fork", "title": ""}}
    episodes = el.link(segs, links)
    child = [e for e in episodes if e["id"] == "cli-d-1"][0]
    assert child["spawned_by"] == "cli-a-1" and child["spawned_by"] in {e["id"] for e in episodes}


def test_phien_me_ngoai_khung_doc_thi_episode_con_dung_rieng():
    segs = [_seg("cli-b", 1, "2026-12-15T03:00:00Z")]
    episodes = el.link(segs, {"cli-b": {"parent": "cli-khac", "kind": "handoff", "title": ""}})
    assert len(episodes) == 1 and episodes[0]["spawned_by"] == "" and episodes[0]["link"] == ""


def test_gop_doan_giu_hop_cac_skill_da_chay():
    a = {**_seg("cli-a", 5, "2026-12-15T02:00:00Z"), "skills": ["write-document"]}
    b = {**_seg("cli-b", 1, "2026-12-15T03:00:00Z"), "skills": ["build-deck", "write-document"]}
    c = _seg("cli-c", 1, "2026-12-15T05:00:00Z")          # đoạn dựng trước khi có trường skills
    episodes = el.link([a, b, c], {"cli-b": {"parent": "cli-a", "kind": "handoff", "title": ""}})
    merged = [e for e in episodes if len(e["segments"]) == 2][0]
    assert merged["skills"] == ["build-deck", "write-document"]
    assert [e for e in episodes if e["id"] == "cli-c-1"][0]["skills"] == []
