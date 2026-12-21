# AstralGram iOS simulator build adapter

The pinned Telegram iOS source is prepared by:

```bash
python3 scripts/prepare-ios-source.py vendor/telegram-ios
cd vendor/telegram-ios
python3 build-system/Make/Make.py --cacheDir="$HOME/astralgram-bazel-cache" generateProject \
  --configurationPath=build-system/astralgram-development-configuration.json \
  --codesigningInformationPath=build-system/fake-codesigning \
  --disableProvisioningProfiles --overrideXcodeVersion
python3 build-system/Make/Make.py --cacheDir="$HOME/astralgram-bazel-cache" build \
  --configurationPath=build-system/astralgram-development-configuration.json \
  --codesigningInformationPath=build-system/fake-codesigning \
  --disableProvisioningProfiles --buildNumber=1 \
  --configuration=debug_sim_arm64 --overrideXcodeVersion
```

The adapter creates a private development configuration with bundle ID
`org.astralgram.ios`, URL scheme `astralgram`, no App Store identity, and
operator-owned API ID/hash. It also changes the app display name and routes all
protocol DC IDs 1–5 to the same OpenGram MTProto TCP endpoint. OpenGram defaults
to DC 2 and port 2398; its single-server backend aliases DC IDs 1–5.

## Required configuration

For an actual staging login, set these variables before running the preparation
script:

- `ASTRALGRAM_API_ID` and `ASTRALGRAM_API_HASH`: credentials from the operator's own Telegram API application.
- `ASTRALGRAM_SERVER_IP`: numeric public IPv4/IPv6 address of the OpenGram server.
- `ASTRALGRAM_SERVER_PORT`: TCP listener port (default 2398).
- `ASTRALGRAM_IOS_TEAM_ID`: Apple Developer Team ID only for a later device/archive signing build.
- `ASTRALGRAM_IOS_BUNDLE_ID`: optional bundle ID override.

With no server IP configured, the script deliberately uses `0.0.0.0`: the
simulator app can compile, but it cannot silently fall back to Telegram's public
DCs. API ID `0` and empty hash are also compile-only. Push notifications,
Apple Sign-In, IAP, iCloud, and App Store distribution require AstralGram-owned
Apple capabilities, certificates, products and server credentials; they are
not enabled by borrowing Telegram's configuration.

CI builds an unsigned iOS Simulator app on the pinned upstream source. This is
not an IPA for physical iPhones. A device/archive build still needs an Apple
Team ID, provisioning profiles, certificates, APNs setup and signing secrets.
