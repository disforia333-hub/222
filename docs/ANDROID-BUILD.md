# AstralGram Android build adapter

The pinned Android source is Telegram Android at the immutable revision recorded in
`integrations/platform-sources.lock.json`. The repository does not rewrite the
upstream gitlink. Before a build, run:

```bash
python3 scripts/prepare-android-source.py vendor/telegram-android
cd vendor/telegram-android
./gradlew :TMessagesProj_App:assembleAfatDebug
```

The adapter changes the Android application ID to `org.astralgram.android`,
sets the app label to AstralGram, removes Telegram-owned API/Firebase/Maps
credentials, and avoids the upstream checked-in signing keystore. Debug builds
use the normal local Android debug keystore. Release builds are not signed until
the operator supplies a separate AstralGram signing configuration.

## Login configuration

Register an application under the operator's own Telegram API account and pass
its credentials and the server's numeric public IP only through environment
variables or the user's local Gradle properties:

```bash
export ASTRALGRAM_API_ID=123456
export ASTRALGRAM_API_HASH=0123456789abcdef0123456789abcdef
export ASTRALGRAM_SERVER_IP=203.0.113.10
export ASTRALGRAM_SERVER_PORT=2398
```

The ID must be numeric and the hash must be 32 hexadecimal characters. The server
IP must be a numeric IPv4/IPv6 address. CI prefers environment variables over
Gradle properties. The default API ID `0`, empty hash and server IP `0.0.0.0`
permit a compile-only debug APK but cannot authenticate or connect. Android routes
all protocol DC IDs 1–5 to the configured OpenGram server at the chosen port.

Firebase push, Google Maps, SafetyNet and Google phone-number verification are
disabled until AstralGram has its own provider configuration and credentials.
Do not copy the upstream Telegram `google-services.json`, Maps key, OAuth client,
or signing keystore into AstralGram. The app ID/hash alone also do not configure
an OpenGram server endpoint: MTProto DC routing and the production server
deployment remain separate integration work.

## Acceptance

- The source preparation script is exercised by `tests/test_prepare_android_source.py`.
- The platform-source workflow builds `assembleAfatDebug` from the pinned source
  and uploads the APK only after a successful build.
- A successful APK build is not a successful login test. Phone OTP, push
  delivery, media, calls, Stars and gifts still require a configured staging
  OpenGram server and provider credentials.
