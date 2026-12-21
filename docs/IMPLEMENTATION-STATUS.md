# AstralGram implementation status

Updated: 2026-12-21

This file is the delivery ledger. A source pin, compile check or mock is not counted as a production feature.

## Phase 1 — upstream source control

- [x] Pin Android, iOS, Web, gift assets and TON Connect SDK to immutable upstream commits.
- [x] Verify each Git submodule gitlink against `integrations/platform-sources.lock.json`.
- [x] Run the source-integrity check in GitHub Actions.

## Phase 2 — gift catalog ingestion foundation

- [x] Pin the separate gift-asset catalog and validate its IDs, model references and base animation/thumbnail presence.
- [x] Add regression tests for duplicate IDs, unsafe model paths and legitimate overlap between upgraded/unupgraded lifecycle categories.
- [x] Audit the supplied `official-gifts.zip` snapshot; record archive and catalog hashes/counts in `docs/official-gifts-source-audit.json`.
- [x] Add a TL-based exporter that creates one portable server gift-pack ZIP per regular gift and preserves upgrade attributes, backdrop colors, supply state and provenance.
- [x] Add an AstralGram compatibility patch for the pinned server gift-pack importer.
- [x] Apply the patch and compile the exporter in server CI.
- [ ] Run the exporter against the supplied archive and review the generated pack report.
- [ ] Import packs into a staging server and verify all 149 gift entries and 116 collectible attribute sets end-to-end.
- [ ] Add transactional import rollback and an admin approval gate before production publishing.

## Phase 3 — server commerce and TON

- [ ] Replace the current wallet RPC empty-state stubs with a server-owned TON Connect session service.
- [ ] Implement nonce challenge, TON proof verification, account binding, session revocation and replay protection.
- [ ] Verify transaction intents and chain confirmations server-side; never accept client-reported success.
- [ ] Add collectible gift transfer, resale, bid, auction settlement and expiry integration tests.
- [ ] Add collectible phone-number marketplace ownership and settlement tests.
- [ ] Verify Stars payment, refund and ledger idempotency end-to-end.

## Phase 4 — client applications

- [x] Add an Android build-time identity adapter: AstralGram package/label, own API ID/hash injection, removal of Telegram-owned Maps/Firebase/OAuth credentials and upstream signing keystore.
- [ ] Complete Android debug APK build and verify it installs on an emulator/device.
- [x] Add Android MTProto DC routing for protocol DC IDs 1–5 to the configured OpenGram TCP endpoint.
- [ ] Verify Android phone login and full client flows against a deployed OpenGram staging server.
- [x] Add an iOS development configuration, AstralGram bundle/URL identity, and OpenGram TCP address overrides for DC IDs 1–5.
- [ ] Complete the iOS Simulator build and verify it launches against a staging server.
- [ ] Configure Apple signing, APNs, IAP and physical-device distribution.
- [x] Add a Web K build-time adapter: remove Telegram-owned main-domain API/push credentials, brand AstralGram, and route WebSocket transports to the configured single OpenGram DC endpoint.
- [ ] Complete Web client type-check/build and verify browser login against a deployed OpenGram server.
- [ ] Wire gift catalog, Stars, TON Connect, marketplace and push notifications into each client.
- [ ] Run clean-checkout build and device/runtime integration tests for each platform.

## Phase 5 — production deployment

- [ ] Configure PostgreSQL, Redis, object storage/CDN, TLS and production domain.
- [ ] Configure a real SMS provider and OTP throttling/abuse controls.
- [ ] Configure APNs and FCM credentials and test delivery/rotation/logout.
- [ ] Move all secrets to a deployment secret manager; no tokens or signing keys in Git.
- [ ] Run backup/restore, migration rollback, load, security and multi-device acceptance tests.

## Current CI caveat

The patched gift-pack tests and exporter compilation are required gates. The complete upstream server test suite currently contains failures in unrelated account, bot, contacts, help, config, RPC and PostgreSQL tests; the full-suite audit is manual and non-blocking so it does not delay focused gift-pack checks or server builds. The failing tests remain visible in Actions logs and are not represented as passing.
