# OpenGram deployment and Desktop E2E runbook

Status: **prepared; live deployment and E2E execution are blocked by missing infrastructure access and credentials**.
This document is an execution checklist, not evidence that a server is running.

## Pinned source revisions

- OpenGram Server: `owpengram/owpengram-server@98012cfc30c0e4b6a08f0fbe9378cb1d1f9282dd`
- OpenGram Desktop: `owpengram/owpengram-desktop-client@b26444574c74b32a8dc31e82e86289db0757577a`
- TL schema: canonical Layer 233; the source-level schema comparison is recorded in [DESKTOP-OPENGRAM-ADAPTER.md](DESKTOP-OPENGRAM-ADAPTER.md).

Do not advance either pin during this test run. Do not patch the existing auth, contacts, dialog, or session implementations unless a reproducible test failure identifies a defect.

## Deployment model

The pinned server provides a first-run web setup wizard. The default development path can use its embedded PostgreSQL and local-disk media storage; a separately managed PostgreSQL and S3-compatible media store are optional. The server process does not automatically start an external PostgreSQL/MinIO stack.

For a disposable local environment:

1. Clone the pinned server revision and verify `git rev-parse HEAD`.
2. Install Go 1.25 or newer.
3. Start the server using the upstream launcher (`./owpengram-server.sh` on Linux, `./owpengram-server.bat` on Windows).
4. Complete the first-run wizard: select embedded PostgreSQL and local disk for the simplest isolated test; set the server identity and client-reachable address; create the first operator.
5. Confirm database migrations completed, the server RSA key exists, and MTProto is listening on the configured address.
6. Keep the admin panel private or behind authenticated HTTPS. Do not expose its bootstrap credentials.

The upstream `deploy/docker-compose.yml` is an optional development example for external PostgreSQL and MinIO, not a production deployment template. It contains development credentials and uses an archived MinIO image; replace credentials and image strategy before any non-disposable deployment. Never run `docker compose down -v` against data that must be retained.

## Network, TLS, and SMS

- Give Desktop a reachable server host and MTProto port; loopback addresses work only when Desktop runs on the same machine.
- Configure the server's advertised IP/address to the address clients can actually reach. Do not advertise a container-only or loopback address to remote clients.
- Publish public web/admin surfaces only through a correctly configured HTTPS reverse proxy with valid certificates. Keep database and object-store ports private. Confirm which client-facing transport is TLS-terminated before claiming TLS coverage; HTTPS for the admin/web surface does not by itself prove TLS on the raw MTProto TCP listener.
- Configure a real OTP delivery provider using the server's supported SMS webhook or SMTP delivery settings. Keep webhook secrets and SMTP credentials in the server's untracked `.env` or secret manager. Do not use the development login code `12345` outside an isolated local test.
- Before accepting a real phone number, verify provider delivery, expiry, resend behavior, rate limits, and failure handling.

## Desktop connection and test procedure

1. Start the pinned Desktop build and add/select the test OpenGram server using its reachable host and port through the existing server-selection UI.
2. Verify the selected server identity and DC configuration point to the test server. Capture network/server logs proving no auth request silently reaches Telegram production DCs.
3. Use a dedicated test phone/account and perform send-code → receive OTP → sign-in. Record redacted request outcomes and server build/version.
4. Verify the self-user profile is loaded and matches the test account.
5. Verify contacts load, including an empty-contact case and a test contact if available.
6. Verify dialogs load and messages/users/chats are populated in the existing Desktop data model.
7. Verify pinned dialogs appear and retain their ordering.
8. Close Desktop normally, relaunch it, and verify the same account/session is restored without a new OTP. Confirm the restored account still targets the test server.
9. Repeat invalid/expired OTP and password-required cases when the test account/server configuration can exercise them.
10. Save sanitized client/server logs, timestamps, build hashes, and screenshots; redact phone numbers, OTPs, auth keys, session files, tokens, cookies, and personal message content.


## Local-only test profile (no VPS)

For the first isolated test, keep the server and Desktop on the same computer. This avoids DNS, public TLS, and an external SMS provider:

### Windows

1. Install **Go 1.25.0+** and Git for Windows. The pinned upstream `.bat` launcher states that Go is its only build prerequisite; a separate Visual C++ Redistributable installation is not listed as a prerequisite by that launcher.
2. From the AstralGram repository, run the helper (it clones the exact pinned revision into `%USERPROFILE%\\AstralGram-OpenGram-Server`, verifies the checkout, then invokes the upstream launcher):
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\\scripts\\Start-OpenGram-Local.ps1
   ```
   To choose another destination, pass `-InstallDir 'D:\\path\\to\\owpengram-server'`. The helper does not install software or alter existing checkouts; an existing directory is reused only when it is a clean checkout at the exact pinned commit.
3. Keep the launcher window open. Open the admin URL/password printed by the launcher on the same machine and complete first-run setup with **embedded PostgreSQL** and **local disk** media storage. Set the server's client-facing address to loopback for this test.
4. In Desktop, open server selection → Add Server and enter `127.0.0.1:2398` (use the actual MTProto port if changed in setup). Confirm the server identity before signing in.
5. For this isolated development test, use the server's development OTP code (`12345` by default, unless `TELESRV_DEV_AUTH_CODE` was changed). This is not a real SMS delivery test and must never be used on a public/production server.

### Linux

Use the same pinned checkout and Go 1.25+, then run `./owpengram-server.sh`. Complete the same first-run wizard with embedded PostgreSQL and local-disk storage. Add `127.0.0.1:2398` in Desktop.

### Local test boundaries

- Public DNS and a publicly trusted TLS certificate are not needed for a loopback-only test. Do not expose the admin panel, database, or local storage service to the network.
- The development OTP path validates the local sign-in flow only; it does not validate SMS provider delivery, resend/expiry policy, or production anti-abuse controls.
- A successful server start is not an E2E pass. Record separate observed outcomes for authorization, self-profile, contacts, dialogs, pinned dialogs, and restart/session restore.
- Keep the server data directory and Desktop test work directory disposable and backed up before destructive experiments.

### Execution environment limitation observed during preparation

The automation container used to prepare this runbook is Linux with Go 1.23.2, has no Docker executable, and cannot resolve external hosts. It therefore cannot build this pinned server (requires Go 1.25+) or fetch its source/dependencies. This is a limitation of the automation container, not evidence of a defect in the server. No server process or E2E test is claimed as running. The Windows/Linux local steps above must be executed on the machine that will host the test server.

## Acceptance record

No live test has been executed by this change. Fill this table only with observed results from the deployed test instance.

| Check | Status | Evidence to attach |
|---|---|---|
| Server starts; migrations and RSA key ready | BLOCKED — no deployment access | Startup log with secrets removed |
| PostgreSQL healthy | BLOCKED — no deployment access | Health/readiness output |
| Media storage usable | BLOCKED — no deployment access | Upload/download smoke-test result |
| HTTPS certificate and public web/admin route | BLOCKED — no domain/host access | TLS verification and proxy route |
| SMS OTP delivery | BLOCKED — no provider credentials/test number | Redacted provider delivery trace |
| Desktop connects only to selected OpenGram server | BLOCKED — no reachable test endpoint | Client/server connection logs |
| Phone authorization | NOT RUN | Redacted auth trace |
| Self-user profile | NOT RUN | Client result/log |
| Contacts | NOT RUN | Client result/log |
| Dialogs | NOT RUN | Client result/log |
| Pinned dialogs | NOT RUN | Client result/log |
| Restart/session restore | NOT RUN | Before/after restart logs |

## Required access to execute the blocked steps

A real deployment and phone-login test cannot be performed from GitHub source access alone. The operator must provide a reachable test host (or an authorized deployment environment), DNS/domain and TLS control if public HTTPS is required, a real SMS provider configuration and dedicated test number, and an authorized way to inspect deployment logs. Do not send secrets, OTPs, auth keys, or session files in a pull request or chat.

Once those are available, execute the procedure above and replace each BLOCKED/NOT RUN status with PASS or FAIL plus evidence. Keep this PR in Draft until all required E2E checks pass; do not merge as part of this runbook work.
