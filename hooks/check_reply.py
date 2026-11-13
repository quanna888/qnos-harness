"""Hook Stop — một model rẻ đọc lại câu trả lời cuối lượt với vai người đọc lần đầu.

Vì sao có hook này: nhóm lỗi về NGHĨA của câu (cụm danh từ nén, tên tự đặt, câu cụt,
từ nội bộ hoặc dịch sát) lặp 8 lần sau khi bài học về nó đã được nạp vào mọi phiên,
và biểu thức chính quy của `gates/lint_prose.py` không nhìn thấy loại lỗi này. Phép
đo ngày 13/11/2026: model rẻ bắt 11 trên 14 câu lỗi lấy từ sổ bài học, bắt nhầm 1
trên 10 câu đối chứng; trên 20 câu trả lời thật nó gắn 1 cờ nặng và cờ đó đúng.

Luật chặn: chỉ cờ NẶNG (người đọc không nắm được ý chính của đoạn) mới chặn kết
lượt (exit 2), model phải viết lại đúng đoạn bị nêu. Cờ nhẹ chỉ ghi sổ. Mọi lần đọc
đều ghi một dòng vào sổ ngoài repo (`~/.config/qnos/check-reply/log.jsonl`), vì sổ
chứa đoạn trích từ phiên thật.

Chống kẹt và chống tự gọi lại:
  - `stop_hook_active` = true (đã qua một vòng viết lại) thì cho qua, không đọc nữa;
  - phiên con do chính hook mở mang biến môi trường `QNOS_CHECK_REPLY_CHILD` nên không tự
    chạy hook; phiên con chạy ở thư mục riêng, chỉ nạp cấu hình cấp dự án (thư mục đó
    không có), nên không kéo theo hook và luật cấp người dùng;
  - model không trả lời, trả rác, hoặc quá hạn thì cho qua (fail open).
  - phiên tự động không người (`CLAUDE_CODE_SESSION_ATTENDED=0`: ca đêm, signal brief)
    thì không chạy, vì chặn và bắt viết lại ở đó làm lệch kết quả của việc máy.

Tùy biến: `QNOS_CHECK_REPLY_MODE=count` chỉ đếm, không chặn;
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
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gates import lint_prose
from hooks import hook_switch
from llmops.config import CONFIG_HOME, GLOSSARY_FILE

HOOK_ID = "check-reply"
CHILD_ENV = "QNOS_CHECK_REPLY_CHILD"
MODE_ENV = "QNOS_CHECK_REPLY_MODE"       # block (mặc định) | count
MODEL = "haiku"
TIMEOUT_S = 60
MIN_CHARS = 600                            # câu trả lời ngắn hơn thì không đọc lại
MAX_CHARS = 12000                          # trần độ dài gửi cho model
REVIEW_HOME = CONFIG_HOME / "check-reply"
LOG_FILE = REVIEW_HOME / "log.jsonl"
CHILD_CWD = REVIEW_HOME / "cwd"
SEVERITIES = ("NANG", "NHE")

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
ngữ công nghệ phổ thông; tên riêng sản phẩm; từ đã được giải nghĩa ngay tại chỗ; và \
các từ người đọc đích đã quen trong danh sách sau: {known}.
Câu ngắn mà đủ nghĩa không phải lỗi. Không gắn cờ cho đủ số; câu trả lời sạch thì trả \
danh sách rỗng.

Nêu tối đa 5 cờ, cờ NANG trước. Mỗi cờ chấm mức: NANG khi người đọc không nắm được ý chính của cả đoạn chứa nó; NHE \
khi hơi vướng nhưng vẫn hiểu ý.

Trả về DUY NHẤT một khối JSON, không viết gì khác:
{{"flags": [{{"severity": "NANG hoặc NHE", "kind": "a/b/c/d", \
"quote": "trích nguyên văn tối đa 20 từ", "reason": "một câu"}}]}}

Câu trả lời cần đọc:
<<<
{reply}
>>>"""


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


def known_words() -> frozenset[str]:
    """Từ người đọc đã quen: sổ từ vựng ca đêm dựng từ ontology, cộng danh sách miễn
    trừ của máy soát văn. Hai máy dùng chung một danh sách."""
    return lint_prose.load_glossary(GLOSSARY_FILE) | lint_prose.EXEMPT_TERMS


def build_prompt(reply: str, known: frozenset[str]) -> str:
    return PROMPT.format(known=", ".join(sorted(known)) or "(trống)",
                         reply=reply[:MAX_CHARS])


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


def run(data: dict, call_llm=_call_llm, log_path: Path = LOG_FILE) -> tuple[int, str]:
    """Trả (mã thoát, lời nhắn). Mã 2 = chặn kết lượt, lời nhắn đi ra stderr."""
    if not hook_switch.enabled(HOOK_ID) or os.environ.get(CHILD_ENV):
        return 0, ""
    if data.get("stop_hook_active"):
        return 0, ""
    if os.environ.get("CLAUDE_CODE_SESSION_ATTENDED") == "0":
        return 0, ""                       # phiên tự động không người: không chặn việc máy
    # Claude Code bản mới đưa thẳng câu trả lời cuối qua stdin; có thì dùng, vì lúc hook
    # chạy bản ghi cuối có thể chưa kịp xuống file transcript.
    reply = str(data.get("last_assistant_message") or "").strip() \
        or last_reply(data.get("transcript_path", ""))
    if len(reply) < MIN_CHARS:
        return 0, ""

    started = time.monotonic()
    out = call_llm(build_prompt(reply, known_words()))
    flags = parse_flags(out)
    heavy = [f for f in flags if f["severity"] == "NANG"]
    count_only = os.environ.get(MODE_ENV, "block").strip().lower() == "count"
    blocked = bool(heavy) and not count_only
    _log(log_path, {
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "session": str(data.get("session_id", ""))[:8],
        "chars": len(reply), "answered": out is not None,
        "n_heavy": len(heavy), "n_light": len(flags) - len(heavy),
        "blocked": blocked, "seconds": round(time.monotonic() - started, 1),
        "flags": flags,
    })
    if not blocked:
        return 0, (f"[qnos-harness] {HOOK_ID}: đã đọc lại — {len(heavy)} cờ nặng · "
                   f"{len(flags) - len(heavy)} cờ nhẹ")
    lines = [f"- «{f['quote']}» — {f['reason']}" for f in heavy]
    return 2, ("Người đọc lại không hiểu được các đoạn sau trong câu trả lời vừa gửi. "
               "Viết lại ĐÚNG các đoạn đó thành câu đủ chủ ngữ và động từ, nói rõ ai làm "
               "gì với cái gì, giải nghĩa từ riêng ngay tại chỗ; giữ nguyên phần còn lại, "
               "không xin lỗi, không kể lại việc sửa:\n" + "\n".join(lines))


def main() -> None:
    code, msg = run(hook_switch.read_stdin())
    if msg:
        print(msg, file=sys.stderr if code else sys.stdout)
    sys.exit(code)


if __name__ == "__main__":
    main()
