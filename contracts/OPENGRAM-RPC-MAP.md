# OpenGram MTProto RPC mapping (source audit)

Audited upstream repository: https://github.com/owpengram/owpengram-server
Audited commit: `98012cfc30c0e4b6a08f0fbe9378cb1d1f9282dd`
Audited paths are listed below. This is a source-level registration audit, not a live-server conformance test.

## Transport decision

OpenGram exposes Telegram-compatible MTProto RPC handlers. The AstralGram client adapter MUST use the pinned/generated Telegram TL schema and MTProto transport. Do not invent a REST route for an RPC unless a separate HTTP gateway is implemented and tested. The protobuf schema in this repository is a domain model boundary; it is not itself an OpenGram wire protocol.

## Verified handler registration / implementation evidence

| AstralGram domain capability | OpenGram MTProto methods / implementation | Source evidence | Adapter status |
|---|---|---|---|
| Phone auth | `auth.sendCode`, `auth.resendCode`, `auth.signIn`, `auth.signUp`, `auth.logOut`, `auth.checkPassword` | `internal/rpc/auth.go` registers and implements these handlers | Client mapping not implemented; delivery depends on server configuration |
| User profile | `users.getUsers`, `users.getFullUser` | `internal/rpc/users.go` | Client mapping not implemented |
| Contacts | `contacts.getContacts`, `contacts.importContacts`, `contacts.addContact`, `contacts.deleteContacts`, `contacts.search`, `contacts.resolveUsername`, `contacts.block`, `contacts.unblock` | `internal/rpc/contacts.go` | Client mapping not implemented |
| Chat/message history | `messages.getHistory` | `internal/rpc/messages_register.go` registers `MessagesGetHistory`; implementation and filter validation are in `internal/rpc/messages_history.go` and `internal/rpc/messages_read_filter_test.go` | Client mapping not implemented |
| Send/edit/delete messages | `messages.sendMessage`, `messages.sendMedia`, `messages.editMessage`, `messages.deleteMessages` | `internal/rpc/messages_register.go`, `messages_send.go`, `messages_edit.go`, `messages_delete.go` | Client mapping not implemented |
| Dialogs | `messages.getDialogs`, `messages.getPinnedDialogs` | `internal/rpc/messages_register.go` registers `MessagesGetDialogs` and `MessagesGetPinnedDialogs` | Client mapping not implemented |
| Media upload | `upload.saveFilePart`, `upload.saveBigFilePart`, `messages.uploadMedia`, `messages.sendMedia` | `internal/rpc/upload.go`, `internal/rpc/messages_upload_media_android_compat_test.go` | Client mapping not implemented |
| Stars balance | `payments.getStarsStatus` | `internal/rpc/payments.go`; handler resolves balance through Stars ledger when configured | Client mapping not implemented; missing ledger yields empty status |
| Stars transactions | `payments.getStarsTransactions` | `internal/rpc/payments.go` | Must verify storage/configuration and paging against integration tests |
| Star gift catalog/ownership | `payments.getStarGifts`, `payments.getSavedStarGifts`, `payments.getSavedStarGift` | `internal/rpc/payments.go`, `internal/rpc/payments_star_gifts.go` | Client mapping not implemented; catalog may be empty when dependency/catalog unavailable |
| Gift lifecycle | `payments.saveStarGift`, `payments.convertStarGift`, `payments.upgradeStarGift`, `payments.transferStarGift`, resale/auction/collection methods | `internal/rpc/payments.go`, `internal/rpc/payments_star_gifts.go`, `internal/rpc/payments_star_gift_lifecycle.go` | Each operation needs capability/configuration and E2E verification before UI exposure |
| Premium/payments | `payments.getPaymentForm`, `payments.sendStarsForm`, premium gift-code options | `internal/rpc/payments.go`, `internal/rpc/payments_star_gifts.go` | Payment-provider configuration and transaction verification required |

## Important limitations found in source

- Handler registration proves that a method is recognized by the server, not that every path is production-ready.
- Stars balance explicitly returns an empty status if the Stars ledger is absent or TON mode is selected.
- Star gift catalog code can return an empty list when catalog dependencies are absent.
- Development Stars payment options and local development payment forms exist. They must not be presented as live store payment processing.
- Gift auction, resale, upgrade, and transfer handlers require lifecycle, settlement, authorization, persistence, and payment tests. A registered handler alone does not prove that lifecycle.
- TON wallet connection/custody is outside this RPC mapping. Do not infer a production TON wallet from gift or Stars methods.
- OpenGram is the messaging system of record. Gramsrv remains a separate service and must be integrated only through a separately configured adapter.

## Required client adapter design

1. Keep generated TL request/response types and MTProto connection/session handling inside platform transport modules.
2. Convert TL objects to stable AstralGram domain models at a single adapter boundary per platform.
3. Preserve opaque peer/message identifiers and server update sequencing; do not reduce MTProto update state to a naive REST polling model.
4. Expose backend capability flags. Disable unsupported Stars/gift/wallet UI actions rather than simulating success.
5. Keep Gramsrv endpoint, credentials, health checks, and DTOs in a separate package/service adapter.
6. Add contract tests using recorded non-secret fixtures plus integration tests against a configured OpenGram instance.

## Next implementation slice

Start with read-only, low-risk paths: current user, contacts, dialogs, and message history. Then add send/edit/delete and media. Only after these pass should Stars and gifts be wired. This avoids changing payment behavior while the core transport is still being validated.

## Audit precision update

The initial summary mentioned message edit/delete handlers as if their registrations had already been verified. They are intentionally removed from the verified capability table pending a dedicated source-path and registration check. Likewise, `messages.sendMedia` and `messages.uploadMedia` are distinct operations: upload-media is registered in `messages_register.go`, while the file-part upload protocol is handled separately under `upload.*`.

The source registration file is the authoritative evidence for whether an MTProto method is dispatched. A helper implementation or a test constructing a TL request is not sufficient by itself to claim the method is registered.
