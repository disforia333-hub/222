---
name: ui-ux-pro-max
description: Use for AstralGram interface design, UI implementation, design systems, accessibility, responsive behavior, interaction design, visual reviews, and platform-specific UI polish.
---

# UI UX Pro Max — AstralGram

The pinned upstream skill and its searchable design data are in `vendor/ui-ux-pro-max-skill`.

## Required workflow
1. Detect the real implementation stack from the target module. Do not guess.
2. Search design intelligence before starting a new screen or changing global visual direction:
   - Product/style/color/typography/layout: run the design-system query.
   - UX/accessibility issue: search the `ux` domain first.
   - Stack-specific implementation: run a separate `--stack` query.
3. Read the complete matching guidance from the upstream skill where necessary.
4. Apply results within AstralGram's shared visual language and native platform conventions.
5. Validate at compact, standard, and wide viewports where applicable; test keyboard, touch, focus, reduced motion, and all loading/empty/error states.

## Commands
From the repository root:

```powershell
py -3 .\vendor\ui-ux-pro-max-skill\src\ui-ux-pro-max\scripts\search.py "messaging app desktop cross platform" --design-system -p "AstralGram"
py -3 .\vendor\ui-ux-pro-max-skill\src\ui-ux-pro-max\scripts\search.py "focus visible form validation keyboard navigation" --domain ux
py -3 .\vendor\ui-ux-pro-max-skill\src\ui-ux-pro-max\scripts\search.py "virtualized long chat list rendering" --stack react
```

Replace the stack query with the stack actually used by the target client (for example `swiftui`, `jetpack-compose`, `react-native`, `react`, `wpf`, or `winui`). Use `python` or `python3` if `py -3` is unavailable.

Do not copy a recommendation blindly: verify platform fit, current project architecture, contrast, semantics, and measured performance. The skill is advisory and must never override repository security or correctness requirements.
