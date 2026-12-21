# OpenGram backend integration

AstralGram is being migrated from the private Gramsrv REST prototype to OpenGram (MTProto).

## Upstream

- Repository: https://github.com/opengram-server/opengram
- Pinned upstream commit: e64a35e9480026ada35c69d3433ec740a45f1ba8
- Upstream describes a C#/.NET 9 MTProto server with private chats, groups, channels, secret chats, calls, bots, 2FA, Stars and Star Gifts (including resale and upgrade).
- The upstream GitHub repository currently reports no declared license. The submodule pointer does not copy or relicense upstream code. Review licensing and obtain permission/legal clearance before redistributing or deploying it commercially.

## Current migration state

The old `gramsrv/` FastAPI service and the Qt client's `GramsrvClient` REST/WebSocket transport are legacy components. OpenGram speaks MTProto; it is not a drop-in replacement for the old `/v1/*` REST API. Do not point the old client at the OpenGram port.

The OpenGram source is pinned as a Git submodule at `vendor/opengram`. It is not yet wired into the Qt executable. A proper client migration requires an MTProto client transport, auth/DC key exchange, update synchronization, media transfer, and UI mapping to the OpenGram/Telegram TL schema. Until that work is complete, the existing Qt client remains a Gramsrv prototype and must not be described as OpenGram-compatible.

## Feature coverage to verify against upstream

| Feature | OpenGram upstream README | AstralGram Qt UI |
|---|---|---|
| Phone/SMS sign-in | SMS sender service is part of architecture | Not integrated |
| Telegram Stars | Listed | Not integrated |
| Star Gifts / collectible gifts | Listed | Not integrated |
| Gift resale / upgrade | Listed | Not integrated |
| Gift transfer / auctions | Not fully established by README; verify implementation and API | Not integrated |
| TON wallet connect | Not established by README; do not claim support | Not integrated |
| Collectible usernames / phone numbers | Not established by README; do not claim support | Not integrated |
| MTProto chats, groups, channels | Listed | Not integrated |

The strings found in AllianceGram.exe (for example `peer_gifts`, `gift_auctions`, `wallet_ton_connect`, `intro_phone`) remain evidence from that separate binary only; they are not source implementations.

## Build and deployment

OpenGram documents .NET 9 and Docker Compose. Review upstream configuration before deployment; replace all sample secrets and never commit production credentials. Follow the upstream README in `vendor/opengram/README.md`.

This repository intentionally does not copy upstream source files while its license field is unset.
