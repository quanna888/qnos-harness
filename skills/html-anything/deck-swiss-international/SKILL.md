---
name: deck-swiss-international
zh_name: "瑞士国际主义 Deck"
en_name: "Swiss International Deck"
emoji: "🟦"
description: "16-column grid + single saturated accent + 22 locked layouts (Klein Blue / Lemon / Mint / Safety Orange)"
category: slides
scenario: marketing
aspect_hint: "16:9 horizontal swipe"
featured: 50
recommended: 2
tags: ["swiss", "grid", "international", "ikb", "editorial", "facts"]
example_id: sample-swiss-international
example_name: "Swiss International · Product Roadmap"
example_format: markdown
example_tagline: "Klein Blue IKB + 16-column grid"
example_desc: "Preview of S01 Cover + S06 KPI Tower — full-bleed IKB title and 4-column KPI bars"
example_source_url: "https://github.com/op7418/guizang-ppt-skill"
example_source_label: "op7418/guizang-ppt-skill"
source: "https://github.com/nexu-io/html-anything/tree/d23337a/src/lib/templates/skills/deck-swiss-international"
installed: 2026-05-18
---

[Template: Swiss International Deck]
[Intent] Express facts, products, analyses, and methodologies. Extremely calm, rational, academic — no hand-drawn marks, no grain, no ornamentation. Inspired by op7418/guizang-ppt-skill Style B.

[Themes] **Pick exactly ONE of the four below — no mixing, no hex edits**:
- 🔵 **Klein Blue (IKB)** — accent `#002FA7`, paper `#fafaf8`, ink `#0a0a0a`. Business / AI / design contexts.
- 🟡 **Lemon Yellow** — accent `#FFD500`, paper `#f7f5ee` (cream), ink `#0a0a0a`. Youth / retail / sports. Text must be black (never white).
- 🟢 **Lemon Green / Neon** — accent `#C5E803`, paper `#f7f5ee`, ink `#0a0a0a`. Sustainability / tech startups / Gen-Z brands. Text must be black.
- 🟠 **Safety Orange** — accent `#FF6B35`, paper `#f7f5ee`, ink `#0a0a0a`. Industrial / automotive / emergency messaging. Text white + bold ≥ 600.

[Layout — 22 reusable layout pool. No new layouts, no modifications; **number of slides is driven by content**, cover the user's content fully (short content starts at 6-10 slides, long content far exceeds that — the same layout may repeat across sections)]
- **S01 Cover** — full-bleed accent + ASCII breathing dot matrix + reversed-out title + metadata chrome (date / № / topic).
- **S02 Vertical Timeline** — left dashed axis + dots; right nodes = year + KPI + description.
- **S03 Statement** — 9.6vw centered display + large left whitespace + bottom hairline + footnotes.
- **S04 Six Cells** — 2×3 grid, each cell: icon + number + short title + one-line description.
- **S05 Three Sub-cards** — left hero title + 3 horizontally stacked grey cards on the right.
- **S06 KPI Tower** — 4-column variable-height blue bars; icon on top; big number + label at the base.
- **S07 H-Bar Chart** — horizontal ranking bars, width reflects data, value labeled at the end.
- **S08 Duo Compare** — vertical divider; Before on left / After on right.
- **S09 Closing Manifesto** — left IKB block + ASCII dot matrix + manifesto; right white panel + 3 bullets.
- **S10 Dot Matrix Statement** — centered manifesto + corner geometric dot / ring matrices.
- **S11 Horizontal Timeline** — top headline, central hairline axis, evenly spaced nodes, step names below.
- **S12 Manifesto + Ink Banner** — upper headline + explanation; lower full-width ink banner + reversed-out caption.
- **S13 Three Forces Cards** — left ink hero block; right 3 grey cards, each: big number + text.
- **S14 Loop Diagram** — left numbered steps; right SVG concentric rings; center "LOOP" label.
- **S15 Image Matrix + Hero Stat** — 4×3 equal-height tiles (12 items) + bottom summary big number + label.
- **S16 Multi-card Brief** — 3×2 micro cards; main copy top-left, footnote bottom-right, one card accent-highlighted.
- **S17 System Diagram** — left headline + 3 paragraphs; right SVG three concentric circles + external labels.
- **S18 Why Now** — 3 columns, each: category label + headline + description + bottom number (last column accent).
- **S19 Four Cards** — top accent hairline + headline + 4 equal-width cards (meta / title / body).
- **S20 Stacked KPI Ledger** — vertical rows + hairline dividers; big number left / label middle / icon right.
- **S21 Tech Spec Sheet** — title block left / 3 KPI hairlines middle / variable bars right / data row bottom.
- **S22 Image Hero** — top 60% full-bleed image with white title block overlay; bottom 40% explanation + 3 KPI columns.

[Design details — absolute rules]
- **Square corners only**: `border-radius: 0` everywhere. Any rounded corner = immediate violation.
- **1px hairline borders**, black or accent; no shadows, no gradients, no blur.
- **16-column grid**: `grid-template-columns: repeat(16, 1fr); gap: 0`.
- **Typography**: Inter Tight (Latin display) / Inter (body) / Noto Sans SC (Chinese) / JetBrains Mono (data). No serifs, no decorative fonts.
- **Extreme size contrast**: cover uses 9.6vw display, body 14-16px, label 11px uppercase letter-spacing 0.08em.
- **Keyboard ← / → navigation + hash sync**; fixed chrome: `№N/N` bottom-right, topic label bottom-left.
- **No fabrication**: numbers must come from user input; bar heights = real data proportionally.
- Output as a single HTML file with no external image URLs; decorative geometry (ASCII matrix / concentric rings) uses pure CSS or inline SVG.
