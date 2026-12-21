# AstralGram Web build adapter

The pinned Web K source is prepared by:

```bash
python3 scripts/prepare-web-source.py vendor/telegram-web
cd vendor/telegram-web
pnpm install --frozen-lockfile
pnpm run typecheck
pnpm exec vite build
```

The adapter removes Telegram's hard-coded main-domain API ID/hash/push key,
changes the page branding, and lets the client use the OpenGram server's
same-port WebSocket endpoint instead of Telegram's DC subdomains. OpenGram is
one physical DC and aliases protocol DC IDs 1–5, so client/download/upload
connections use the same `wss://host:2398/apiws` endpoint. Set
`VITE_MTPROTO_WS_URL` to the server origin (including scheme and port, but
without `/apiws`) and `VITE_MTPROTO_DC_ID` to the server's configured DC,
normally `2`.

The generated ignored `.env.local` uses safe compile-only defaults:
API ID `0`, empty hash, and `ws://127.0.0.1:2398`. A successful Web build with
those defaults does not log in. For a staging build, export the operator's own
`VITE_API_ID`, `VITE_API_HASH`, `VITE_MTPROTO_WS_URL=wss://<server-host>:2398`,
`VITE_MTPROTO_DC_ID=2`, and `VITE_PUBLIC_URL=https://<web-host>` before running
the preparation/build commands. `VITE_PUBLIC_URL` is consumed by Vite's page
metadata from the build process environment. Use the actual hostnames assigned
to the deployment; do not keep the localhost compile-only endpoint.
Push notifications need an AstralGram-owned push service key and are not enabled
by copying Telegram's key.

The server must have `TELESRV_WEBSOCKET_ENABLE=true` and must allow the Web
client's exact page origin in `TELESRV_WEBSOCKET_ALLOWED_ORIGINS`. For a page
served from a different host, configure the HTTPS/WSS reverse proxy and exact
origin; do not use wildcard origins in production.

CI builds the prepared Web source and uploads the static `dist/` artifact. That
is a compile gate only; phone login, uploads/downloads, push, calls, Stars and
gifts still require an end-to-end staging server.
