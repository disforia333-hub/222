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
