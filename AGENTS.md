# AstralGram — coding agent instructions

These instructions apply to the whole repository and all platform subprojects.

## Before changing code
1. Read the relevant platform build guide and implementation status under `docs/`.
2. Inspect the owning module and its tests before editing. Treat `vendor/*` as pinned upstream submodules: do not rewrite their history or change their pins unless the task explicitly requires it.
3. Identify the existing API, protocol, and shared contract before adding a duplicate abstraction. Prefer the established MTProto/OpenGram path and existing adapters.
4. State the smallest plan that can be validated. Keep changes scoped to the requested behavior.

## Engineering rules
- Preserve existing behavior unless a change is required and covered by tests.
- Prefer the standard library and native platform APIs. Add a dependency only when it removes more complexity than it adds.
- Do not introduce speculative abstraction layers, generic frameworks, duplicated state, or premature caching.
- For performance work, measure first, record the baseline, profile the real hot path, change one bottleneck, and compare the same workload afterward.
- Optimize startup, network round-trips, memory, rendering, and bundle size only where evidence identifies a cost. Avoid memoization and concurrency changes without profiling.
- Never hide errors, use empty catch blocks, or report a test as passing unless it was actually run.
- Add a focused regression test for every bug fix. Prefer deterministic tests and explicit timeouts.
- Keep secrets out of source, logs, screenshots, and workflow artifacts. Use environment variables or GitHub Actions secrets.
- Make scripts idempotent and safe to re-run. Avoid destructive cleanup unless the target is narrowly scoped and verified.

## UI and UX work
- For every UI-facing task, use the `ui-ux-pro-max` skill in `.agents/skills/ui-ux-pro-max/`.
- Search the bundled design data for the actual product, platform, and detected stack before choosing colors, typography, layout, or motion.
- Maintain one coherent AstralGram design system across Desktop, Web, Android, and iOS, while respecting native platform conventions.
- Check keyboard navigation, focus visibility, semantic labels, contrast, responsive reflow, touch targets, loading/empty/error states, and reduced-motion behavior.
- Do not use emoji as interface icons. Prefer the existing icon library or accessible vector assets.

## Debugging and verification
1. Reproduce the failure and capture the exact command, error, platform, and version.
2. Trace the failing path to its source; do not patch symptoms or disable checks to obtain a green build.
3. Add a regression test, apply the narrowest fix, then run the targeted test.
4. Run the relevant platform checks and inspect the final diff.
5. Report exact commands and results. Distinguish passed, failed, skipped, and not-run checks.

## Simplification
Use the installed Ponytail/code-simplification guidance when available. Remove dead code, redundant wrappers, unused dependencies, and unnecessary configuration only when behavior is preserved and tests support the change.

## Platform boundaries
- Android/iOS/Desktop/Web are separate native clients; shared contracts do not imply shared UI implementation.
- iOS build/runtime verification requires macOS and Xcode.
- Windows Desktop verification requires the pinned project's supported Qt/MSVC toolchain.
- OpenGram Server build requirements must be read from its pinned source and build guide; do not assume the local Go version is sufficient.
- A successful static check is not an end-to-end login, messaging, payments, gift, or TON verification.
