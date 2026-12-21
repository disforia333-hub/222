# AstralGram — OpenGram cutover

## Target architecture

The supported target stack is:

- Desktop: `vendor/owpengram-desktop-client` (OwpenGram Desktop, Telegram Desktop-derived client).
- Messaging backend: `vendor/opengram-server` (OwpenGram Server, Go, MTProto layers 225–233).
- The client and server are from the same OwpenGram project family and advertise overlapping MTProto layers. This is a much better compatibility target than the old C# OpenGram server at layer 216.
- The previous C# server submodule and its build workflow have been removed from the active architecture.
- The old Qt reconstruction and `gramsrv` code survive only inside `AstralGram-Reconstruction/source-bundle.tgz` as a historical migration input. They are not the target runtime and must not be used for production messaging.

## Important status: this is a cutover foundation, not a completed migration

The repository still contains the historical source bundle. No claim is made that every legacy Qt screen, local REST/WebSocket call, or GramsrvClient call has already been rewritten. Those sources must be extracted, inventoried, and either ported to the desktop client's native MTProto flows or retired. Do not link the legacy GramsrvClient into the new client.

The new OpenGram server workflow checks and builds the upstream Go server. The desktop workflow separately builds the native Windows client. A successful build of either component does not prove end-to-end login, chat, payment, or wallet interoperability; those require a deployed server and integration tests.

## Feature audit against the OpenGram server source

| Feature | Evidence/status | Work still required |
|---|---|---|
| Phone sign-in / SMS delivery | Server README documents development codes and configurable SMS webhook/SMTP delivery | Configure a real SMS provider; test OTP delivery, rate limits, recovery, and account lifecycle |
| Telegram Stars | Star balance and payment/gift RPC paths exist | Configure catalog and payment dependencies; end-to-end payment tests |
| Star Gifts / collectible gifts | Domain, RPC, transfer, upgrade and lifecycle handlers exist | Verify UI coverage in the pinned desktop client and run integration tests |
| Gift purchase / resale | Resale purchase and payment handlers exist | Exercise real purchase/refund/ownership transitions |
| Gift auctions | Auction bid/payment handler paths exist in server source | Verify complete create/list/bid/settlement/expiry flow and client UI; not yet accepted as production-ready |
| Collectible usernames | Server source includes collectible username domain and admin minting UI | Verify purchase, transfer, assignment, resale and client display end to end |
| TON Connect | Wallet RPC currently returns empty state / empty sessions; no working wallet connector | Not implemented. Add secure TON Connect session handshake, proof verification, account binding, revocation and tests |
| Collectible phone-number marketplace | No complete marketplace implementation confirmed | Not implemented. Requires number inventory, ownership, compliance, privacy, sale/transfer and client UI |
| On-chain NFT custody / transfer | Local TON accounting or withdrawal URL does not prove on-chain custody | Not verified. Requires audited chain integration and transaction confirmation |

## Cutover tasks

1. Extract `AstralGram-Reconstruction/source-bundle.tgz` into a temporary audit workspace; do not copy the old Gramsrv runtime into the new deployment.
2. Inventory every `GramsrvClient`, REST, WebSocket, FastAPI and gramsrv reference. Map each user-facing feature to the matching MTProto RPC already supported by the OwpenGram client/server, or explicitly retire it.
3. Remove the Qt demo from the production build and make the native OwpenGram desktop client the Windows application.
4. Configure and deploy the Go server using its setup wizard; configure PostgreSQL, Redis, storage, SMS delivery, TLS, domain, server identity and secrets.
5. Add end-to-end tests for phone sign-in, private/group chats, media, Stars balance, gift purchase, gift transfer, resale, auctions, collectible username ownership, and TON Connect once implemented.
6. Do not claim production-ready Telegram parity until the tests pass against a deployed server.

## Workflows

- `.github/workflows/opengram-server-build.yml`: tests and builds the Go OpenGram server.
- `.github/workflows/owpengram-desktop-build.yml`: builds the native Windows x64 desktop client.
- Legacy Qt workflows are removed from the active CI path.

## Source and licensing

- OwpenGram Server: https://github.com/owpengram/owpengram-server (Apache-2.0, according to upstream README).
- OwpenGram Desktop: https://github.com/owpengram/owpengram-desktop-client (GPL-3.0; preserve notices and corresponding-source obligations).
- Telegram Desktop is open source under GPL-3.0. Use only the published upstream source and comply with its license; do not use or claim access to Telegram's closed/private source code.
- Keep this product clearly unofficial and do not imply Telegram affiliation.
- Never commit SMS credentials, API secrets, database passwords, MTProto private keys, phone numbers, or wallet secrets.


Last cutover housekeeping: removed the obsolete `vendor/opengram` gitlink from the repository tree and pinned the Go server at `vendor/opengram-server`; the old Qt build workflows are no longer active.
