# Official Telegram gift pack exporter

This tool converts the supplied official-gifts ZIP snapshot into one portable
OwpenGram/AstralGram gift-pack ZIP per regular gift. It decodes the TL gift catalog and each gift's upgrade-attribute TL file with
the same pinned TL types used by OpenGram Server. The catalog's chat/user vectors
are metadata-only for this export; the exporter skips the newer layer-232 Chat
constructor while continuing to decode every gift using the pinned generated
TL types. It copies referenced TGS documents and preserves:

- Stars prices, conversion values and limited-supply state;
- sold-out state and remaining supply;
- birthday, Premium-only and per-user limits;
- auction metadata available in the snapshot;
- collectible model/pattern/backdrop names, rarity, colors and document IDs;
- default gift background colors, upgrade variant count and source provenance.

## Run

From the repository root:

```bash
go run -C vendor/opengram-server ../../tools/official-gifts-export/main.go \
  -official-zip /path/to/official-gifts.zip \
  -assets-dir vendor/telegram-gifts-assets \
  -out-dir dist/official-gift-packs
```

The OpenGram server module supplies the pinned `owpengram-td` dependency.
The output contains one ZIP per gift and a `report.json`.

## Important import constraints

- The exporter uses the official metadata snapshot as source data; it does not
  mint collectibles, establish ownership, or perform on-chain NFT transfers.
- Gifts without a published collectible attribute file remain regular gifts.
  A gift marked upgradeable but missing its TL attribute file is rejected.
- For gifts without an official limited supply, the server requires a finite
  collectible cap. The default is 1,000,000,000 and can be overridden with
  `-unlimited-collectible-supply`; this is an AstralGram staging policy, not an
  official Telegram supply figure.
- The exporter preserves sold-out and remaining-supply state through the
  AstralGram compatibility patch applied by `opengram-server-build.yml`.
- Packs are staging imports. Review the report and current catalog before
  uploading them to a production server.
- Two catalog gifts in the supplied snapshot have attribute TL files but no positive
  `upgrade_stars` value. Their attribute sets are emitted as separate review-only
  archives, never as active upgrade packs.
- Each importable pack is limited to 32 MiB, each TGS asset to 512 KiB, and each
  collectible attribute kind to 512 entries, matching the server's limits.
