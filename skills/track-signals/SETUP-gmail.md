# Setup Gmail cho Signal Brief (Gmail API + refresh token, đọc-only)

> Làm MỘT LẦN. Sau đó `run.sh` headless đọc email mãi, không cần đăng nhập lại.
> Scope duy nhất: `gmail.readonly` — chỉ đọc, không gửi/xoá/sửa được gì.

## Phần A — Google Cloud Console (anh tự làm, ~10 phút)

Vào https://console.cloud.google.com

1. **Tạo project:** thanh trên → **Create project** → tên `track-signals` → Location để **No organization** → Create → chọn project vừa tạo (project picker góc trái).
2. **Bật Gmail API:** ô Search gõ `Gmail API` → mở **Gmail API** → **Enable**.
3. **OAuth consent screen** (menu trái: *APIs & Services → OAuth consent screen*, hoặc *Google Auth Platform*):
   - User type: **External** → Create.
   - App name `Signal Brief`; support email + developer email = email của anh → Save & Continue.
   - Scopes: bỏ qua (Save & Continue) — scope set trong code.
   - **Test users: THÊM chính email của bạn** (địa chỉ Gmail/Workspace sẽ được đọc) → Save & Continue.
   - ⚠️ **Quan trọng — tránh token hết hạn 7 ngày:** app ở trạng thái **Testing** + scope nhạy cảm → refresh token **hết hạn sau 7 ngày**. Để chạy "vĩnh viễn": sau khi test OK, vào lại consent screen → **Publish app → In production** (unverified vẫn dùng được cho cá nhân, chỉ hiện cảnh báo "chưa xác minh" lúc consent — bấm *Advanced → Go to app*). Production → refresh token không hết hạn.
4. **Tạo OAuth client:** *APIs & Services → Credentials → Create credentials → OAuth client ID*:
   - Application type: **Desktop app** → name `track-signals-desktop` → Create.
   - Popup hiện ra → **Download JSON**.
5. **Đặt file:** đổi tên file tải về thành `credentials.json`, đặt vào thư mục secret ngoài repo:
   `~/.config/qnos/track-signals/credentials.json`

Báo Claude khi xong bước 5.

## Phần B — Consent một lần (Claude chạy cùng anh)

```
cd "$HOME/Projects/qnos-harness/skills/track-signals"
.venv/bin/python gmail_auth.py
```
→ mở trình duyệt → chọn tài khoản → (nếu hiện "chưa xác minh": Advanced → Go to app) → Allow.
→ tạo ra `token.json`. Xong.

## Kiểm tra
```
.venv/bin/python gmail_fetch.py --newer-than 2d --max 20 --output /tmp/gmail.json
```
Thấy `OK → /tmp/gmail.json (N mục)` là chạy được.

## Bảo mật
- `credentials.json` + `token.json` = bí mật, đã có trong `.gitignore` — KHÔNG commit.
- Thu hồi bất cứ lúc nào: https://myaccount.google.com/permissions → xoá "Signal Brief".
