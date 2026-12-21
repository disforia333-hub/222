# AstralGram shared API contracts

Status: **contract baseline / not yet wired to production clients**.

## Runtime boundaries

- **OpenGram Server** is the messaging backend and source of truth for accounts, dialogs, messages, media, and supported Stars/gift operations.
- **OpenGram Desktop** remains a native client. Its production messaging transport must use the compatible OpenGram protocol implementation; do not replace MTProto with an invented REST API.
- **Gramsrv** remains a separately deployable service. Integrate it through an explicit adapter boundary only for capabilities it owns. It is not a replacement for OpenGram and must not become a second source of truth for messaging accounts or dialogs.
- **Web, Android, iOS, Desktop** consume the same versioned domain contracts. Each platform may use a transport adapter appropriate to its runtime.
- Shared contracts describe domain semantics. They do not claim that a corresponding server RPC already exists.

## Contract layout

- `proto/astralgram/v1/domain.proto`: versioned cross-platform domain messages and service boundary.
- `INTEGRATION-MATRIX.md`: current repository evidence and remaining work.

## Compatibility rules

1. Additive fields are preferred. Never change the meaning or wire number of an existing protobuf field.
2. Reserve deleted field numbers and names.
3. Represent money as integer minor units plus an explicit currency/unit; never use floating point for balances.
4. Represent timestamps as UTC Unix milliseconds or protobuf Timestamp at adapter boundaries.
5. IDs are opaque strings outside the backend adapter. Never assume a phone number is a stable user ID.
6. Wallet addresses, signatures, auth payloads, and transaction hashes are sensitive inputs. Never log secrets or commit credentials.
7. Unsupported features return an explicit `UNIMPLEMENTED` / capability status; never fabricate success.
8. Keep OpenGram MTProto-specific types inside the OpenGram adapter. Keep Gramsrv-specific types inside the Gramsrv adapter.

## Implementation order

1. Generate and review language bindings from the proto contract.
2. Implement OpenGram adapter mappings against actual upstream RPCs, with tests for every mapping.
3. Implement a separate Gramsrv adapter only for documented Gramsrv endpoints and keep its deployment/configuration isolated.
4. Add Web/Android/iOS platform adapters and migrate one feature at a time.
5. Run contract, adapter, and deployed end-to-end tests before enabling a feature in production.

This directory is an architecture baseline. It is not evidence that these services or clients have already been implemented.
