# Desktop → OpenGram adapter: source-audited implementation boundary

Status: implementation investigation; **not a working adapter yet**.

## Pinned Desktop source

AstralGram pins `vendor/owpengram-desktop-client` to:
`b26444574c74b32a8dc31e82e86289db0757577a`.

The inspected source is the pinned tree, not the upstream default branch.

## Confirmed integration points

- `Telegram/SourceFiles/mtproto/mtp_instance.h`: `MTP::Instance::send<Request>()` serializes typed TL requests and dispatches them through the existing MTProto session. This is the transport boundary; a parallel REST/WebSocket client would bypass the real client session and is not the correct adapter.
- `Telegram/SourceFiles/main/main_session.h`: `Main::Session` owns the authenticated user identity, `MTP::Instance`, `ApiWrap`, and `Data::Session`. The adapter must preserve this ownership and feed successful results into the existing data/update processing.
- `Telegram/SourceFiles/apiwrap.h`: `ApiWrap` is the established application API facade and derives from `MTP::Sender`. Feature requests should be routed through this layer or a narrowly scoped sibling service, not by adding UI-side network calls.
- `Telegram/SourceFiles/mtproto/connection_abstract.h`: the connection implementation is transport/protocol-specific. OpenGram speaks MTProto, so the existing MTProto transport and TL serialization must remain in use.

## Server-side methods verified in the OpenGram source audit

Source revision: `owpengram/owpengram-server@98012cfc30c0e4b6a08f0fbe9378cb1d1f9282dd`.

| Feature | OpenGram RPC names verified in source | Adapter responsibility |
|---|---|---|
| Phone authorization | `auth.sendCode`, `auth.resendCode`, `auth.signIn`, `auth.signUp`, `auth.logOut`, `auth.checkPassword` | Preserve code hash, DC/session state, password-required responses, and server errors. |
| Current user | `users.getUsers`, `users.getFullUser` | Resolve the authorized self user and populate Desktop's existing peer/user model. |
| Contacts | `contacts.getContacts`, `contacts.importContacts`, `contacts.addContact`, `contacts.deleteContacts`, `contacts.search` | Convert returned users and contact IDs into the existing Data session model. |
| Dialog list | `messages.getDialogs`, `messages.getPinnedDialogs` | Preserve peers, top messages, unread counters, pagination offsets, and pinned ordering. |

A registered server handler proves that the method is recognized by the source tree; it does not prove a deployed server has all required storage, providers, or production configuration.

## Required implementation sequence

1. **Endpoint/configuration:** provide an explicit OpenGram DC/config source for Desktop. Do not silently fall back to Telegram production DCs. Validate that auth keys and session data are scoped to the configured OpenGram identity.
2. **Auth adapter:** wire the generated TL request types for send-code, sign-in, sign-up, password-required, and logout through the existing MTProto sender. Persist auth state only through Desktop's established account/session storage.
3. **Self user:** process the authorization result and fetch/resolve the self user through the existing user-data pipeline.
4. **Contacts:** load contacts and process accompanying users using the existing peer processing APIs.
5. **Dialogs:** request dialog pages and feed messages, chats, users, and dialog ordering through the established updates/data path.
6. **Capability gating:** expose only operations confirmed by the connected OpenGram server. Never synthesize successful responses for unsupported methods.

## Acceptance tests before calling this integrated

- No request reaches Telegram production DCs when OpenGram mode is selected.
- Send-code → sign-in → restart → restored session works against an OpenGram test instance.
- Password-required and invalid/expired code errors remain distinguishable.
- Self user, contacts, and dialogs populate the same Desktop models used by the UI.
- Pagination, pinned dialogs, empty contacts, and server errors are covered.
- Logout clears local auth state and server authorization.
- A test server with missing storage/provider dependencies fails visibly and does not masquerade as a successful login.

## Current limitation

This file records the source-audited implementation boundary and RPC mapping. It does **not** add a compiled C++ adapter, change the Desktop submodule, or claim runtime connectivity. The next code change must be made against the pinned Desktop source (or a dedicated AstralGram Desktop fork), with the exact generated TL type names and build target verified there before editing.

## Additional implementation found in the pinned Desktop source

The pinned Desktop fork already contains a substantial OpenGram-compatible server-selection and MTProto endpoint layer. This corrects the earlier assessment that only a generic insertion point existed.

Verified in owpengram/owpengram-desktop-client@b26444574c74b32a8dc31e82e86289db0757577a:

- Telegram/SourceFiles/owpengram/owpengram_servers.h/.cpp defines server records, built-in Official/Telegram endpoints, custom server persistence, server selection per account, RSA-key handling, and connection checks.
- Owpengram::RestoreServerToConfig() restores the selected server into the MTProto DC options before the account's MTP instance is created.
- Owpengram::RestoreServerToAccount() applies the endpoint to the live MTP instance, selects the main DC, and reinitializes the connection.
- Single-server mode maps DC IDs 1..5 to the configured endpoint and locks DC options to prevent Telegram config discovery from replacing them. Custom multi-DC mode uses the supplied host and may discover additional DCs.
- Main::Account::startMtp() calls both restore functions around MTP instance construction and keeps the existing auth-key/session persistence.
- ApiWrap::requestContacts() sends MTPcontacts_GetContacts, processes returned users, and marks contacts loaded.
- ApiWrap::requestDialogs()/requestMoreDialogs() sends MTPmessages_GetDialogs, processes users/chats, and applies dialogs to the existing data model. Pinned dialogs are loaded through MTPmessages_GetPinnedDialogs.
- Main::Session already owns the existing ApiWrap, MTP::Instance, and Data::Session.

## Revised status

Desktop already has a server-selection/endpoint integration and native client-side contact/dialog loading paths. Therefore the next task is not to create a parallel adapter or duplicate these methods. It is to verify the exact OpenGram TL layer/schema compatibility and complete the remaining auth/current-user compatibility checks against a running OpenGram instance.

Still not proven by this source inspection:

- The generated TL schema in this exact Desktop pin matches the OpenGram server's supported layer and constructors.
- Phone auth (auth.sendCode / auth.signIn / auth.signUp / password flow) succeeds against a deployed OpenGram server.
- The self-user object and update stream are accepted by Desktop without schema/model mismatches.
- Contacts, dialogs, pinned dialogs, and pagination pass end-to-end against the deployed server.
- The selected OpenGram server is configured to provide every dependent service/storage/provider required for production behavior.

Do not describe the feature as E2E-integrated until these checks pass. The most useful next implementation artifact is a compatibility test harness that runs the pinned Desktop client against the pinned OpenGram server, exercises login, self-user resolution, contacts and dialog pagination, and records the exact TL layer and RPC outcomes.
## Exact TL schema compatibility check (2026-12-22)

Compared the pinned Desktop file:
`owpengram/owpengram-desktop-client@b26444574c74b32a8dc31e82e86289db0757577a`
`Telegram/SourceFiles/mtproto/scheme/api.tl`

against the OpenGram server's pinned dependency:
`owpengram/owpengram-server@98012cfc30c0e4b6a08f0fbe9378cb1d1f9282dd`
`go.mod` requires `github.com/owpengram/owpengram-td v1.8.0`.

The v1.8.0 schema manifest declares canonical layer 233, and its `_schema/layers/layer-233.tl` was compared with the Desktop `api.tl`. After trimming whitespace and excluding comments, both files contain 2,607 lines and their complete normalized line sets are identical (no Desktop-only or server-only definitions). The Desktop schema itself ends with `// LAYER 233`.

**Conclusion:** exact TL schema compatibility at Layer 233 is confirmed for these pinned source revisions. No schema translation layer is needed for methods represented in this schema. This materially reduces the compatibility risk for auth, user, contacts, and dialogs.

**Not established by schema equality:** live MTProto handshake, auth-key exchange, SMS delivery/provider setup, phone sign-in, session persistence/restart, response processing, update sequencing, database/storage readiness, or E2E contacts/dialog pagination. These still require a running configured OpenGram instance and integration tests.

## Updated next step

Proceed to runtime verification rather than schema conversion: start the pinned OpenGram server with its required database/storage and SMS provider configuration; point the pinned Desktop account at that endpoint; exercise send-code, sign-in/password branch, self-user, contacts, dialogs, pinned dialogs, pagination, logout, and restart/session restore. Record actual RPC outcomes and server logs. Do not mark E2E complete based on the source audit.