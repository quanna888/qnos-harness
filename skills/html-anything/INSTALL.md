# html-anything — Install Manifest

## Source

- **Repo:** https://github.com/nexu-io/html-anything
- **Path in repo:** `src/lib/templates/skills/`
- **Pinned commit:** `d23337ae3ba5fbda94da6aecde5ba75e2eaeca40`
- **Commit date:** 2026-05-17
- **Installed:** 2026-05-18
- **Installed by:** Claude (per Director instruction)

## Scope

13 of 73 templates from the source repo, selected by use case match against QN OS workflows.

## Manifest

| Template | SKILL.md (EN) | example.html | Use case |
|---|---|---|---|
| `dashboard` | translated | original | Admin / analytics dashboard |
| `live-dashboard` | translated | original | Notion-style team dashboard |
| `data-report` | translated | original | CSV/Excel → visual report |
| `finance-report` | translated | original | Quarterly P&L / financial summary |
| `meeting-notes` | translated | original | Meeting minutes |
| `weekly-update` | translated | original | Team weekly status deck |
| `pm-spec` | translated | original | PRD / product spec |
| `eng-runbook` | translated | original | On-call runbook |
| `deck-pitch` | translated | original | Investor / leadership pitch |
| `deck-tech-sharing` | translated | original | Engineering talk |
| `deck-swiss-international` | translated | original | Formal upper-management report |
| `deck-course-module` | translated | original | Training / workshop |
| `deck-presenter-mode` | translated | original | Live speaking with notes |

## Translation policy

- `SKILL.md`: translated Chinese → English (frontmatter description + body). Original Chinese names preserved in `zh_name` field for trace.
- `example.html`: **translated Chinese → English** (content only). HTML structure, CSS, class names, hex colors, JS, and code samples preserved verbatim. Only 4 of 13 files originally contained Chinese (`data-report`, `deck-tech-sharing`, `deck-swiss-international`, `deck-presenter-mode`); the other 9 were already in English in the source repo. Originals are not retained — see `source` field in each `SKILL.md` for upstream link.

## Templates skipped (60 of 73)

Skipped on purpose — not aligned with current QN OS workflows:

- All Xiaohongshu / social card templates (`card-twitter`, `card-xiaohongshu`, `social-*`, `deck-xhs-*`)
- Editorial / consumer aesthetic decks (`deck-magazine-web`, `deck-guizang-editorial`, `deck-hermes-cyber`, `deck-graphify-dark`, `deck-replit`, `deck-safety-alert`)
- Marketing / product launch web pages (`saas-landing`, `pricing-page`, `waitlist-page`, `product-launch`, `deck-product-launch`)
- Frames / VFX / motion templates (`frame-*`, `motion-frames`, `vfx-text-cursor`, `sprite-animation`)
- Mobile-first templates (`mobile-app`, `mobile-onboarding`, `prototype-web`)
- Niche docs (`resume-modern`, `invoice`, `digital-eguide`, `kanban-board`, `team-okrs`, `hr-onboarding`)
- Generic redundant decks (`deck-simple`, `deck-obsidian-claude`, `deck-open-slide-canvas`, `deck-blueprint`, `deck-dir-key-nav`, `ppt-keynote`)

Lazy install: if a need surfaces later, install on demand from the same pinned commit (or refresh to latest).

## Refresh / update

To pull a newer version of all 13 templates from the repo:

```bash
cd ~/Projects/qnos-harness/skills/html-anything
SHA="<new-commit-sha>"
BASE="https://raw.githubusercontent.com/nexu-io/html-anything/${SHA}/src/lib/templates/skills"
for t in dashboard live-dashboard data-report finance-report meeting-notes weekly-update pm-spec eng-runbook deck-pitch deck-tech-sharing deck-swiss-international deck-course-module deck-presenter-mode; do
  curl -sfo "$t/example.html" "$BASE/$t/example.html"
  curl -sfo "$t/SKILL.md.zh" "$BASE/$t/SKILL.md"
done
# then re-translate each SKILL.md.zh → SKILL.md and remove .zh files
```

Update `pinned_commit` in `SKILL.md` and the date here when done.
