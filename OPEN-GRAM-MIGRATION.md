# OpenGram backend + Telegram Desktop client migration

## Pinned upstreams

### Server: OpenGram
- https://github.com/opengram-server/opengram
- Commit: `e64a35e9480026ada35c69d3433ec740a45f1ba8`
- Server written in C#/.NET 9; upstream README lists MTProto, SMS auth infrastructure, Stars, Star Gifts, gift resale/upgrade, chats, groups, channels, calls, bots and 2FA.
- GitHub currently reports no declared license for this repository. We keep it as a git submodule pointer and do not copy its source into this repository. Check upstream licensing/permissions before redistribution or production use.

### Desktop UI: OwpenGram Desktop
- https://github.com/owpengram/owpengram-desktop-client
- Commit: `b26444574c74b32a8dc31e82e86289db0757577a`
- This is a Telegram Desktop fork with multi-server support; GitHub reports GPL-3.0. It is the appropriate native UI/protocol base for a Telegram-like desktop experience, instead of attempting to recreate Telegram's UI in the small Qt demo shell.
- Preserve GPL-3.0 notices and source-offer obligations when distributing binaries or modifications. Do not use Telegram branding in a way that implies official affiliation.

## Migration status (honest)

Both upstream repositories are pinned as submodules:
- `vendor/opengram` — server
- `vendor/owpengram-desktop-client` — full desktop client base

The old `AstralGram-Reconstruction/gramsrv/` FastAPI service and `GramsrvClient` REST/WebSocket transport are legacy demo components. They are **not** a drop-in MTProto implementation and are not yet removed from the historical source bundle. The existing Windows workflow still builds the old Qt demo executable; it does not build the desktop-client submodule or deploy OpenGram.

To check out both upstreams:
```bash
git clone --recurse-submodules https://github.com/disforia333-hub/222.git
```

OpenGram and the desktop client must be built and configured according to their own upstream instructions. Do not point the legacy Qt REST client at OpenGram's MTProto port.

## Feature audit

| Feature | OpenGram upstream README | Current legacy Qt demo |
|---|---|---|
| Phone/SMS sign-in | SMS sender/auth infrastructure is listed | No |
| Telegram Stars | Listed | No |
| Star Gifts / collectible gifts | Listed | No |
| Gift resale / upgrade | Listed | No |
| Gift transfer / auctions | Not fully established by README; verify actual server handlers | No |
| TON wallet connect | Not established by README; do not claim support | No |
| Collectible usernames / phone numbers | Not established by README; do not claim support | No |
| Telegram-style native desktop UI | Use the OwpenGram Desktop fork as the base | No |

The strings `peer_gifts`, `gift_auctions`, `wallet_ton_connect`, `intro_phone` and similar names found in `AllianceGram.exe` remain binary-analysis evidence only. They are not implementations in the reconstructed Qt project.

## Deployment and secrets

Read each submodule's upstream README before building or deploying. Replace sample secrets, generate unique production keys, configure SMS delivery and storage, and never commit real passwords, API keys, phone numbers, or wallet secrets.
