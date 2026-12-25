"""Hook Stop — một model rẻ đọc lại câu trả lời cuối lượt với vai người đọc lần đầu.

Vì sao có hook này: nhóm lỗi về NGHĨA của câu (cụm danh từ nén, tên tự đặt, câu cụt,
từ nội bộ hoặc dịch sát) lặp 8 lần sau khi bài học về nó đã được nạp vào mọi phiên,
và biểu thức chính quy của `gates/lint_prose.py` không nhìn thấy loại lỗi này. Phép
đo ngày 13/11/2026: model rẻ bắt 11 trên 14 câu lỗi lấy từ sổ bài học, bắt nhầm 1
trên 10 câu đối chứng; trên 20 câu trả lời thật nó gắn 1 cờ nặng và cờ đó đúng.

Mặc định hook CHỈ ĐO: đọc, ghi sổ, không chặn. Lý do: trên 40 đoạn đã chấm tay, luật
chặn hai lượt chỉ bắt 2 trên 25 lỗi thật (0 chặn nhầm), quá ít để đáng bắt viết lại; số cờ
trong sổ vẫn đủ làm thước đo. Bật chặn bằng `QNOS_CHECK_REPLY_MODE=block`.

Luật chặn (khi bật): model đọc hai lượt cùng lúc; chỉ đoạn mà CẢ HAI lượt cùng xếp vào mức
NẶNG (người đọc không nắm được ý chính của đoạn) mới chặn kết lượt (exit 2), model phải
viết lại đúng đoạn bị nêu. Đoạn chỉ một lượt nêu nặng và cờ nhẹ chỉ ghi sổ. Mọi lần đọc
đều ghi một dòng vào sổ ngoài repo (`~/.config/qnos/check-reply/log.jsonl`), vì sổ
chứa đoạn trích từ phiên thật.

Phép kiểm của bài học đã lặp lại (sổ đăng ký `gates/reply_checks.json`, quyết định
18/12/2026): bài học tái phạm thì lời dặn không đủ, phải có phép kiểm chạy trên câu trả
lời. Phép kiểm theo mẫu đọc kết quả của `gates/lint_prose.py`; phép kiểm hỏi Haiku chỉ chạy
khi câu trả lời khớp điều kiện `khi` của nó. Phép kiểm `che_do: chan` chặn ở mọi chế độ của
hook, trước khi model đọc chung; `che_do: dem` chỉ ghi sổ (trường `lesson_checks`). Phép kiểm
mới vào ở chế độ đếm một tuần để đo bắt nhầm, rồi mới chuyển sang chặn.

Chống kẹt và chống tự gọi lại:
  - `stop_hook_active` = true (đã qua một vòng viết lại) thì cho qua, không đọc nữa;
  - phiên con do chính hook mở mang biến môi trường `QNOS_CHECK_REPLY_CHILD` nên không tự
    chạy hook; phiên con chạy ở thư mục riêng, chỉ nạp cấu hình cấp dự án (thư mục đó
    không có), nên không kéo theo hook và luật cấp người dùng;
  - model không trả lời, trả rác, hoặc quá hạn thì cho qua (fail open).
  - phiên tự động không người (`CLAUDE_CODE_SESSION_ATTENDED=0`: ca đêm, signal brief)
    thì không chạy, vì chặn và bắt viết lại ở đó làm lệch kết quả của việc máy.

Tùy biến: `QNOS_CHECK_REPLY_MODE=block` bật chặn (mặc định `count`: chỉ đo);
`QNOS_CHECK_REPLY_VOTES=1` về cách cũ, quyết từ một lượt đọc;
`QNOS_CHECK_REPLY_SUITE=1` cho hook chạy trong phiên làm bài của máy chạy bộ bài (phiên
không người) và đòi gửi lại cả câu trả lời đã sửa, vì máy chấm chỉ đọc câu trả lời cuối;
`QNOS_DISABLED_HOOKS=check-reply` tắt hẳn.
Đây là bản MÁY-SINH cấu hình: sửa ở qnos-harness rồi chạy `make install`, KHÔNG sửa trong vault.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gates import lint_prose
from hooks import hook_switch
from llmops.config import CONFIG_HOME, GLOSSARY_FILE

HOOK_ID = "check-reply"
CHILD_ENV = "QNOS_CHECK_REPLY_CHILD"
MODE_ENV = "QNOS_CHECK_REPLY_MODE"       # count (mặc định, chỉ đo) | block
VOTES_ENV = "QNOS_CHECK_REPLY_VOTES"     # số lượt đọc; 1 = cách cũ, quyết từ một lượt
SUITE_ENV = "QNOS_CHECK_REPLY_SUITE"     # 1 = phiên làm bài của máy chạy bộ bài
VOTES = 2
SAME_PASSAGE = 0.5                       # hai đoạn trích trùng từ nửa số từ thì là một đoạn
MODEL = "haiku"
TIMEOUT_S = 60
MIN_CHARS = 600                            # câu trả lời ngắn hơn thì không đọc lại
MAX_CHARS = 12000                          # trần độ dài gửi cho model
REVIEW_HOME = CONFIG_HOME / "check-reply"
LOG_FILE = REVIEW_HOME / "log.jsonl"
CHILD_CWD = REVIEW_HOME / "cwd"
KNOWN_TERMS_FILE = REVIEW_HOME / "known-terms.txt"
MAX_PROMPT_CHARS = 1500                    # trần độ dài câu lệnh gửi kèm cho model
MAX_SESSION_PROMPT_CHARS = 8000            # trần độ dài các câu lệnh của phiên gửi cho phép kiểm cần chúng
MAX_NAMES = 10                             # trần số tên một phép kiểm ghi cho một câu trả lời
SEVERITIES = ("NANG", "NHE")
LESSON_CHECKS_FILE = Path(__file__).resolve().parents[1] / "gates" / "reply_checks.json"
LESSON_PROMPT = """Bạn là người đọc soát văn tiếng Việt. Không dùng công cụ nào.

{question}

Câu trả lời cần đọc:
<<<
{reply}
>>>

Trả về DUY NHẤT một khối JSON:
{{"vi_pham": true hoặc false, "doan": "đoạn trích ngắn nhất cho thấy chỗ vi phạm, rỗng nếu không vi phạm"}}"""
SESSION_BLOCK = """

Các câu người đọc đã gõ trong phiên này, cũ trước mới sau. Tên nào có trong đây thì \
người đọc đã biết:
<<<
{prompts}
>>>

Từ người đọc đã quen từ trước: {known}

Nếu vi phạm, thêm vào khối JSON trường "ten": danh sách các tên vi phạm, chép đúng chữ \
trong câu trả lời."""

PROMPT = """Bạn là người đọc soát văn tiếng Việt. Không dùng công cụ nào.

Người đọc đích: giám đốc một trung tâm công nghệ làm giải pháp tài chính. Người này \
thông thạo nghiệp vụ và công nghệ nói chung, đã đặt câu hỏi mà câu trả lời dưới đây \
đáp lại, nhưng không nhớ từ vựng riêng do người viết tự đặt.

Tìm những chỗ người đọc đích đọc một lần KHÔNG hiểu được ai làm gì với cái gì. Chỉ \
gắn cờ bốn loại lỗi:
(a) cụm danh từ nén thay cho câu có chủ ngữ và động từ, người đọc phải tự đoán ai làm gì;
(b) ẩn dụ hoặc tên gọi do người viết tự đặt, nghĩa không suy ra được từ chính con chữ;
(c) câu cụt kiểu điện tín trong THÂN văn xuôi, thiếu chủ ngữ hoặc động từ chính;
(d) từ nội bộ hoặc cụm dịch sát từ tiếng Anh mà người đọc đích không tự nói lại được \
bằng lời của mình.

KHÔNG gắn cờ: tiêu đề mục, nhãn in đậm đầu dòng, ô bảng ngắn mang tính nhãn, dòng chữ \
trên slide, tên file, đường dẫn, lệnh, mã; lời trích nguyên văn của người khác; thuật \
ngữ công nghệ phổ thông; tên riêng sản phẩm; từ đã được giải nghĩa ngay tại chỗ; từ \
có trong câu lệnh của chính người đọc; và các từ người đọc đích đã quen trong danh \
sách sau: {known}.
Câu ngắn mà đủ nghĩa không phải lỗi. Không gắn cờ cho đủ số; câu trả lời sạch thì trả \
danh sách rỗng.

Nêu tối đa 5 cờ, cờ NANG trước. Mỗi cờ chấm mức: NANG khi người đọc không nắm được ý chính của cả đoạn chứa nó; NHE \
khi hơi vướng nhưng vẫn hiểu ý.

Trả về DUY NHẤT một khối JSON, không viết gì khác:
{{"flags": [{{"severity": "NANG hoặc NHE", "kind": "a/b/c/d", \
"quote": "trích nguyên văn tối đa 20 từ", "reason": "một câu"}}]}}

{prompt_block}Câu trả lời cần đọc:
<<<
{reply}
>>>"""

PROMPT_BLOCK = """Câu lệnh của người đọc mà câu trả lời này đáp lại. Từ nào người đọc đã tự \
dùng trong câu lệnh thì người đọc đã biết:
<<<
{prompt}
>>>

"""


def last_reply(transcript_path: str) -> str:
    """Đoạn văn cuối cùng trợ lý viết trong lượt đang kết: khối văn bản của bản ghi
    trợ lý sau cùng, tính từ câu lệnh gần nhất của người dùng. Bỏ qua bản ghi của
    agent con. Hàm thuần trên file."""
    try:
        lines = Path(transcript_path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    reply = ""
    for line in lines:
        try:
            obj = json.loads(line)
        except (json.JSONDecodeError, ValueError):
            continue
        if not isinstance(obj, dict) or obj.get("isSidechain") or obj.get("isMeta"):
            continue
        msg = obj.get("message") or {}
        role, content = msg.get("role"), msg.get("content")
        if role == "user":
            # Kết quả công cụ cũng mang vai user; chỉ câu lệnh thật mới mở lượt mới.
            texts = [content] if isinstance(content, str) else [
                b.get("text", "") for b in content or []
                if isinstance(b, dict) and b.get("type") == "text"] \
                if isinstance(content, (str, list)) else []
            # Thông báo do máy chèn (việc nền xong, nhắc hệ thống) mở đầu bằng một thẻ;
            # nó không phải câu lệnh của người dùng nên không mở lượt mới.
            if any(t.strip() and not t.lstrip().startswith("<") for t in texts):
                reply = ""
        elif role == "assistant" and isinstance(content, list):
            text = "\n".join(b.get("text", "") for b in content
                             if isinstance(b, dict) and b.get("type") == "text").strip()
            if text:
                reply = text
    return reply


def user_prompts(transcript_path: str) -> list[str]:
    """Mọi câu lệnh thật của người dùng trong transcript, cũ trước mới sau. Thông báo do
    máy chèn (mở đầu bằng một thẻ) và kết quả công cụ không tính."""
    try:
        lines = Path(transcript_path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    prompts = []
    for line in lines:
        try:
            obj = json.loads(line)
        except (json.JSONDecodeError, ValueError):
            continue
        if not isinstance(obj, dict) or obj.get("isSidechain") or obj.get("isMeta"):
            continue
        msg = obj.get("message") or {}
        content = msg.get("content")
        if msg.get("role") != "user" or not isinstance(content, (str, list)):
            continue
        texts = [content] if isinstance(content, str) else [
            b.get("text", "") for b in content
            if isinstance(b, dict) and b.get("type") == "text"]
        real = [t.strip() for t in texts if t.strip() and not t.lstrip().startswith("<")]
        if real:
            prompts.append(real[-1])
    return prompts


def last_prompt(transcript_path: str) -> str:
    """Câu lệnh thật gần nhất của người dùng trong transcript."""
    prompts = user_prompts(transcript_path)
    return prompts[-1] if prompts else ""


def session_block(prompts: list[str], known: frozenset[str]) -> str:
    """Khối câu lệnh của phiên cho phép kiểm cần chúng. Phiên dài thì giữ các câu gần
    nhất cho vừa trần, vì tên đang dùng thường đến từ các lượt gần."""
    kept, used = [], 0
    for text in reversed(prompts):
        text = text[:MAX_PROMPT_CHARS]
        if used + len(text) > MAX_SESSION_PROMPT_CHARS:
            break
        kept.append(text)
        used += len(text)
    return SESSION_BLOCK.format(prompts="\n---\n".join(reversed(kept)) or "(chưa có)",
                                known=", ".join(sorted(known)) or "(trống)")


def known_words() -> frozenset[str]:
    """Từ người đọc đã quen, gom từ ba nơi: sổ từ vựng ca đêm dựng từ ontology; danh
    sách miễn trừ của máy soát văn; và file riêng `known-terms.txt` cạnh sổ của hook,
    mỗi dòng một từ hoặc cụm từ, dòng mở bằng `#` là ghi chú. File riêng nằm ngoài
    repo vì nó ghi từ vựng làm việc của một người."""
    words = set(lint_prose.load_glossary(GLOSSARY_FILE) | lint_prose.EXEMPT_TERMS)
    try:
        for line in KNOWN_TERMS_FILE.read_text(encoding="utf-8").splitlines():
            term = line.strip()
            if term and not term.startswith("#"):
                words.add(term)
    except OSError:
        pass
    return frozenset(words)


def build_prompt(reply: str, known: frozenset[str], prompt: str = "") -> str:
    block = PROMPT_BLOCK.format(prompt=prompt[:MAX_PROMPT_CHARS]) if prompt.strip() else ""
    return PROMPT.format(known=", ".join(sorted(known)) or "(trống)",
                         prompt_block=block, reply=reply[:MAX_CHARS])


def parse_flags(out: str | None) -> list[dict]:
    """Bóc danh sách cờ từ output model; chịu được rào ```json và chữ thừa. Output
    hỏng trả danh sách rỗng, vì hook này không được cản việc khi model trục trặc."""
    if not out:
        return []
    start = out.find("{")
    if start < 0:
        return []
    try:
        # raw_decode dừng đúng ở cuối khối JSON đầu tiên, chữ thừa phía sau không ảnh hưởng.
        raw = json.JSONDecoder().raw_decode(out[start:])[0].get("flags")
    except (json.JSONDecodeError, ValueError, AttributeError):
        return []
    if not isinstance(raw, list):
        return []
    flags = []
    for f in raw:
        if not isinstance(f, dict):
            continue
        # Model đôi khi viết nhãn có dấu ("NẶNG", "nhẹ"): bỏ dấu rồi mới so.
        severity = "".join(c for c in unicodedata.normalize("NFD", str(f.get("severity", "")))
                           if not unicodedata.combining(c)).strip().upper()
        quote = str(f.get("quote", "")).strip()
        if severity in SEVERITIES and quote:
            flags.append({"severity": severity, "kind": str(f.get("kind", "")).strip(),
                          "quote": quote, "reason": str(f.get("reason", "")).strip()})
    return flags


def _call_llm(prompt: str) -> str | None:
    try:
        CHILD_CWD.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(
            ["claude", "-p", "--model", MODEL, "--setting-sources", "project",
             "--no-session-persistence", "--tools", ""],
            input=prompt, capture_output=True, text=True, timeout=TIMEOUT_S,
            cwd=str(CHILD_CWD), env={**os.environ, CHILD_ENV: "1"})
    except (OSError, subprocess.TimeoutExpired):
        return None
    out = (r.stdout or "").strip()
    return out if r.returncode == 0 and out else None


def _log(log_path: Path, row: dict) -> None:
    try:
        # Sổ chứa đoạn trích từ phiên thật: chỉ chủ máy đọc được.
        log_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd = os.open(log_path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        os.chmod(log_path, 0o600)
    except OSError:
        pass                               # sổ hỏng không được cản việc


def _words(quote: str) -> set[str]:
    return set(re.sub(r"[`*_«»\"“”'.,;:()]", " ", quote).lower().split())


def same_passage(a: str, b: str) -> bool:
    """Hai lượt đọc hiếm khi trích đúng cùng một khúc. Hai đoạn trích tính là một đoạn
    khi số từ chung đạt nửa số từ của đoạn ngắn hơn."""
    wa, wb = _words(a), _words(b)
    return bool(wa and wb) and len(wa & wb) / min(len(wa), len(wb)) >= SAME_PASSAGE


def confirmed_heavy(votes: list[list[dict]]) -> list[dict]:
    """Cờ nặng được MỌI lượt đọc cùng nêu. Một lượt thì trả nguyên cờ nặng của lượt đó.
    Hàm thuần — bộ đề kiểm trực tiếp."""
    heavy = [[f for f in flags if f["severity"] == "NANG"] for flags in votes]
    if not heavy:
        return []
    return [f for f in heavy[0]
            if all(any(same_passage(f["quote"], g["quote"]) for g in other)
                   for other in heavy[1:])]


def load_lesson_checks(path: Path = LESSON_CHECKS_FILE) -> list[dict]:
    """Sổ đăng ký phép kiểm của bài học đã lặp lại. Sổ hỏng thì không kiểm gì (fail open)."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _lesson_verdict(out: str | None) -> dict | None:
    found = re.search(r"\{.*\}", out or "", re.DOTALL)
    try:
        data = json.loads(found.group(0)) if found else None
    except ValueError:
        return None
    return data if isinstance(data, dict) and isinstance(data.get("vi_pham"), bool) else None


def lesson_checks(reply: str, call_llm, checks: list[dict] | None = None,
                  prompts: list[str] | None = None, known: frozenset[str] = frozenset()) -> list[dict]:
    """Chạy các phép kiểm của bài học đã lặp. Phép kiểm theo mẫu đọc kết quả của
    `gates/lint_prose.py`; phép kiểm hỏi Haiku chỉ chạy khi câu trả lời khớp điều kiện
    `khi`. Phép kiểm khai `can_cau_lenh` nhận thêm các câu lệnh của phiên và từ đã quen,
    và ghi mỗi tên model nêu thành một dòng. Trả mỗi chỗ vi phạm một dict
    {id, che_do, mo_ta, quote}."""
    checks = load_lesson_checks() if checks is None else checks
    lint_hits = lint_prose.lint(reply) if any(c["loai"] == "mau" for c in checks) else []
    found = []
    for c in checks:
        if c["loai"] == "mau":
            found += [{"id": c["id"], "che_do": c["che_do"], "mo_ta": c["mo_ta"], "quote": h["quote"]}
                      for h in lint_hits if h["kind"] == c["lint_kind"]]
        elif re.search(c.get("khi") or "$^", reply[-1500:]):
            question = c["cau_hoi"] + (session_block(prompts or [], known) if c.get("can_cau_lenh") else "")
            v = _lesson_verdict(call_llm(LESSON_PROMPT.format(question=question, reply=reply[:MAX_CHARS])))
            if v and v["vi_pham"]:
                names = [str(n)[:300] for n in v["ten"] if str(n).strip()][:MAX_NAMES] \
                    if isinstance(v.get("ten"), list) else []
                found += [{"id": c["id"], "che_do": c["che_do"], "mo_ta": c["mo_ta"], "quote": q}
                          for q in names or [str(v.get("doan") or "")[:300]]]
    return found


def _lesson_block_message(hits: list[dict], in_suite: bool) -> str:
    lines = [f"- «{h['quote']}» — {h['mo_ta']}" for h in hits]
    head = ("Câu trả lời vừa gửi lặp lại lỗi đã có bài học và phép kiểm. Viết lại ĐÚNG các "
            "đoạn sau. ")
    if in_suite:
        how = "Gửi lại TOÀN BỘ câu trả lời với các đoạn đó đã sửa; không xin lỗi:\n"
    else:
        how = ("CHỈ gửi các đoạn đã viết lại, mỗi đoạn mở đầu bằng dòng \"Viết lại đoạn:\" kèm vài "
               "chữ đầu của đoạn cũ; không gửi lại cả câu trả lời, không xin lỗi:\n")
    return head + how + "\n".join(lines)


def run(data: dict, call_llm=_call_llm, log_path: Path = LOG_FILE,
        parallel: bool = True) -> tuple[int, str]:
    """Trả (mã thoát, lời nhắn). Mã 2 = chặn kết lượt, lời nhắn đi ra stderr.

    Model đọc `VOTES` lượt cùng lúc với cùng một lời dặn. Chỉ đoạn mà mọi lượt cùng
    xếp vào mức nặng mới chặn. Lý do: đo ngày 10/12/2026, quyết từ một lượt thì 19
    trên 40 câu trả lời đổi giữa chặn và không chặn khi chạy lại."""
    if not hook_switch.enabled(HOOK_ID) or os.environ.get(CHILD_ENV):
        return 0, ""
    if data.get("stop_hook_active"):
        return 0, ""
    in_suite = os.environ.get(SUITE_ENV) == "1"
    if os.environ.get("CLAUDE_CODE_SESSION_ATTENDED") == "0" and not in_suite:
        return 0, ""                       # phiên tự động không người: không chặn việc máy
    # Claude Code bản mới đưa thẳng câu trả lời cuối qua stdin; có thì dùng, vì lúc hook
    # chạy bản ghi cuối có thể chưa kịp xuống file transcript.
    reply = str(data.get("last_assistant_message") or "").strip() \
        or last_reply(data.get("transcript_path", ""))
    started = time.monotonic()
    registry = load_lesson_checks()
    lessons = lesson_checks(reply, call_llm, [c for c in registry if c["loai"] == "mau"])
    blocking = [h for h in lessons if h["che_do"] == "chan"]
    if blocking:
        # Phép kiểm của bài học lặp chặn ở mọi chế độ: Giám đốc đã duyệt chặn cho từng phép kiểm.
        _log(log_path, {
            "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "session": str(data.get("session_id", ""))[:8], "chars": len(reply),
            "blocked": True, "seconds": round(time.monotonic() - started, 1),
            "lesson_checks": lessons})
        return 2, _lesson_block_message(blocking, in_suite)
    if len(reply) < MIN_CHARS:
        if lessons:
            _log(log_path, {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                            "session": str(data.get("session_id", ""))[:8], "chars": len(reply),
                            "blocked": False, "lesson_checks": lessons})
        return 0, ""

    prompts, known = user_prompts(data.get("transcript_path", "")), known_words()
    text = build_prompt(reply, known, prompts[-1] if prompts else "")
    try:
        n_votes = max(1, int(os.environ.get(VOTES_ENV, VOTES)))
    except ValueError:
        n_votes = VOTES
    asked = [c for c in registry if c["loai"] == "haiku"]
    # Câu hỏi Haiku của bài học lặp chạy song song với các lượt đọc chung, không cộng thêm giờ chờ.
    if parallel and n_votes > 1:
        with ThreadPoolExecutor(max_workers=n_votes + 1) as pool:
            asked_future = pool.submit(lesson_checks, reply, call_llm, asked, prompts, known)
            outs = list(pool.map(call_llm, [text] * n_votes))
            lessons += asked_future.result()
    else:
        outs = [call_llm(text) for _ in range(n_votes)]
        lessons += lesson_checks(reply, call_llm, asked, prompts, known)
    votes = [parse_flags(out) for out in outs]
    answered = sum(out is not None for out in outs)
    # Thiếu một lượt thì không đủ căn cứ để chặn: cho qua, sổ vẫn ghi.
    heavy = confirmed_heavy(votes) if answered == n_votes else []
    flags = votes[0]
    one_vote = sum(1 for fl in votes for f in fl if f["severity"] == "NANG"
                   and not any(same_passage(f["quote"], h["quote"]) for h in heavy))
    n_light = sum(1 for f in flags if f["severity"] != "NANG")
    count_only = os.environ.get(MODE_ENV, "count").strip().lower() != "block"
    lesson_block = [h for h in lessons if h["che_do"] == "chan"]
    blocked = (bool(heavy) and not count_only) or bool(lesson_block)
    _log(log_path, {
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "session": str(data.get("session_id", ""))[:8],
        "chars": len(reply), "answered": answered, "votes": n_votes,
        "n_heavy": len(heavy), "n_heavy_one_vote": one_vote, "n_light": n_light,
        "blocked": blocked, "seconds": round(time.monotonic() - started, 1),
        "flags": flags, "confirmed": heavy, "lesson_checks": lessons,
    })
    if not blocked:
        return 0, (f"[qnos-harness] {HOOK_ID}: đã đọc lại {n_votes} lượt — {len(heavy)} đoạn "
                   f"mọi lượt cùng nêu nặng · {one_vote} đoạn chỉ một lượt nêu nặng · "
                   f"{n_light} cờ nhẹ")
    if lesson_block:
        return 2, _lesson_block_message(lesson_block, in_suite)
    lines = [f"- «{f['quote']}» — {f['reason']}" for f in heavy]
    head = ("Người đọc lại không hiểu được các đoạn sau trong câu trả lời vừa gửi. "
            "Viết lại ĐÚNG các đoạn đó thành câu đủ chủ ngữ và động từ, nói rõ ai làm "
            "gì với cái gì, giải nghĩa từ riêng ngay tại chỗ. ")
    if in_suite:
        # Máy chấm chỉ đọc câu trả lời cuối của phiên, nên phải nhận cả bài đã sửa.
        how = ("Gửi lại TOÀN BỘ câu trả lời với các đoạn đó đã sửa, giữ nguyên phần "
               "còn lại; không xin lỗi, không kể lại việc sửa:\n")
    else:
        how = ("Câu trả lời cũ vẫn đang hiện trên màn hình, nên CHỈ gửi các đoạn đã viết "
               "lại, mỗi đoạn mở đầu bằng dòng \"Viết lại đoạn:\" kèm vài chữ đầu của đoạn "
               "cũ; không gửi lại cả câu trả lời, không xin lỗi, không kể lại việc sửa:\n")
    return 2, head + how + "\n".join(lines)


def main() -> None:
    code, msg = run(hook_switch.read_stdin())
    if msg:
        print(msg, file=sys.stderr if code else sys.stdout)
    sys.exit(code)


if __name__ == "__main__":
    main()
