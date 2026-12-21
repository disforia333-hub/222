package main

import (
	"archive/zip"
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"os"
	"path"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
	"time"

	"github.com/owpengram/owpengram-td/bin"
	"github.com/owpengram/owpengram-td/tg"
)

const (
	maxAssetBytes = 512 << 10
	maxPackBytes  = 32 << 20
)

type giftDetails struct {
	Upgraded    []giftName `json:"upgraded"`
	Unupgraded  []giftName `json:"unupgraded"`
	RegularGift []giftName `json:"regular_gifts"`
}

type giftName struct {
	ID        string `json:"id"`
	RegularID string `json:"regular_id"`
	ShortName string `json:"short_name"`
	FullName  string `json:"full_name"`
	Emoji     string `json:"emoji"`
}

type packManifest struct {
	PackName    string     `json:"pack_name"`
	Author      string     `json:"author"`
	Description string     `json:"description"`
	Icon        string     `json:"icon"`
	Gifts       []giftSpec `json:"gifts"`
}

type giftSpec struct {
	IDSlug               string            `json:"id_slug"`
	Title                string            `json:"title"`
	Stars                int64             `json:"stars"`
	ConvertStars         int64             `json:"convert_stars"`
	BaseAnimation        string            `json:"base_animation"`
	Limited              bool              `json:"limited,omitempty"`
	AvailabilityTotal    int               `json:"availability_total,omitempty"`
	AvailabilityRemains  int               `json:"availability_remains,omitempty"`
	SoldOut              bool              `json:"sold_out,omitempty"`
	UpgradeVariants      int               `json:"upgrade_variants,omitempty"`
	Background           *backgroundSpec   `json:"background,omitempty"`
	OfficialGiftID       int64             `json:"official_gift_id,string,omitempty"`
	SourceManifestSHA256 string            `json:"source_manifest_sha256,omitempty"`
	OfficialSourceJSON   json.RawMessage   `json:"official_source_json,omitempty"`
	Birthday             bool              `json:"birthday,omitempty"`
	RequirePremium       bool              `json:"require_premium,omitempty"`
	LimitedPerUser       bool              `json:"limited_per_user,omitempty"`
	PerUserTotal         int               `json:"per_user_total,omitempty"`
	ResellMinStars       int64             `json:"resell_min_stars,omitempty"`
	Auction              bool              `json:"auction,omitempty"`
	AuctionSlug          string            `json:"auction_slug,omitempty"`
	GiftsPerRound        int               `json:"gifts_per_round,omitempty"`
	AuctionStartDate     int               `json:"auction_start_date,omitempty"`
	Upgrade              *upgradeSpec      `json:"upgrade,omitempty"`
}

type backgroundSpec struct {
	CenterColor int `json:"center_color"`
	EdgeColor   int `json:"edge_color"`
	TextColor   int `json:"text_color"`
}

type upgradeSpec struct {
	UpgradeStars int64           `json:"upgrade_stars"`
	SupplyTotal  int             `json:"supply_total"`
	SlugPrefix   string          `json:"slug_prefix"`
	Models       []attributeSpec `json:"models"`
	Patterns     []attributeSpec `json:"patterns"`
	Backdrops    []backdropSpec  `json:"backdrops"`
}

type attributeSpec struct {
	Name               string `json:"name"`
	Animation          string `json:"animation"`
	Permille           int    `json:"permille"`
	Crafted            bool   `json:"crafted,omitempty"`
	Rarity             string `json:"rarity,omitempty"`
	OfficialDocumentID int64  `json:"official_document_id,string,omitempty"`
}

type backdropSpec struct {
	Name       string `json:"name"`
	BackdropID int    `json:"backdrop_id,omitempty"`
	Center     string `json:"center"`
	Edge       string `json:"edge"`
	Pattern    string `json:"pattern"`
	Text       string `json:"text"`
	Permille   int    `json:"permille"`
}

type sourceAttribute struct {
	Name       string `json:"name"`
	DocumentID string `json:"document_id,omitempty"`
	BackdropID int    `json:"backdrop_id,omitempty"`
	Rarity     string `json:"rarity"`
	Permille   int    `json:"permille,omitempty"`
	Crafted    bool   `json:"crafted,omitempty"`
	Center     string `json:"center,omitempty"`
	Edge       string `json:"edge,omitempty"`
	Pattern    string `json:"pattern,omitempty"`
	Text       string `json:"text,omitempty"`
}

type sourceGift struct {
	GiftID              string            `json:"gift_id"`
	Title               string            `json:"title"`
	Stars               int64             `json:"stars"`
	ConvertStars        int64             `json:"convert_stars"`
	Limited             bool              `json:"limited"`
	AvailabilityTotal   int               `json:"availability_total"`
	AvailabilityRemains int               `json:"availability_remains"`
	SoldOut             bool              `json:"sold_out"`
	Birthday            bool              `json:"birthday"`
	RequirePremium      bool              `json:"require_premium"`
	LimitedPerUser      bool              `json:"limited_per_user"`
	PerUserTotal        int               `json:"per_user_total,omitempty"`
	ResellMinStars      int64             `json:"resell_min_stars,omitempty"`
	Auction             bool              `json:"auction"`
	AuctionSlug         string            `json:"auction_slug,omitempty"`
	GiftsPerRound       int               `json:"gifts_per_round,omitempty"`
	AuctionStartDate    int               `json:"auction_start_date,omitempty"`
	UpgradeStars        int64             `json:"upgrade_stars,omitempty"`
	UpgradeVariants     int               `json:"upgrade_variants,omitempty"`
	BaseDocumentID      string            `json:"base_document_id"`
	Background          *backgroundSpec   `json:"background,omitempty"`
	Models              []sourceAttribute `json:"models,omitempty"`
	Patterns            []sourceAttribute `json:"patterns,omitempty"`
	Backdrops           []sourceAttribute `json:"backdrops,omitempty"`
	SourceManifestSHA256 string           `json:"source_manifest_sha256"`
	SourceArchiveSHA256   string           `json:"source_archive_sha256"`
}

type giftResult struct {
	GiftID       string `json:"gift_id"`
	Title        string `json:"title"`
	Status       string `json:"status"`
	Pack         string `json:"pack,omitempty"`
	SizeBytes    int    `json:"size_bytes,omitempty"`
	Models       int    `json:"models,omitempty"`
	Patterns     int    `json:"patterns,omitempty"`
	Backdrops    int    `json:"backdrops,omitempty"`
	ReviewPack   string `json:"review_pack,omitempty"`
	ReviewError  string `json:"review_error,omitempty"`
	Error        string `json:"error,omitempty"`
}

type report struct {
	SourceManifestSHA256 string       `json:"source_manifest_sha256"`
	SourceArchiveSHA256   string       `json:"source_archive_sha256"`
	GiftsTotal            int          `json:"gifts_total"`
	PacksCreated          int          `json:"packs_created"`
	ActiveUpgradeSets     int          `json:"active_upgrade_sets"`
	GiftsFailed           int          `json:"gifts_failed"`
	AttributeReviewPacks  int          `json:"attribute_review_packs"`
	AttributeReviewErrors int          `json:"attribute_review_errors"`
	Results               []giftResult `json:"results"`
}

func main() {
	officialZip := flag.String("official-zip", "", "path to official-gifts.zip")
	assetsDir := flag.String("assets-dir", "vendor/telegram-gifts-assets", "pinned Telegram gift assets repository")
	outDir := flag.String("out-dir", "dist/official-gift-packs", "directory for generated one-gift pack ZIPs")
	unlimitedSupply := flag.Int("unlimited-collectible-supply", 1000000000, "internal cap used for gifts without an official limited supply")
	flag.Parse()

	if strings.TrimSpace(*officialZip) == "" {
		flag.Usage()
		os.Exit(2)
	}
	if *unlimitedSupply <= 0 {
		fatalf("unlimited-collectible-supply must be positive")
	}
	if err := run(*officialZip, *assetsDir, *outDir, *unlimitedSupply); err != nil {
		fatalf("%v", err)
	}
}

func run(officialZip, assetsDir, outDir string, unlimitedSupply int) error {
	zr, err := zip.OpenReader(officialZip)
	if err != nil {
		return fmt.Errorf("open official archive: %w", err)
	}
	defer zr.Close()

	entries := make(map[string]*zip.File, len(zr.File))
	for _, f := range zr.File {
		if !f.FileInfo().IsDir() {
			entries[f.Name] = f
		}
	}
	catalogBytes, err := readEntry(entries, "official-gifts/catalog.tl")
	if err != nil {
		return err
	}
	sourceHash, err := sourceManifestHash(entries)
	if err != nil {
		return err
	}
	archiveHash, err := fileSHA256(officialZip)
	if err != nil {
		return fmt.Errorf("hash official archive: %w", err)
	}
	names, err := loadGiftNames(filepath.Join(assetsDir, "Gifts_Details.json"))
	if err != nil {
		return err
	}

	gifts, err := decodeCatalog(catalogBytes)
	if err != nil {
		return fmt.Errorf("decode catalog.tl: %w", err)
	}

	if err := os.MkdirAll(outDir, 0o755); err != nil {
		return fmt.Errorf("create output directory: %w", err)
	}
	result := report{SourceManifestSHA256: sourceHash, SourceArchiveSHA256: archiveHash, GiftsTotal: len(gifts)}
	for _, class := range gifts {
		gift, ok := class.(*tg.StarGift)
		if !ok {
			result.GiftsFailed++
			result.Results = append(result.Results, giftResult{Status: "failed", Error: fmt.Sprintf("unexpected catalog gift constructor %T", class)})
			continue
		}
		outcome := giftResult{GiftID: strconv.FormatInt(gift.ID, 10)}
		packName, packBytes, spec, err := buildGiftPack(entries, gift, names, sourceHash, archiveHash, unlimitedSupply)
		if err != nil {
			outcome.Status, outcome.Error = "failed", err.Error()
			result.GiftsFailed++
			result.Results = append(result.Results, outcome)
			continue
		}
		outcome.Title = spec.Title
		outcome.Models = 0
		outcome.Patterns = 0
		outcome.Backdrops = 0
		if spec.Upgrade != nil {
			result.ActiveUpgradeSets++
			outcome.Models = len(spec.Upgrade.Models)
			outcome.Patterns = len(spec.Upgrade.Patterns)
			outcome.Backdrops = len(spec.Upgrade.Backdrops)
		}
		if len(packBytes) > maxPackBytes {
			outcome.Status, outcome.Error = "failed", fmt.Sprintf("pack is %d bytes; server upload limit is %d", len(packBytes), maxPackBytes)
			result.GiftsFailed++
			result.Results = append(result.Results, outcome)
			continue
		}
		fileName := packName + ".zip"
		if err := os.WriteFile(filepath.Join(outDir, fileName), packBytes, 0o644); err != nil {
			outcome.Status, outcome.Error = "failed", fmt.Sprintf("write pack: %v", err)
			result.GiftsFailed++
			result.Results = append(result.Results, outcome)
			continue
		}
		outcome.Status, outcome.Pack, outcome.SizeBytes = "created", fileName, len(packBytes)
		result.PacksCreated++
		if spec.Upgrade == nil {
			upgradePath := fmt.Sprintf("official-gifts/upgrade-attributes/%d.tl", gift.ID)
			if _, exists := entries[upgradePath]; exists {
				reviewName, reviewBytes, counts, reviewErr := buildAttributeReview(entries, gift, spec.Title, sourceHash, archiveHash)
				if reviewErr != nil {
					outcome.ReviewError = reviewErr.Error()
					result.AttributeReviewErrors++
				} else if len(reviewBytes) > maxPackBytes {
					outcome.ReviewError = fmt.Sprintf("review archive is %d bytes; review bundle limit is %d", len(reviewBytes), maxPackBytes)
					result.AttributeReviewErrors++
				} else {
					reviewDir := filepath.Join(outDir, "review")
					if err := os.MkdirAll(reviewDir, 0o755); err != nil {
						outcome.ReviewError = fmt.Sprintf("create review directory: %v", err)
						result.AttributeReviewErrors++
					} else if err := os.WriteFile(filepath.Join(reviewDir, reviewName), reviewBytes, 0o644); err != nil {
						outcome.ReviewError = fmt.Sprintf("write review archive: %v", err)
						result.AttributeReviewErrors++
					} else {
						outcome.ReviewPack = filepath.ToSlash(filepath.Join("review", reviewName))
						outcome.Models, outcome.Patterns, outcome.Backdrops = counts[0], counts[1], counts[2]
						result.AttributeReviewPacks++
					}
				}
			}
		}
		result.Results = append(result.Results, outcome)
	}

	reportBytes, err := json.MarshalIndent(result, "", "  ")
	if err != nil {
		return fmt.Errorf("marshal report: %w", err)
	}
	if err := os.WriteFile(filepath.Join(outDir, "report.json"), append(reportBytes, '\n'), 0o644); err != nil {
		return fmt.Errorf("write report: %w", err)
	}
	fmt.Printf("Official gift export: %d gifts, %d packs, %d active upgrade sets, %d review-only attribute sets, %d failed\n", result.GiftsTotal, result.PacksCreated, result.ActiveUpgradeSets, result.AttributeReviewPacks, result.GiftsFailed)
	fmt.Printf("Source metadata SHA-256: %s\n", sourceHash)
	if result.GiftsFailed > 0 || result.AttributeReviewErrors > 0 {
		return fmt.Errorf("%d gift packs failed and %d attribute reviews failed; see %s/report.json", result.GiftsFailed, result.AttributeReviewErrors, outDir)
	}
	return nil
}

func resolveGiftTitle(title string, hasTitle bool, giftID int64, names map[string]string) string {
	id := strconv.FormatInt(giftID, 10)
	title = strings.TrimSpace(title)
	genericTitle := !hasTitle || title == "" || strings.EqualFold(title, "Gift "+id)
	if genericTitle {
		if catalogName := strings.TrimSpace(names[id]); catalogName != "" {
			return catalogName
		}
	}
	if title != "" {
		return title
	}
	return "Gift " + id
}

func buildGiftPack(entries map[string]*zip.File, gift *tg.StarGift, names map[string]string, sourceHash, archiveHash string, unlimitedSupply int) (string, []byte, giftSpec, error) {
	if gift.ID <= 0 || gift.Sticker == nil {
		return "", nil, giftSpec{}, fmt.Errorf("gift %d has invalid ID or missing sticker document", gift.ID)
	}
	title, hasTitle := gift.GetTitle()
	title = resolveGiftTitle(title, hasTitle, gift.ID, names)
	baseDocID := gift.Sticker.GetID()
	assets := make(map[string][]byte)
	basePath, err := addDocumentAsset(entries, assets, baseDocID, "base")
	if err != nil {
		return "", nil, giftSpec{}, fmt.Errorf("gift %q base animation: %w", title, err)
	}

	total, hasTotal := gift.GetAvailabilityTotal()
	remains, hasRemains := gift.GetAvailabilityRemains()
	if gift.Limited {
		if !hasTotal || total <= 0 {
			return "", nil, giftSpec{}, fmt.Errorf("gift %q is limited but has no positive availability_total", title)
		}
		if !hasRemains {
			if gift.SoldOut {
				remains = 0
			} else {
				remains = total
			}
		}
		if gift.SoldOut {
			remains = 0
		}
	} else {
		total, remains = 0, 0
	}
	if gift.SoldOut && !gift.Limited {
		return "", nil, giftSpec{}, fmt.Errorf("gift %q is sold out but not marked limited", title)
	}
	soldOut := gift.SoldOut || (gift.Limited && remains == 0)

	perUserTotal, hasPerUserTotal := gift.GetPerUserTotal()
	if gift.LimitedPerUser && (!hasPerUserTotal || perUserTotal <= 0) {
		return "", nil, giftSpec{}, fmt.Errorf("gift %q is limited per user but has no per_user_total", title)
	}
	resellMinStars, _ := gift.GetResellMinStars()
	auctionSlug, hasAuctionSlug := gift.GetAuctionSlug()
	giftsPerRound, hasGiftsPerRound := gift.GetGiftsPerRound()
	auctionStartDate, _ := gift.GetAuctionStartDate()
	if gift.Auction && (!hasAuctionSlug || strings.TrimSpace(auctionSlug) == "" || !hasGiftsPerRound || giftsPerRound <= 0 || total <= 0) {
		return "", nil, giftSpec{}, fmt.Errorf("gift %q has incomplete auction metadata", title)
	}
	upgradeStars, hasUpgrade := gift.GetUpgradeStars()
	var upgrade *upgradeSpec
	var sourceModels, sourcePatterns, sourceBackdrops []sourceAttribute
	if hasUpgrade && upgradeStars > 0 {
		upgradePath := fmt.Sprintf("official-gifts/upgrade-attributes/%d.tl", gift.ID)
		raw, err := readEntry(entries, upgradePath)
		if err != nil {
			return "", nil, giftSpec{}, fmt.Errorf("gift %q: missing upgrade attributes: %w", title, err)
		}
		var attributes tg.PaymentsStarGiftUpgradeAttributes
		attrBuf := &bin.Buffer{}
		attrBuf.ResetTo(raw)
		if err := attrBuf.Decode(&attributes); err != nil {
			return "", nil, giftSpec{}, fmt.Errorf("gift %q: decode upgrade attributes: %w", title, err)
		}
		if attrBuf.Len() != 0 {
			return "", nil, giftSpec{}, fmt.Errorf("gift %q: upgrade attributes have %d trailing bytes", title, attrBuf.Len())
		}
		models, patterns, backdrops, srcModels, srcPatterns, srcBackdrops, err := convertAttributes(entries, assets, attributes.Attributes)
		if err != nil {
			return "", nil, giftSpec{}, fmt.Errorf("gift %q: %w", title, err)
		}
		supply := unlimitedSupply
		if gift.Limited {
			supply = total
		}
		upgrade = &upgradeSpec{
			UpgradeStars: upgradeStars,
			SupplyTotal:  supply,
			SlugPrefix:   "ag-" + strconv.FormatInt(gift.ID, 10),
			Models:       models,
			Patterns:     patterns,
			Backdrops:    backdrops,
		}
		sourceModels, sourcePatterns, sourceBackdrops = srcModels, srcPatterns, srcBackdrops
	}

	var background *backgroundSpec
	if bg, ok := gift.GetBackground(); ok {
		background = &backgroundSpec{CenterColor: bg.CenterColor, EdgeColor: bg.EdgeColor, TextColor: bg.TextColor}
	}
	variants, _ := gift.GetUpgradeVariants()
	idSlug := "official-" + strconv.FormatInt(gift.ID, 10)
	spec := giftSpec{
		IDSlug: idSlug, Title: title, Stars: gift.Stars, ConvertStars: gift.ConvertStars,
		BaseAnimation: basePath, Limited: gift.Limited, AvailabilityTotal: total,
		AvailabilityRemains: remains, SoldOut: soldOut, UpgradeVariants: variants,
		Background: background, OfficialGiftID: gift.ID, SourceManifestSHA256: sourceHash,
		Birthday: gift.Birthday, RequirePremium: gift.RequirePremium,
		LimitedPerUser: gift.LimitedPerUser, PerUserTotal: perUserTotal,
		ResellMinStars: resellMinStars, Auction: gift.Auction, AuctionSlug: auctionSlug,
		GiftsPerRound: giftsPerRound, AuctionStartDate: auctionStartDate, Upgrade: upgrade,
	}
	source := sourceGift{
		GiftID: strconv.FormatInt(gift.ID, 10), Title: title, Stars: gift.Stars, ConvertStars: gift.ConvertStars,
		Limited: gift.Limited, AvailabilityTotal: total, AvailabilityRemains: remains, SoldOut: soldOut,
		Birthday: gift.Birthday, RequirePremium: gift.RequirePremium, LimitedPerUser: gift.LimitedPerUser,
		PerUserTotal: perUserTotal, ResellMinStars: resellMinStars, Auction: gift.Auction,
		AuctionSlug: auctionSlug, GiftsPerRound: giftsPerRound, AuctionStartDate: auctionStartDate,
		UpgradeStars: upgradeStars, UpgradeVariants: variants, BaseDocumentID: strconv.FormatInt(baseDocID, 10),
		Background: background, Models: sourceModels, Patterns: sourcePatterns, Backdrops: sourceBackdrops,
		SourceManifestSHA256: sourceHash, SourceArchiveSHA256: archiveHash,
	}
	sourceJSON, err := json.Marshal(source)
	if err != nil {
		return "", nil, giftSpec{}, fmt.Errorf("gift %q: marshal source metadata: %w", title, err)
	}
	spec.OfficialSourceJSON = sourceJSON

	manifest := packManifest{
		PackName: "AstralGram Official Gift - " + title,
		Author: "AstralGram",
		Description: "Staging import generated from a pinned Telegram gift snapshot. Verify current prices and supply before publishing.",
		Icon: idSlug,
		Gifts: []giftSpec{spec},
	}
	manifestBytes, err := json.MarshalIndent(manifest, "", "  ")
	if err != nil {
		return "", nil, giftSpec{}, fmt.Errorf("gift %q: marshal pack manifest: %w", title, err)
	}
	assets["pack.json"] = append(manifestBytes, '\n')
	packBytes, err := deterministicZip(assets)
	if err != nil {
		return "", nil, giftSpec{}, err
	}
	return idSlug, packBytes, spec, nil
}


func buildAttributeReview(entries map[string]*zip.File, gift *tg.StarGift, title, sourceHash, archiveHash string) (string, []byte, [3]int, error) {
	var counts [3]int
	upgradePath := fmt.Sprintf("official-gifts/upgrade-attributes/%d.tl", gift.ID)
	raw, err := readEntry(entries, upgradePath)
	if err != nil {
		return "", nil, counts, err
	}
	var attributes tg.PaymentsStarGiftUpgradeAttributes
	buf := &bin.Buffer{}
	buf.ResetTo(raw)
	if err := buf.Decode(&attributes); err != nil {
		return "", nil, counts, fmt.Errorf("decode review attributes: %w", err)
	}
	if buf.Len() != 0 {
		return "", nil, counts, fmt.Errorf("review attributes have %d trailing bytes", buf.Len())
	}
	assets := make(map[string][]byte)
	models, patterns, backdrops, srcModels, srcPatterns, srcBackdrops, err := convertAttributes(entries, assets, attributes.Attributes)
	if err != nil {
		return "", nil, counts, err
	}
	counts = [3]int{len(models), len(patterns), len(backdrops)}
	review := map[string]any{
		"status": "review-only",
		"reason": "the official catalog snapshot has no positive upgrade_stars value for this gift; attributes are preserved but not activated",
		"gift_id": strconv.FormatInt(gift.ID, 10),
		"title": title,
		"upgrade_stars_in_catalog": 0,
		"source_manifest_sha256": sourceHash,
		"source_archive_sha256": archiveHash,
		"models": models,
		"patterns": patterns,
		"backdrops": backdrops,
		"source_attributes": map[string]any{
			"models": srcModels,
			"patterns": srcPatterns,
			"backdrops": srcBackdrops,
		},
	}
	data, err := json.MarshalIndent(review, "", "  ")
	if err != nil {
		return "", nil, counts, fmt.Errorf("marshal review metadata: %w", err)
	}
	assets["review.json"] = append(data, '\n')
	bundle, err := deterministicZip(assets)
	if err != nil {
		return "", nil, counts, err
	}
	return fmt.Sprintf("official-%d-attributes-review.zip", gift.ID), bundle, counts, nil
}

func convertAttributes(entries map[string]*zip.File, assets map[string][]byte, attrs []tg.StarGiftAttributeClass) ([]attributeSpec, []attributeSpec, []backdropSpec, []sourceAttribute, []sourceAttribute, []sourceAttribute, error) {
	var models, patterns []attributeSpec
	var backdrops []backdropSpec
	var srcModels, srcPatterns, srcBackdrops []sourceAttribute
	for _, item := range attrs {
		switch a := item.(type) {
		case *tg.StarGiftAttributeModel:
			if a.Document == nil {
				return nil, nil, nil, nil, nil, nil, fmt.Errorf("model %q has no document", a.Name)
			}
			kind, permille, err := rarityInfo(a.Rarity)
			if err != nil {
				return nil, nil, nil, nil, nil, nil, fmt.Errorf("model %q: %w", a.Name, err)
			}
			if a.Crafted != (kind != "permille") {
				return nil, nil, nil, nil, nil, nil, fmt.Errorf("model %q has incompatible crafted/rarity combination", a.Name)
			}
			docID := a.Document.GetID()
			assetPath, err := addDocumentAsset(entries, assets, docID, "attribute")
			if err != nil {
				return nil, nil, nil, nil, nil, nil, fmt.Errorf("model %q: %w", a.Name, err)
			}
			models = append(models, attributeSpec{Name: a.Name, Animation: assetPath, Permille: permille, Crafted: a.Crafted, Rarity: kind, OfficialDocumentID: docID})
			srcModels = append(srcModels, sourceAttribute{Name: a.Name, DocumentID: strconv.FormatInt(docID, 10), Rarity: kind, Permille: permille, Crafted: a.Crafted})
		case *tg.StarGiftAttributePattern:
			if a.Document == nil {
				return nil, nil, nil, nil, nil, nil, fmt.Errorf("pattern %q has no document", a.Name)
			}
			kind, permille, err := rarityInfo(a.Rarity)
			if err != nil || kind != "permille" {
				return nil, nil, nil, nil, nil, nil, fmt.Errorf("pattern %q must have permille rarity", a.Name)
			}
			docID := a.Document.GetID()
			assetPath, err := addDocumentAsset(entries, assets, docID, "attribute")
			if err != nil {
				return nil, nil, nil, nil, nil, nil, fmt.Errorf("pattern %q: %w", a.Name, err)
			}
			patterns = append(patterns, attributeSpec{Name: a.Name, Animation: assetPath, Permille: permille, Rarity: kind, OfficialDocumentID: docID})
			srcPatterns = append(srcPatterns, sourceAttribute{Name: a.Name, DocumentID: strconv.FormatInt(docID, 10), Rarity: kind, Permille: permille})
		case *tg.StarGiftAttributeBackdrop:
			kind, permille, err := rarityInfo(a.Rarity)
			if err != nil || kind != "permille" {
				return nil, nil, nil, nil, nil, nil, fmt.Errorf("backdrop %q must have permille rarity", a.Name)
			}
			b := backdropSpec{
				Name: a.Name, BackdropID: a.BackdropID, Center: rgb(a.CenterColor), Edge: rgb(a.EdgeColor),
				Pattern: rgb(a.PatternColor), Text: rgb(a.TextColor), Permille: permille,
			}
			backdrops = append(backdrops, b)
			srcBackdrops = append(srcBackdrops, sourceAttribute{
				Name: a.Name, BackdropID: a.BackdropID, Rarity: kind, Permille: permille,
				Center: b.Center, Edge: b.Edge, Pattern: b.Pattern, Text: b.Text,
			})
		default:
			return nil, nil, nil, nil, nil, nil, fmt.Errorf("unsupported gift attribute constructor %T", item)
		}
	}
	if len(models) < 2 || len(patterns) < 2 || len(backdrops) < 2 {
		return nil, nil, nil, nil, nil, nil, fmt.Errorf("collectible pool requires at least two models, patterns and backdrops")
	}
	if len(models) > 512 || len(patterns) > 512 || len(backdrops) > 512 {
		return nil, nil, nil, nil, nil, nil, fmt.Errorf("collectible attribute count exceeds the server limit of 512 per kind")
	}
	return models, patterns, backdrops, srcModels, srcPatterns, srcBackdrops, nil
}

func rarityInfo(r tg.StarGiftAttributeRarityClass) (string, int, error) {
	switch value := r.(type) {
	case *tg.StarGiftAttributeRarity:
		if value.Permille <= 0 || value.Permille > 1000 {
			return "", 0, fmt.Errorf("permille rarity %d is out of range", value.Permille)
		}
		return "permille", value.Permille, nil
	case *tg.StarGiftAttributeRarityUncommon:
		return "uncommon", 0, nil
	case *tg.StarGiftAttributeRarityRare:
		return "rare", 0, nil
	case *tg.StarGiftAttributeRarityEpic:
		return "epic", 0, nil
	case *tg.StarGiftAttributeRarityLegendary:
		return "legendary", 0, nil
	default:
		return "", 0, fmt.Errorf("unsupported rarity constructor %T", r)
	}
}

func addDocumentAsset(entries map[string]*zip.File, assets map[string][]byte, documentID int64, prefix string) (string, error) {
	if documentID <= 0 {
		return "", fmt.Errorf("invalid document ID %d", documentID)
	}
	name := fmt.Sprintf("official-gifts/documents/%d.tgs", documentID)
	data, err := readEntry(entries, name)
	if err != nil {
		return "", err
	}
	if len(data) == 0 || len(data) > maxAssetBytes {
		return "", fmt.Errorf("document %d has invalid TGS size %d", documentID, len(data))
	}
	assetPath := fmt.Sprintf("assets/%s-%d.tgs", prefix, documentID)
	assets[assetPath] = data
	return assetPath, nil
}

func loadGiftNames(fileName string) (map[string]string, error) {
	if strings.TrimSpace(fileName) == "" {
		return map[string]string{}, nil
	}
	data, err := os.ReadFile(fileName)
	if err != nil {
		return nil, fmt.Errorf("read gift details %s: %w", fileName, err)
	}
	var details giftDetails
	if err := json.Unmarshal(data, &details); err != nil {
		return nil, fmt.Errorf("parse gift details: %w", err)
	}
	names := make(map[string]string)
	add := func(id, name, emoji string) {
		id, name, emoji = strings.TrimSpace(id), strings.TrimSpace(name), strings.TrimSpace(emoji)
		if id == "" {
			return
		}
		if name == "" || strings.HasPrefix(strings.ToLower(name), "gift ") {
			if emoji != "" {
				name = fmt.Sprintf("Gift %s #%s", emoji, id)
			} else if name == "" {
				name = "Gift " + id
			}
		}
		if _, exists := names[id]; !exists {
			names[id] = name
		}
	}
	for _, item := range details.Upgraded {
		add(item.RegularID, firstNonEmpty(item.FullName, item.ShortName), item.Emoji)
	}
	for _, item := range details.Unupgraded {
		add(item.ID, firstNonEmpty(item.FullName, item.ShortName), item.Emoji)
	}
	for _, item := range details.RegularGift {
		add(item.ID, firstNonEmpty(item.FullName, item.ShortName), item.Emoji)
	}
	return names, nil
}


const chatLayer232TypeID uint32 = 0xd49f34c6

// decodeCatalog reads the gifts vector with the pinned TL decoders and skips
// chat constructor layer 232, which is newer than the ChatClass union in the
// server's pinned owpengram-td module. Chat/user records are metadata only for
// this export; they are not needed to build gift packs.
func decodeCatalog(data []byte) ([]tg.StarGiftClass, error) {
	buf := &bin.Buffer{}
	buf.ResetTo(data)
	if err := buf.ConsumeID(tg.PaymentsStarGiftsTypeID); err != nil {
		return nil, fmt.Errorf("payments.starGifts constructor: %w", err)
	}
	if _, err := buf.Int(); err != nil { // catalog hash
		return nil, fmt.Errorf("payments.starGifts hash: %w", err)
	}
	giftCount, err := buf.VectorHeader()
	if err != nil {
		return nil, fmt.Errorf("payments.starGifts gifts vector: %w", err)
	}
	gifts := make([]tg.StarGiftClass, 0, giftCount)
	for i := 0; i < giftCount; i++ {
		gift, err := tg.DecodeStarGift(buf)
		if err != nil {
			return nil, fmt.Errorf("gift[%d]: %w", i, err)
		}
		gifts = append(gifts, gift)
	}
	chatCount, err := buf.VectorHeader()
	if err != nil {
		return nil, fmt.Errorf("payments.starGifts chats vector: %w", err)
	}
	for i := 0; i < chatCount; i++ {
		id, err := buf.PeekID()
		if err != nil {
			return nil, fmt.Errorf("chat[%d] constructor: %w", i, err)
		}
		if id == chatLayer232TypeID {
			if err := skipChatLayer232(buf); err != nil {
				return nil, fmt.Errorf("chat[%d] layer 232: %w", i, err)
			}
			continue
		}
		if _, err := tg.DecodeChat(buf); err != nil {
			return nil, fmt.Errorf("chat[%d]: %w", i, err)
		}
	}
	userCount, err := buf.VectorHeader()
	if err != nil {
		return nil, fmt.Errorf("payments.starGifts users vector: %w", err)
	}
	for i := 0; i < userCount; i++ {
		if _, err := tg.DecodeUser(buf); err != nil {
			return nil, fmt.Errorf("user[%d]: %w", i, err)
		}
	}
	if buf.Len() != 0 {
		return nil, fmt.Errorf("catalog.tl has %d trailing bytes", buf.Len())
	}
	return gifts, nil
}

func skipChatLayer232(buf *bin.Buffer) error {
	if err := buf.ConsumeID(chatLayer232TypeID); err != nil {
		return err
	}
	flags, err := buf.Uint32()
	if err != nil {
		return err
	}
	flags2, err := buf.Uint32()
	if err != nil {
		return err
	}
	if _, err := buf.Long(); err != nil { // id
		return err
	}
	if flags&(1<<13) != 0 { // access_hash
		if _, err := buf.Long(); err != nil { return err }
	}
	if _, err := buf.String(); err != nil { // title
		return err
	}
	if flags&(1<<6) != 0 { // username
		if _, err := buf.String(); err != nil { return err }
	}
	if _, err := tg.DecodeChatPhoto(buf); err != nil {
		return err
	}
	if _, err := buf.Int(); err != nil { // date
		return err
	}
	if flags&(1<<9) != 0 { // restriction_reason: Vector<RestrictionReason>
		n, err := buf.VectorHeader()
		if err != nil { return err }
		for i := 0; i < n; i++ {
			var value tg.RestrictionReason
			if err := value.Decode(buf); err != nil { return err }
		}
	}
	if flags&(1<<14) != 0 {
		var value tg.ChatAdminRights
		if err := value.Decode(buf); err != nil { return err }
	}
	if flags&(1<<15) != 0 {
		var value tg.ChatBannedRights
		if err := value.Decode(buf); err != nil { return err }
	}
	if flags&(1<<18) != 0 {
		var value tg.ChatBannedRights
		if err := value.Decode(buf); err != nil { return err }
	}
	if flags&(1<<17) != 0 { // participants_count
		if _, err := buf.Int(); err != nil { return err }
	}
	if flags2&(1<<0) != 0 { // usernames: Vector<Username>
		n, err := buf.VectorHeader()
		if err != nil { return err }
		for i := 0; i < n; i++ {
			var value tg.Username
			if err := value.Decode(buf); err != nil { return err }
		}
	}
	if flags2&(1<<4) != 0 {
		var value tg.RecentStory
		if err := value.Decode(buf); err != nil { return err }
	}
	if flags2&(1<<7) != 0 {
		if _, err := tg.DecodePeerColor(buf); err != nil { return err }
	}
	if flags2&(1<<8) != 0 {
		if _, err := tg.DecodePeerColor(buf); err != nil { return err }
	}
	if flags2&(1<<9) != 0 {
		if _, err := tg.DecodeEmojiStatus(buf); err != nil { return err }
	}
	if flags2&(1<<10) != 0 { // level
		if _, err := buf.Int(); err != nil { return err }
	}
	if flags2&(1<<11) != 0 { // subscription_until_date
		if _, err := buf.Int(); err != nil { return err }
	}
	if flags2&(1<<13) != 0 { // bot_verification_icon
		if _, err := buf.Long(); err != nil { return err }
	}
	if flags2&(1<<14) != 0 { // send_paid_messages_stars
		if _, err := buf.Long(); err != nil { return err }
	}
	if flags2&(1<<18) != 0 { // linked_monoforum_id
		if _, err := buf.Long(); err != nil { return err }
	}
	if flags2&(1<<20) != 0 { // linked_community_id
		if _, err := buf.Long(); err != nil { return err }
	}
	return nil
}

func fileSHA256(fileName string) (string, error) {
	f, err := os.Open(fileName)
	if err != nil {
		return "", err
	}
	defer f.Close()
	h := sha256.New()
	if _, err := io.Copy(h, f); err != nil {
		return "", err
	}
	return hex.EncodeToString(h.Sum(nil)), nil
}

func sourceManifestHash(entries map[string]*zip.File) (string, error) {
	names := make([]string, 0)
	for name := range entries {
		if name == "official-gifts/catalog.tl" || (strings.HasPrefix(name, "official-gifts/upgrade-attributes/") && strings.HasSuffix(name, ".tl")) {
			names = append(names, name)
		}
	}
	sort.Strings(names)
	if len(names) == 0 || names[0] != "official-gifts/catalog.tl" {
		return "", fmt.Errorf("official catalog metadata files are missing")
	}
	h := sha256.New()
	for _, name := range names {
		_, _ = io.WriteString(h, name)
		_, _ = h.Write([]byte{0})
		f, err := entries[name].Open()
		if err != nil {
			return "", fmt.Errorf("open %s: %w", name, err)
		}
		_, copyErr := io.Copy(h, f)
		closeErr := f.Close()
		if copyErr != nil {
			return "", fmt.Errorf("hash %s: %w", name, copyErr)
		}
		if closeErr != nil {
			return "", fmt.Errorf("close %s: %w", name, closeErr)
		}
		_, _ = h.Write([]byte{0})
	}
	return hex.EncodeToString(h.Sum(nil)), nil
}

func readEntry(entries map[string]*zip.File, name string) ([]byte, error) {
	f, ok := entries[name]
	if !ok {
		return nil, fmt.Errorf("archive entry %q is missing", name)
	}
	if f.UncompressedSize64 > maxAssetBytes && strings.HasSuffix(name, ".tgs") {
		return nil, fmt.Errorf("archive entry %q exceeds the %d-byte asset limit", name, maxAssetBytes)
	}
	rc, err := f.Open()
	if err != nil {
		return nil, fmt.Errorf("open archive entry %q: %w", name, err)
	}
	defer rc.Close()
	data, err := io.ReadAll(rc)
	if err != nil {
		return nil, fmt.Errorf("read archive entry %q: %w", name, err)
	}
	return data, nil
}

func deterministicZip(files map[string][]byte) ([]byte, error) {
	var out bytes.Buffer
	zw := zip.NewWriter(&out)
	names := make([]string, 0, len(files))
	for name := range files {
		if strings.HasPrefix(name, "/") || strings.Contains(name, "..") || path.Clean(name) != name {
			return nil, fmt.Errorf("unsafe pack asset path %q", name)
		}
		names = append(names, name)
	}
	sort.Strings(names)
	for _, name := range names {
		header := &zip.FileHeader{Name: name, Method: zip.Deflate}
		header.SetModTime(time.Date(1980, 1, 1, 0, 0, 0, 0, time.UTC))
		header.SetMode(0o644)
		w, err := zw.CreateHeader(header)
		if err != nil {
			_ = zw.Close()
			return nil, fmt.Errorf("create ZIP entry %q: %w", name, err)
		}
		if _, err := w.Write(files[name]); err != nil {
			_ = zw.Close()
			return nil, fmt.Errorf("write ZIP entry %q: %w", name, err)
		}
	}
	if err := zw.Close(); err != nil {
		return nil, fmt.Errorf("close pack ZIP: %w", err)
	}
	return out.Bytes(), nil
}

func rgb(value int) string { return fmt.Sprintf("#%06X", value&0xffffff) }

func firstNonEmpty(values ...string) string {
	for _, value := range values {
		if strings.TrimSpace(value) != "" {
			return strings.TrimSpace(value)
		}
	}
	return ""
}

func fatalf(format string, args ...any) {
	fmt.Fprintf(os.Stderr, format+"\n", args...)
	os.Exit(1)
}
