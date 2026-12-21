# AstralGram platform integration

## Current baseline

The active repository architecture remains OpenGram Desktop + OpenGram Server (Go/MTProto). This branch adds an integration contract; it does not pretend that upstream Telegram applications are already merged or that server features are production-ready.

## Platform strategy

- **Android** — use the canonical [Telegram Android](https://github.com/TelegramMessenger/Telegram-Android) repository (moved from DrKLO/Telegram), already pinned to commit `4a0740dc2a41e53bbb563eee9dafdcf3999bb8d7`. Next audit its Gradle/NDK requirements and license notices, then introduce an AstralGram application identity, branding, API environment configuration and an adapter to the OpenGram server. Do not copy Telegram branding assets or claim Telegram affiliation.
- **iOS** — use [Telegram-iOS](https://github.com/TelegramMessenger/Telegram-iOS) as the native reference. Keep upstream notices and GPL obligations; create an AstralGram target/configuration and implement server/environment selection through an owned adapter.
- **Web** — use [Telegram Web K](https://github.com/morethanwords/tweb) as the web-client reference. Keep it isolated as a separately built application; route authentication and MTProto configuration through the supported OpenGram interface, not private Telegram services.
- **Gifts** — ingest [TelegramGiftsAssests](https://github.com/ssamy2/TelegramGiftsAssests) as source data. Validate IDs, duplicate short names, missing model/thumbnail/animation files and quarantine entries before merging with the existing official-gifts archive. Upstream asset presence is not proof of marketplace ownership or on-chain NFT state.
- **TON Connect** — integrate the [TON Connect SDK](https://github.com/ton-connect/sdk) behind an AstralGram wallet adapter. The backend must issue/validate sessions, verify TON proof server-side, bind wallet addresses to authenticated accounts, support revocation and independently verify transaction outcomes. Never store wallet seed phrases or private keys.

## Shared application contract

All clients must consume the same documented OpenGram server capabilities. Keep platform UI native and share protocol/domain contracts rather than attempting to share native UI code.

Required server-owned contracts:
1. Authentication: OTP request/verify, expiry, attempt throttling, resend cooldown, recovery and session revocation.
2. Messaging: dialogs, history pagination, update synchronization, read markers, typing/presence, media upload/download and membership permissions.
3. Payments: Stars balance, payment intent, provider confirmation, idempotency key, refund and auditable ledger.
4. Gifts: catalog/version, gift purchase, upgrade, transfer, resale listing, purchase settlement, auction bid/settlement/expiry and ownership history.
5. Wallet: TON Connect session, proof verification, account binding, transaction intent and chain confirmation.
6. Notifications: APNs/FCM device registration, token rotation, delivery retries and logout cleanup.

## Required infrastructure

PostgreSQL for durable accounts/ledger/ownership; Redis for short-lived OTP/session/rate-limit state; object storage/CDN for media and gift assets; TLS and a production domain; real SMS provider; APNs and FCM credentials; secret manager for all credentials. Secrets must be injected at deploy time and must never be committed.

## UI reference handling

The supplied Telegram logos/screenshots and Web K Material Design screenshots are visual references only. Recreate an original AstralGram visual identity and interaction patterns; do not copy Telegram logos, app icons, screenshots or proprietary artwork into the product bundle.

## Acceptance gates

A platform is not considered integrated until:
- it builds from a clean checkout with pinned dependencies;
- login and session revocation work against the deployed OpenGram server;
- messages, media, read state and multi-device synchronization pass integration tests;
- Stars/gift purchase, refund, transfer and auction flows pass idempotency and ownership tests;
- TON proof and transactions are verified by the backend and chain;
- push delivery is verified on real Android/iOS devices;
- license notices and corresponding-source obligations are preserved.

## Known blockers (not solved by adding upstream repositories)

- Android is pinned to a canonical upstream commit, but no AstralGram application ID, branding/configuration adapter or APK build has been implemented yet.
- Server source currently registers `WalletGetState` and `WalletTonConnectGetSessions` as empty-state stubs (`internal/rpc/wallet_stub.go`). The `cmd/walletminiapp` demo uses an in-memory balance and Telegram Web App init-data validation; it is not TON Connect and is not a production wallet. This branch only pins the TON Connect SDK and defines the integration boundary.
- SMS provider, APNs/FCM credentials, domain/TLS, PostgreSQL, Redis and object storage require deployment configuration.
- Full NFT custody/transfer and collectible phone-number marketplace remain unverified until implemented and tested.

## Android adapter status

The pinned Android source now has a deterministic build-time preparation script:
`scripts/prepare-android-source.py`. It changes the application ID and app label
to AstralGram, injects operator-owned API credentials and a numeric OpenGram
server address, routes protocol DC IDs 1–5 to that same TCP endpoint, disables
Telegram-owned Google/Firebase/Maps credentials, and uses the Android debug
keystore instead of the upstream checked-in release keystore. See
`docs/ANDROID-BUILD.md` for the local build command and required configuration.

A compile-only build uses API ID `0`, an empty hash and the fail-closed server address `0.0.0.0`; it cannot log in or connect.
The Android build workflow is the first platform compile gate; a successful APK
does not yet prove MTProto routing, phone OTP, push, media, calls, Stars or gift
flows against a deployed OpenGram server. Those remain explicit acceptance work.

## iOS adapter status

The pinned Telegram iOS source now has a preparation script at
`scripts/prepare-ios-source.py`. It generates a private AstralGram development
configuration, changes the app display name and URL scheme, and overrides
protocol DC IDs 1–5 with the configured OpenGram TCP address. The default
`0.0.0.0:2398` endpoint is intentionally fail-closed; a real numeric server IP
must be supplied for staging login. Build and Apple signing requirements are in
`docs/IOS-BUILD.md`.

The simulator build is a compile gate only. APNs, Apple signing, in-app
purchases, iCloud, and device distribution still require AstralGram-owned
Apple developer capabilities and secrets.

## Web K adapter status

The pinned Web K source now has a build-time adapter at
`scripts/prepare-web-source.py`. It removes Telegram's main-domain API/hash/push
override, changes page branding, and routes client/download/upload WebSocket
connections to OpenGram's same-port `/apiws` endpoint. OpenGram aliases protocol
DC IDs 1–5 to its single physical server; the web build defaults to DC 2.
Configuration and build instructions are in `docs/WEB-BUILD.md`.

The adapter's default API ID/hash are compile-only placeholders. The Web client
still needs the operator's own API credentials, a deployed WSS endpoint and an
exact allowed browser origin. A successful static build is not a successful
login or end-to-end feature test.

## Automated source-integrity check

The `Platform source integrity` workflow checks that every source entry in `integrations/platform-sources.lock.json` matches both the Git submodule gitlink commit and its `.gitmodules` URL. It deliberately does not clone the very large upstream repositories. This protects reproducibility, but does not replace platform builds or runtime tests.

## Official gift snapshot pipeline

- `scripts/validate-gift-catalog.py` checks the pinned asset catalog's IDs, model references and base animation/thumbnail files. The CI job tests the validator and validates the pinned gift-assets submodule.
- `tools/official-gifts-export/main.go` decodes `official-gifts/catalog.tl` and per-gift upgrade-attribute TL files using the same pinned OpenGram TL types, then emits one portable pack per gift with the referenced TGS assets, Stars pricing, lifecycle flags, collectible attributes, backdrop colors and source provenance.
- `patches/opengram-server/giftpack-official-metadata.patch` extends the pinned server gift-pack importer to preserve sold-out/remaining supply, upgrade variant count, default background palette, official gift/document IDs and source provenance. The server CI applies this patch to the pinned submodule before compiling/testing; it does not rewrite the upstream submodule commit.
- Export command and constraints are documented in `tools/official-gifts-export/README.md`. The source ZIP remains an input file and is not committed to this repository. Generated packs are staging imports, not proof of on-chain NFT custody. Unlimited gifts receive a configurable internal collectible cap (default 1,000,000,000); this is an AstralGram policy, not an official supply value.
