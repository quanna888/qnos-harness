---
name: deck-presenter-mode
zh_name: "演讲者模式 Deck"
en_name: "Presenter Mode Deck"
emoji: "🎤"
description: "tokyo-night default theme, T toggles 5 themes, S opens teleprompter popup"
category: slides
scenario: engineering
aspect_hint: "16:9"
featured: 26
tags: ["presenter", "notes", "teleprompter"]
source: "https://github.com/nexu-io/html-anything/tree/d23337a/src/lib/templates/skills/deck-presenter-mode"
installed: 2026-05-18
---

[Template: Presenter Mode Deck]
[Intent] Deck for speakers who fear forgetting their lines — includes word-for-word notes and a popup teleprompter.
[Layout]
- Each page has `<aside class="notes">` with a 150-300 word script
- Bottom-right small toolbar: T to cycle themes / S to open popup
- Popup: CURRENT / NEXT / SCRIPT / TIMER as four magnetic cards
[Design details]
- Default tokyo-night; 5 themes total (including light)
