---
name: data-report
zh_name: "数据可视化报告"
en_name: "Data Visualization Report"
emoji: "📊"
description: "Turn CSV/Excel/JSON data into a polished visualization report page"
category: data
scenario: finance
aspect_hint: "Desktop long page"
featured: 10
tags: ["data", "report", "chart"]
example_id: sample-data-weekly-report
example_name: "Data Report · Weekly"
example_format: csv
example_tagline: "KPI cards + Chart.js charts + tables"
example_desc: "9 months of growth data auto-rendered into a visualization report with inline Chart.js"
source: "https://github.com/nexu-io/html-anything/tree/d23337a/src/lib/templates/skills/data-report"
installed: 2026-05-18
---

[Template: Data Visualization Report]
- Header: report title + time range + data source note.
- KPI card grid: 3-5 most important metrics, each card shows value + YoY change + tiny trendline.
- Main chart area: at least 2 charts (bar / line / pie / scatter), using Chart.js or ECharts (loaded via jsdelivr CDN), data parsed from user input.
- **Charts MUST have a fixed-height container**: wrap each `<canvas>` in `<div style="position:relative;height:NNNpx">` (KPI mini-charts ~40px, main charts ~240-280px). When Chart.js is configured with `responsive:true, maintainAspectRatio:false` and the parent has no explicit height, it enters a ResizeObserver infinite loop and the chart grows endlessly until the browser hangs. **Never** rely on the `height=` attribute on the canvas itself for layout — it's only an initial value.
- Data table: excerpt of the user's raw data, using `<table>` with modern styling (zebra stripes, hover, sticky header).
- Insight block: 3-5 text insights, each starting with an emoji, like a product weekly.
- Bottom "methodology" collapsible section.
- Restrained, professional color palette: 1 accent color + neutral scale; charts use a coordinated palette.
- **Must parse and use the user's actual data** — never fabricate values.
