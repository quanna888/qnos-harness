---
name: html-anything
description: Convert .md content into a polished single-file HTML page using one of 13 curated templates (dashboards, reports, decks, docs). Use when the user asks to generate, render, or convert markdown into a styled HTML view, slide deck, or visual report.
category: router
installed: 2026-05-18
source: https://github.com/nexu-io/html-anything
pinned_commit: d23337ae3ba5fbda94da6aecde5ba75e2eaeca40
---

# html-anything — router

When the user asks to convert .md → HTML, generate an HTML dashboard / report / deck, or render a visual page from notes:

1. Pick the matching template from the table below (by use case, not by name).
2. Read `<template>/SKILL.md` for the layout rules and design constraints.
3. Read `<template>/example.html` as visual reference for styling, spacing, and CSS conventions (the example may contain Chinese placeholder copy — that's reference content only, ignore semantics).
4. Generate the output HTML as a single self-contained file (inline CSS, CDN-loaded JS for charts).
5. Save with the `(C)` prefix convention in the relevant project folder.

## Template index

### Dashboards & reports
| Template | Use for | Key style |
|---|---|---|
| `dashboard` | Admin / analytics single page | Fixed sidebar + KPI grid + 1-2 charts |
| `live-dashboard` | Team activity overview | Notion-style + sparklines + activity feed |
| `data-report` | CSV / Excel / JSON → visual report | KPI cards + Chart.js + insights |
| `finance-report` | Quarterly P&L / financial summary | Masthead + revenue/burn charts + P&L table |

### Documents
| Template | Use for | Key style |
|---|---|---|
| `meeting-notes` | Meeting minutes | Title bar + agenda + decisions + action items |
| `pm-spec` | PRD / product spec | Status pill + problem/scope/stories/rollout |
| `eng-runbook` | On-call runbook | Service overview + alerts + copy-pasteable commands |

### Slide decks (16:9 horizontal swipe, ← / → navigation)
| Template | Use for | Key style |
|---|---|---|
| `weekly-update` | Team weekly status | 6-8 pages: shipped / in-flight / blocked / metrics |
| `deck-pitch` | Investor / leadership pitch | 10 pages, white + blue-purple hero, $X.XM ask |
| `deck-tech-sharing` | Internal eng share / conference talk | GitHub-dark + JetBrains Mono + code blocks |
| `deck-swiss-international` | Formal report to upper management | 16-col grid, Klein Blue IKB, 22 locked layouts, zero rounded corners |
| `deck-course-module` | Training / workshop (AI Agent Factory) | Warm-paper + Playfair + persistent objectives + MCQ |
| `deck-presenter-mode` | Live speaking with cue cards | tokyo-night + word-for-word notes + teleprompter popup |

## Picking guide (decision tree)

- **Dashboard for ops / numbers?** → `dashboard` (admin tool style) or `live-dashboard` (Notion style) or `data-report` (CSV-driven).
- **Financial summary?** → `finance-report`.
- **Internal doc?** → `meeting-notes` (meetings), `pm-spec` (PRDs), `eng-runbook` (on-call).
- **Slide deck?** Match audience:
  - Upper management / external formal → `deck-swiss-international`
  - Investors / strategic pitch → `deck-pitch`
  - Engineering talk → `deck-tech-sharing`
  - Training delivery → `deck-course-module`
  - Speaking live with notes → `deck-presenter-mode`
  - Team status loop → `weekly-update`

## Output conventions (this vault)

- Prefix generated HTML files with `(C)` per QN OS rule. Example: `(C) 2026-05_dashboard.html`.
- Save in the relevant project folder, not in `.claude/skills/`.
- Do NOT include personal salary / income data on dashboards — only aggregated stats (see HR project CLAUDE.md sensitive-data rule).
- Headcount convention: always note "loại BGĐ" when applicable.

## Notes

- All `example.html` files have been translated to English (content strings only — HTML/CSS/JS preserved verbatim). They serve as visual + content references; treat the sample data as filler, not as truth.
- All `SKILL.md` files have been translated to English from the source repo at commit `d23337a` (2026-05-17).
- See `INSTALL.md` for the install manifest.
