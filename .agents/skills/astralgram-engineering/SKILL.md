---
name: astralgram-engineering
description: Use for changes to AstralGram source code, cross-platform integration, debugging, test strategy, performance work, dependency decisions, and release verification.
---

# AstralGram Engineering

## Work loop
- Inspect the target module, pinned source revision, build guide, and nearby tests.
- Form a short hypothesis and define a reproducible check before editing.
- Make the smallest behavior-preserving change.
- Add a regression test for the discovered failure or new behavior.
- Run targeted tests first, then the narrowest relevant build/check.
- Review the diff for scope, accidental generated files, secrets, and unrelated formatting.

## Performance
- Never optimize based only on intuition. Gather a profile or repeatable baseline first.
- Track the relevant metric: cold/warm startup, CPU, allocations, memory, frame time, network request count, bundle size, or build time.
- Change one bottleneck at a time and compare identical workloads.
- Prefer algorithmic improvements, bounded work, pagination, virtualization, batching, and existing platform facilities over speculative caching or new dependencies.
- Keep telemetry free of message contents, authentication secrets, and personal data.

## Cross-platform integration
- Keep the MTProto/OpenGram contract authoritative. Do not invent incompatible REST fallbacks or duplicate RPC definitions.
- Verify serialization, auth/session lifecycle, reconnect behavior, errors, pagination, and backwards compatibility.
- Do not claim end-to-end completion based only on compile-time adapters or registration of an RPC.
- Keep platform-specific code native where the user experience or OS integration requires it.

## Tests and claims
- Every fix needs a focused test or a documented reason a test cannot be added.
- Report actual command output and environment limitations.
- Mark tests as PASS, FAIL, BLOCKED, or NOT RUN; do not infer runtime success from source inspection.
- Keep credentials in local environment variables or repository secrets, never in committed files.
