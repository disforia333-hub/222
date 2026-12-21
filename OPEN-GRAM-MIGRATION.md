# AstralGram: OpenGram migration and feature audit

## Architecture decision

- `vendor/opengram` is the OpenGram C#/.NET 9 MTProto server, pinned at `e64a35e9480026ada35c69d3433ec740a45f1ba8`.
- `vendor/owpengram-desktop-client` is the OwpenGram Desktop Telegram Desktop fork, pinned at `b26444574c74b32a8dc31e82e86289db0757577a`.
- The old `AstralGram-Reconstruction/gramsrv` FastAPI REST/WebSocket service and `GramsrvClient` are legacy demo transport. They are not an MTProto server and must not be used as the production messaging backend.
- The legacy Qt demo is not the full desktop messenger. The native desktop client is the OwpenGram Desktop fork; preserve its GPL-3.0 notices and source-offer obligations when distributing modified binaries.

## Critical protocol compatibility gate

The pinned OpenGram README advertises MTProto layer 216. The pinned OwpenGram Desktop README identifies its client as API layer 233. These versions are not established as wire-compatible. Do not mark the desktop client as connected to OpenGram, and do not deploy this pair as production until an integration test confirms a supported common layer or the client/server are deliberately aligned.

The OwpenGram Go server is a separate project and must not be silently substituted for the requested C# OpenGram backend.

## Verified OpenGram feature evidence

The pinned OpenGram source tree contains concrete Star Gift domain aggregates, command handlers, MTProto handlers, schema objects, and database migrations. It is materially more than string evidence from a binary.

| Capability | Evidence in OpenGram source tree | Status |
|---|---|---|
| Phone/SMS sign-in infrastructure | Auth server, SMS sender, phone-code and phone-verification handlers | Present in source; provider configuration required |
| Change/verify phone number | Account change/confirm/verify phone handlers and phone migrations | Present in source |
| Telegram Stars / gift options | Stars gift option schema and payment handlers | Present in source |
| Send and receive Star Gifts | StarGift aggregate, send/transfer commands, payment handlers | Present in source |
| Collectible gifts / collections | Unique Star Gift schema, create collection and unique-gift handlers | Present in source |
| Gift resale / purchase / price changes | Resale query and purchase, list/remove/update price handlers | Present in source |
| Gift upgrade / conversion | Upgrade preview and upgrade/convert handlers | Present in source |
| Gift auctions | No auction-specific implementation was confirmed in the inspected source tree | Not verified |
| TON Wallet Connect | No WalletConnect/TON-connect account-linking implementation was confirmed | Not verified |
| Collectible usernames / collectible phone-number marketplace | No corresponding complete marketplace implementation was confirmed | Not verified |
| On-chain NFT ownership / transfer | Star Gifts and TON-related ledgers are not, by themselves, proof of on-chain NFT custody or transfer | Not verified |

Do not label unverified items as implemented. In particular, a withdrawal URL or TON ledger is not the same thing as TON Wallet Connect.

## What remains to integrate

1. Retire the FastAPI `gramsrv` and REST/WebSocket client path from the runtime.
2. Use MTProto end-to-end between the desktop client and a server with a confirmed matching API layer.
3. Add a compatibility test that logs in with a test account and exercises phone auth, Stars balance, gift catalog, gift transfer, resale, and collection reads.
4. Implement TON Connect, auctions, and collectible username/phone-number markets only if they are required and are not provided by the chosen upstream. These need protocol schema, server handlers, persistence, wallet security, and UI; adding names or placeholder screens is not implementation.
5. Configure SMS delivery, MongoDB, Redis, RabbitMQ, MinIO, TURN/STUN, unique secrets, and MTProto RSA keys for a real deployment.

## Build workflows

- `.github/workflows/opengram-server-build.yml` builds the OpenGram .NET solution on Ubuntu.
- `.github/workflows/owpengram-desktop-build.yml` builds the native Windows desktop client from its pinned source submodule.
- The older `astralgram-build.yml` / `windows-build.yml` workflows build the small legacy Qt reconstruction, not the complete Telegram-like desktop client.

## Upstreams and licensing

- OpenGram: https://github.com/opengram-server/opengram — pinned commit above. The inspected GitHub repository does not declare a license; verify permission and licensing before redistributing its source or binaries.
- OwpenGram Desktop: https://github.com/owpengram/owpengram-desktop-client — GPL-3.0; preserve notices and comply with corresponding-source obligations.
- Do not use Telegram branding in a way that implies official affiliation.
- Never commit real API secrets, SMS credentials, database passwords, MTProto private keys, phone numbers, or wallet secrets.
