---
name: markitdown
description: Convert PDF / DOCX / PPTX / XLSX / HTML / image / audio / YouTube → Markdown bằng Microsoft MarkItDown. Local-only, dùng venv riêng. Pipe ra stdout hoặc ghi file để Claude đọc tiếp.
type: integration
status: ready
version: 0.1.5
upstream: https://github.com/microsoft/markitdown
license: MIT
---

# MarkItDown — Local file → Markdown

Microsoft MarkItDown là utility convert nhiều định dạng file → Markdown để feed LLM. Skill này wrap nó vào venv local, không động đến Python system, không cần MCP.

## Khi nào dùng

- ✅ Có file `.pdf` / `.docx` / `.pptx` / `.xlsx` / `.html` / `.epub` / `.csv` / `.json` cần đọc nội dung text → Claude tổng hợp / extract / tóm tắt.
- ✅ Báo cáo tháng dạng `.pptx` (TTCN) cần convert sang Markdown để vào pipeline báo cáo.
- ✅ File audio cần transcript (cần `ffmpeg` — xem Setup).
- ✅ YouTube URL muốn lấy transcript.
- ✅ Image cần OCR + EXIF metadata.

## Khi nào KHÔNG dùng

- ❌ File text gốc (.md, .txt) — `Read` trực tiếp.
- ❌ Google Sheet — dùng MCP `googlesheets_*` thay vì export ra xlsx rồi convert.
- ❌ Google Doc — export PDF rồi convert chỉ để bí (mất link, mất comment); ưu tiên `Google_Drive__read_file_content` MCP nếu có.
- ❌ Cần fidelity layout cao (slide với position chính xác) — MarkItDown flatten về text.

## Kiến trúc

```
File local (.pdf / .pptx / .docx / ...)
        │
        ▼
./convert.sh <input> [output]        ← wrapper
        │
        ▼
.venv/bin/markitdown                 ← Microsoft MarkItDown 0.1.5
  (Python 3.13 venv, isolated)
        │
        ▼
Markdown → stdout hoặc file
        │
        ▼
Claude Read file / tổng hợp tiếp
```

## Setup (đã chạy sẵn — chỉ tham khảo nếu reinstall)

```bash
cd "QN OS/.claude/skills/markitdown"
/opt/homebrew/bin/python3.13 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install 'markitdown[all]'
chmod +x convert.sh
```

### Optional system deps

| Tính năng | Cần | Cách cài |
|---|---|---|
| Convert audio (.mp3/.wav/.m4a) | `ffmpeg` | `brew install ffmpeg` |
| OCR image (tiếng Việt nâng cao) | mặc định đã có — Tesseract built-in qua `azure-ai-...` nếu cài | xem MarkItDown docs |
| YouTube transcript | `youtube-transcript-api` (đã có trong `[all]`) | — |

Hiện tại `ffmpeg` **chưa cài** — audio convert sẽ fail cho đến khi `brew install ffmpeg`. PDF / Office / image / YouTube vẫn hoạt động.

## Cách dùng

### 1. Một file → stdout

```bash
./convert.sh /path/to/file.pdf
```

### 2. Một file → ghi file

```bash
./convert.sh "/path/to/report.pptx" "/path/to/output.md"
```

### 3. Convert vào vault (ví dụ: báo cáo tháng cũ)

```bash
./convert.sh \
  "../../03 Projects/Quản lý TTCN/03 Monthly Reports/TTCN_Bao_cao_hoat_dong_TTCN_KQ_Tháng_032026_KH_Thang_04_2026_3.pptx" \
  "../../03 Projects/Quản lý TTCN/03 Monthly Reports/(C) 2026-03 — pptx-extracted.md"
```

### 4. YouTube URL

```bash
./convert.sh "https://www.youtube.com/watch?v=XXXXX" out.md
```

### 5. Python API trực tiếp (skill khác cần lib)

```python
import subprocess
result = subprocess.run(
    ["./QN OS/.claude/skills/markitdown/.venv/bin/python", "-c",
     "from markitdown import MarkItDown; "
     "print(MarkItDown().convert('input.pdf').text_content)"],
    capture_output=True, text=True
)
```

## Workflow chuẩn cho Claude

Khi user paste 1 file (PDF/PPTX/...) hoặc reference path:

```
1. Check ext có support (.pdf .docx .pptx .xlsx .html .epub .csv .json .xml .zip .png .jpg .mp3 .wav)
2. Determine output path:
   - Nếu user nói "extract" / "đọc nội dung" → output stdout, đọc tiếp
   - Nếu user nói "save" / "lưu vào vault" → output file `(C) <slug>.md`
3. Run: ./convert.sh "<input>" "<output>"
4. Đọc output, summary / phân tích theo yêu cầu
5. Nếu output file lưu vào vault → gắn prefix `(C)` (file Claude-generated)
```

## Output quality — biết trước hạn chế

| Input | Quality | Note |
|---|---|---|
| PDF text-based | ⭐⭐⭐⭐ | Tốt, giữ heading + list |
| PDF scanned (image) | ⭐⭐ | OCR cơ bản, dấu Việt có thể lệch |
| DOCX | ⭐⭐⭐⭐⭐ | Format chuẩn |
| PPTX | ⭐⭐⭐ | Mất layout, giữ text + speaker note |
| XLSX | ⭐⭐⭐⭐ | Table → Markdown table |
| HTML | ⭐⭐⭐⭐⭐ | Tốt nhất |
| Image OCR | ⭐⭐ | Latin OK, Vietnamese diacritics hên xui |
| Audio | ⭐⭐⭐ | Cần ffmpeg, transcript Whisper-ish |
| YouTube | ⭐⭐⭐⭐ | Lấy từ caption gốc — bị cap nếu video không có caption |

→ Với báo cáo TTCN bằng `.pptx`/`.pdf` Việt: chấp nhận text-only, không phải reproduction. Nếu cần fidelity → giữ file gốc trong `10 Attachments/` + Markdown extract bên cạnh để search được.

## Failure modes

| Triệu chứng | Nguyên nhân | Fix |
|---|---|---|
| `venv not found` | `.venv/` bị xoá | Re-run Setup block |
| `Couldn't find ffmpeg` warning | audio convert | `brew install ffmpeg` |
| Output rỗng cho PDF scanned | OCR yếu cho file ảnh tiếng Việt | Try `tesseract` standalone, hoặc claude vision đọc trực tiếp |
| `markitdown: command not found` khi gọi venv | install fail | `.venv/bin/pip install 'markitdown[all]' --force-reinstall` |
| PPTX missing speaker notes | upstream bug đôi khi | check version `.venv/bin/markitdown --version` ≥ 0.1.5 |

## Maintenance

- Update version: `cd "QN OS/.claude/skills/markitdown" && .venv/bin/pip install -U 'markitdown[all]'`
- Bump version trong frontmatter SKILL.md sau update.
- `.venv/` đã `.gitignore` — không vào git nếu vault có git.

## Files

```
.claude/skills/markitdown/
├── SKILL.md           ← bạn đang đọc
├── convert.sh         ← wrapper CLI
├── .gitignore         ← exclude .venv
└── .venv/             ← Python 3.13 + markitdown[all] (gitignored)
```
