"""Dữ liệu cho máy dò chuỗi toàn trình của một việc.

Khi một sản phẩm hỏng, máy dò đi qua tám mắt xích của đúng lượt đó (mục "Vòng tối ưu
theo việc trọn vẹn" của bản thiết kế sáu tầng). Nhật ký lượt `traces/turn-traces.jsonl`
đã ghi phần lớn các mắt xích; module này bù hai chỗ nhật ký không tự ghi:

  bộ luật có hiệu lực   luật luôn nạp không có dòng riêng trong nhật ký; tra ra từ lần
                        phát hành gần nhất trước lượt (sổ `traces/release-log.jsonl`)
                        và nội dung `rules/user` ở commit của lần đó
  lần chạy skill        sổ `traces/skill-runs.jsonl`, gom theo mã phiên, kèm các nút đã
                        đi qua và nhánh đã chọn (ví dụ loại văn bản ở nút load-type-package)
"""
from __future__ import annotations

import json
import subprocess
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from llmops.config import REPO_ROOT, TRACES_DIR

RELEASE_LOG = TRACES_DIR / "release-log.jsonl"
RULES_SRC = "rules/user"


def _when(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def _has_paths(text: str) -> bool:
    return text.startswith("---\n") and "paths:" in text[4:].split("\n---", 1)[0]


def rules_in_effect(ts: str, releases: list[dict],
                    files_at: Callable[[str], dict[str, str] | None]) -> dict | None:
    """Bộ luật cấp người dùng có hiệu lực ở thời điểm `ts`: luật luôn nạp và luật nạp theo
    điều kiện, theo lần phát hành gần nhất trước `ts`. Trả None khi chưa có lần nào."""
    before = [r for r in releases if _when(r["at"]) <= _when(ts)]
    if not before:
        return None
    commit = max(before, key=lambda r: _when(r["at"]))["commit"]
    files = files_at(commit) or {}
    if not files:
        return None
    return {"commit": commit,
            "always": sorted(k for k, v in files.items() if not _has_paths(v)),
            "conditional": sorted(k for k, v in files.items() if _has_paths(v))}


def git_rule_files(commit: str) -> dict[str, str]:
    """Nội dung các file luật trong `rules/user` ở một commit của repo harness."""
    ls = subprocess.run(["git", "ls-tree", "-r", "--name-only", commit, RULES_SRC],
                        cwd=REPO_ROOT, capture_output=True, text=True)
    out = {}
    for path in ls.stdout.split():
        if path.endswith(".md"):
            show = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=REPO_ROOT,
                                  capture_output=True, text=True)
            out[path[len(RULES_SRC) + 1:]] = show.stdout
    return out


def runs_by_session(events: list[dict]) -> dict[str, list[dict]]:
    """Các lần chạy skill có mã phiên, gom theo phiên, mỗi lần kèm các nút đã đi qua."""
    runs: dict[str, dict] = {}
    owner: dict[str, str] = {}
    for e in events:
        rid = e.get("run_id")
        if e.get("event") == "start" and e.get("session"):
            owner[rid] = e["session"]
            runs[rid] = {"run_id": rid, "skill": e.get("skill"), "steps": []}
        elif e.get("event") == "step" and rid in runs:
            runs[rid]["steps"].append({"node": e.get("node"), "branch": e.get("branch")})
    out: dict[str, list[dict]] = {}
    for rid, run in runs.items():
        out.setdefault(owner[rid], []).append(run)
    return out


def load_releases(path: Path = RELEASE_LOG) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


# ------------------------------------------------- máy dò chuỗi và phiếu đề xuất

import re  # noqa: E402

from llmops.config import VAULT_QN_OS  # noqa: E402

EPISODE_FILE = TRACES_DIR / "episodes.jsonl"
SKILL_RUNS = TRACES_DIR / "skill-runs.jsonl"
QUEUE_FILE = TRACES_DIR / "proposals.jsonl"
LESSONS_FILE = VAULT_QN_OS / "tasks" / "lessons.md"
# Giám đốc chốt 14/12/2026: chưa đặt trần chi phí, chất lượng trước; nên dùng model
# đủ sức đọc file và suy nguyên nhân, không dùng model rẻ nhất.
MODEL = "sonnet"
TIMEOUT_S = 900
# Máy chấm câu sửa (llmops/correction_judge.py) còn đếm câu hỏi tiếp và lệnh giao việc mới
# thành câu sửa; Giám đốc chưa soát xong mẫu 30 cặp. Đến lúc đó mọi phiếu đều mang dòng cần soát.
JUDGE_TRUSTED = False
_SYSTEM_TEXT = re.compile(r"^\s*<")  # dòng hệ thống lọt vào chỗ câu lệnh (artifact, nhắc nén)
_LESSON_HEAD = re.compile(r"^## (\d{4}-\d{2}-\d{2}) — (.+)$", re.M)


def _real_corrections(ep: dict) -> list[dict]:
    return [c for c in ep.get("candidates") or []
            if c.get("kind") == "sua" and not _SYSTEM_TEXT.match(c.get("phan_hoi") or "")]


def corrected_episodes(eps: list[dict]) -> list[dict]:
    """Các việc có câu sửa thật của Giám đốc, việc kết thúc muộn nhất đứng trước."""
    hit = [e for e in eps if _real_corrections(e)]
    return sorted(hit, key=lambda e: e.get("ended") or "", reverse=True)


def parse_lessons(text: str) -> list[dict]:
    heads = list(_LESSON_HEAD.finditer(text))
    out = []
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        out.append({"date": m.group(1), "title": m.group(2).strip(),
                    "body": text[m.end():end].strip()})
    return out


def lessons_for(ep: dict, lessons: list[dict]) -> list[dict]:
    """Bài học ghi trong khoảng ngày của việc (bài học được ghi ngay sau lần sửa)."""
    lo, hi = (ep.get("started") or "")[:10], (ep.get("ended") or "")[:10]
    return [l for l in lessons if lo <= l["date"] <= hi]


def episode_context(ep: dict, runs: dict[str, list[dict]],
                    rules_at: Callable[[str], dict | None], lessons: list[dict]) -> dict:
    """Mọi thứ máy dò cần về một việc: tám mắt xích lấy từ Episode, sổ chạy skill,
    bộ luật có hiệu lực lúc bị sửa và bài học cùng ngày."""
    corr = _real_corrections(ep)
    return {
        "id": ep["id"], "title": ep.get("title"), "started": ep.get("started"),
        "ended": ep.get("ended"), "skills": ep.get("skills") or [],
        "files": (ep.get("files") or [])[:40],
        "skill_runs": [r for s in ep.get("sessions") or [] for r in runs.get(s, [])],
        "rules": rules_at(ep.get("ended") or ep.get("started") or ""),
        "corrections": [{k: (c.get(k) or "")[:3000] for k in ("de", "mau_truot", "phan_hoi", "mau_dat")}
                        for c in corr[:3]],
        "lessons": lessons_for(ep, lessons),
    }


def read_queue(path: Path = QUEUE_FILE) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def pick(eps: list[dict], done: set[str], latest: int) -> list[dict]:
    """Việc bị sửa chưa có phiếu, mới nhất trước; mỗi đêm tối đa `latest` việc."""
    return [e for e in corrected_episodes(eps) if e["id"] not in done][:latest]


def needs_review(ep: dict) -> bool:
    """Câu sửa chỉ do bộ dò từ khóa nhận (máy chấm chưa xét) thì phiếu cần Giám đốc soát
    xem có đúng là lời chê sản phẩm không."""
    if not JUDGE_TRUSTED:
        return True
    return any(c.get("dang") in (None, "tu-khoa") for c in _real_corrections(ep))


def pending_lines(rows: list[dict]) -> list[str]:
    """Khối đầu báo cáo sáng: mọi phiếu đang chờ duyệt, phiếu cũ trước."""
    rows = [r for r in rows if r.get("status") == "cho-duyet"]
    if not rows:
        return []
    out = ["## Phiếu chờ Giám đốc duyệt", "",
           f"{len(rows)} phiếu. Mỗi phiếu do máy dò chuỗi (`qnos-harness/llmops/chain.py`) viết từ một việc "
           "Giám đốc đã sửa; nguyên nhân gốc là take của máy, Giám đốc kiểm. Duyệt hay bác ghi vào "
           "`traces/proposals.jsonl` của qnos-harness.", ""]
    for r in rows:
        note = (" Phiếu này cần soát: câu sửa do bộ dò từ khóa nhận, máy chấm chưa xác nhận đó là lời chê sản phẩm."
                if r.get("can_soat") else "")
        out += [f"Mã việc `{r['episode']}`, mở {r['created'][:10]}.{note}", "", r["markdown"], "", "---", ""]
    return out


def enqueue(path: Path, episode_id: str, markdown: str, needs_review: bool = False) -> bool:
    """Thêm phiếu chờ duyệt. Việc đã có phiếu (kể cả phiếu đã bác) thì không mở lại."""
    if any(r["episode"] == episode_id for r in read_queue(path)):
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {"episode": episode_id, "status": "cho-duyet", "can_soat": needs_review,
           "created": datetime.now().astimezone().isoformat(timespec="seconds"),
           "markdown": markdown}
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return True


PROMPT = """Bạn là máy dò chuỗi của harness qnos-harness. Giám đốc đã sửa một việc Claude làm.
Nhiệm vụ: tìm lỗi nằm ở mắt xích nào trong tám mắt xích, rồi viết MỘT phiếu đề xuất bằng
tiếng Việt để Giám đốc đọc một lần là quyết được.

Tám mắt xích: 1 Giám đốc ra câu lệnh; 2 cửa vào chọn hoạt động (skill nào bật); 3 đồ thị của
hoạt động chạy các bước; 4 khuôn sản phẩm quy định loại và mục đích; 5 ngữ cảnh và luật nạp
vào; 6 thợ và máy soát (agent, hook, script soát); 7 sản phẩm cuối; 8 Giám đốc chấm.

Bạn ĐƯỢC đọc file: repo harness ở thư mục hiện tại (skills/, rules/, hooks/, gates/, llmops/)
và vault ở {vault}. Đọc file của các skill, luật và hook liên quan trước khi kết luận.
Mọi nguyên nhân phải trỏ tới file thật bạn đã đọc. Không bịa tên file, số liệu hay quyết định.
Nếu dữ liệu không đủ để kết luận một mắt xích, ghi "chưa đủ dữ liệu" cho mắt xích đó.

Khuôn phiếu (theo luật vault-decision-request.md), viết markdown, đúng các phần sau:

### Phiếu: <một câu đủ chủ ngữ và động từ nói Claude đã làm sai điều gì>

**Vấn đề** — kể lại ca bằng câu đầy đủ; bảng markdown hai cột "Claude đã làm" và "Đúng ra
phải làm"; một câu hậu quả nếu để nguyên; nguồn là mã việc {eid} và bài học (nếu có).

**Nguyên nhân gốc** (take của máy, Giám đốc kiểm) — bảng chỉ gồm các mắt xích hỏng: cột
"Mắt xích", "Chuyện gì sai", "File". Một câu nói các mắt xích còn lại chạy đúng.

**Giải pháp 1 (khuyến nghị): ...** và ít nhất **Giải pháp 2**. Mỗi giải pháp đủ bốn ý:
Nguyên lý (nêu tên nguồn: luật, mục thiết kế, khung); Vì sao chọn; Hoạt động ra sao (bảng
từng file: cột "File", "Trước khi sửa", "Sau khi sửa", nội dung cụ thể); Trade-off (được gì,
mất gì). Ưu tiên chữa ở bậc cao nhất trên thang cấu trúc, máy kiểm, bài kiểm, lời dặn.
Sửa mọi mắt xích hỏng trong cùng một lần.

**Giám đốc quyết** — các lựa chọn đánh số: duyệt giải pháp 1, chọn giải pháp 2, bác kèm lý do.

Luật văn: câu ngắn, không gạch ngang dài giữa câu, không tự chế cụm danh từ nén, giải nghĩa
mọi từ riêng ở lần nhắc đầu. Chỉ in ra phiếu, không in gì khác.

Dữ liệu của việc (JSON):
{ctx}
"""


def call_model(prompt: str) -> str | None:
    try:
        r = subprocess.run(["claude", "-p", "--model", MODEL, "--allowedTools", "Read", "Grep", "Glob",
                            "--add-dir", str(VAULT_QN_OS)],
                           input=prompt, capture_output=True, text=True, timeout=TIMEOUT_S, cwd=REPO_ROOT)
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"chain: gọi model hỏng: {exc}")
        return None
    if r.returncode != 0:
        print(f"chain: model trả mã lỗi {r.returncode}: {(r.stderr or '')[:200]}")
        return None
    return extract_ticket(r.stdout or "")


def extract_ticket(out: str) -> str | None:
    """Bỏ lời mở đầu model hay viết trước phiếu; không có tiêu đề phiếu thì coi là hỏng."""
    i = out.find("### Phiếu")
    return out[i:].strip() if i >= 0 else None


def draft(ctx: dict) -> str | None:
    return call_model(PROMPT.format(vault=VAULT_QN_OS, eid=ctx["id"],
                                    ctx=json.dumps(ctx, ensure_ascii=False, indent=1)))


def _load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Máy dò chuỗi: viết phiếu đề xuất cho việc bị Giám đốc sửa")
    ap.add_argument("--latest", type=int, default=3, help="số việc bị sửa gần nhất cần dò")
    ap.add_argument("--episode", action="append", help="mã việc cụ thể, dùng thay --latest")
    ap.add_argument("--out", type=Path, help="thư mục ghi thêm mỗi phiếu một file .md")
    args = ap.parse_args(argv)
    eps = _load_jsonl(EPISODE_FILE)
    done = {r["episode"] for r in read_queue()}
    picked = ([e for e in eps if e["id"] in set(args.episode)] if args.episode
              else pick(eps, done, args.latest))
    runs = runs_by_session(_load_jsonl(SKILL_RUNS))
    releases = load_releases()
    lessons = parse_lessons(LESSONS_FILE.read_text(encoding="utf-8")) if LESSONS_FILE.exists() else []
    for ep in picked:
        if ep["id"] in done:
            print(f"{ep['id']}: đã có phiếu, bỏ qua")
            continue
        ctx = episode_context(ep, runs, lambda ts: rules_in_effect(ts, releases, git_rule_files), lessons)
        md = draft(ctx)
        if not md:
            print(f"{ep['id']}: model không trả phiếu hợp khuôn")
            continue
        enqueue(QUEUE_FILE, ep["id"], md, needs_review(ep))
        if args.out:
            args.out.mkdir(parents=True, exist_ok=True)
            (args.out / f"phieu-{ep['id']}.md").write_text(md + "\n", encoding="utf-8")
        print(f"{ep['id']}: đã viết phiếu")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
