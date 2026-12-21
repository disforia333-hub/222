# Integration matrix

Snapshot of the repository's declared structure on 2026-12-22. This is a source-layout audit, not a build or runtime test.

| Component | Present in repository tree | Intended role | Remaining integration |
|---|---|---|---|
| OpenGram Desktop | `vendor/owpengram-desktop-client` git submodule | Native desktop client and messaging protocol implementation | Bind AstralGram UI/features to verified OpenGram APIs; compile and run |
| OpenGram Server | `vendor/opengram-server` git submodule | Primary messaging backend | Verify RPC coverage and deploy/test end-to-end |
| Gramsrv | Mentioned in historical reconstruction bundle/migration notes; no active git submodule in current tree | Independent auxiliary service | Recover exact source/version, document owned capabilities, implement isolated adapter |
| Android | Pinned git submodule `vendor/telegram-android` | Native client source baseline | Adapt OpenGram transport, AstralGram branding and shared models; build on Android toolchain |
| iOS | Pinned git submodule `vendor/telegram-ios` | Native client source baseline | Adapt OpenGram transport, AstralGram branding and shared models; build on macOS/Xcode |
| Web | Pinned git submodule `vendor/telegram-web` (Telegram Web Z) | Browser client source baseline | Adapt OpenGram transport, AstralGram branding and shared models; build and browser-test |
| Shared contracts | Added in this branch | Stable domain vocabulary and capability boundary | Generate bindings and validate mappings |

## Backend ownership rules

- OpenGram owns messaging identity/session, dialogs, messages, updates, media, and only those Stars/gift operations proven by its source and tests.
- Gramsrv remains isolated. Its data must not silently override OpenGram users, chats, or message history.
- A Gramsrv failure must not break core OpenGram messaging unless a feature explicitly depends on Gramsrv.
- Wallet/TON operations remain disabled until proof validation, replay protection, durable session storage, transaction confirmation, and security tests exist.
- Gift assets/catalog metadata are not proof of on-chain NFT custody or transfer.

## Acceptance gates

- [x] Android, iOS, and Web upstream source revisions pinned as git submodules in the monorepo.
- [ ] Desktop and mobile clients use the same domain semantics for user/chat/message/gift/balance objects.
- [ ] OpenGram adapter mappings have unit tests against actual upstream RPC behavior.
- [ ] Gramsrv adapter has its own endpoint configuration, health checks, timeouts, auth, and tests.
- [ ] Contract compatibility check runs in CI.
- [ ] Phone sign-in and recovery tested against a configured SMS provider.
- [ ] Private/group chat, media upload/download, read state, and reconnect tested against deployed OpenGram.
- [ ] Stars/gift purchase, transfer, resale, and auction lifecycle tested end to end before exposure.
- [ ] TON Connect remains unavailable until its complete security and chain lifecycle is implemented.
- [ ] Windows/Linux/Android/iOS/Web builds and smoke tests pass on their supported toolchains.

Source revisions are pinned, but their adapters, platform builds, and runtime journeys remain unimplemented and unverified.
