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
its credentials only through environment variables or the user's local Gradle
properties:

```bash
export ASTRALGRAM_API_ID=123456
export ASTRALGRAM_API_HASH=0123456789abcdef0123456789abcdef
```

The ID must be numeric and the hash must be 32 hexadecimal characters. CI
prefers environment variables over Gradle properties. The default `0`/empty
configuration permits a compile-only debug APK but cannot authenticate users.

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
