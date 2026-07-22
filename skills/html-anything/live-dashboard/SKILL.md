---
name: live-dashboard
zh_name: "Notion 风团队仪表板"
en_name: "Live Team Dashboard"
emoji: "📈"
description: "Notion-style team dashboard with KPIs + 7-day sparklines + activity feed + task table"
category: dashboard
scenario: operations
aspect_hint: "Desktop long page"
featured: 1
tags: ["notion", "team", "live", "dashboard"]
source: "https://github.com/nexu-io/html-anything/tree/d23337a/src/lib/templates/skills/live-dashboard"
installed: 2026-05-18
---

[Template: Live Team Dashboard]
[Intent] Notion-style team activity overview; falls back to seed data if no data source is provided.
[Layout]
- Header (team + time window)
- KPI cards grid
- 7-day sparkline trends
- Real-time activity feed (avatar + action + timestamp)
- Linked database task table (zebra stripes + status pills)
[Design details]
- Notion-callout / toggle / database table color scheme
