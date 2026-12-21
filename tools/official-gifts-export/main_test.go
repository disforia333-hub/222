package main

import (
	"archive/zip"
	"bytes"
	"os"
	"path/filepath"
	"testing"

	"github.com/owpengram/owpengram-td/tg"
)


func TestResolveGiftTitlePrefersCatalogNameForGenericTLTitle(t *testing.T) {
	names := map[string]string{"123": "Gift 💝 #123"}
	if got := resolveGiftTitle("Gift 123", true, 123, names); got != "Gift 💝 #123" {
		t.Fatalf("resolveGiftTitle = %q, want catalog name", got)
	}
}

func TestResolveGiftTitleKeepsSpecificTLTitle(t *testing.T) {
	names := map[string]string{"123": "Different catalog label"}
	if got := resolveGiftTitle("Rare Bird", true, 123, names); got != "Rare Bird" {
		t.Fatalf("resolveGiftTitle = %q, want TL title", got)
	}
}

func TestResolveGiftTitleFallsBackToID(t *testing.T) {
	if got := resolveGiftTitle("", false, 123, nil); got != "Gift 123" {
		t.Fatalf("resolveGiftTitle = %q, want Gift 123", got)
	}
}

func TestRarityInfoPermille(t *testing.T) {
	kind, permille, err := rarityInfo(&tg.StarGiftAttributeRarity{Permille: 375})
	if err != nil {
		t.Fatalf("rarityInfo: %v", err)
	}
	if kind != "permille" || permille != 375 {
		t.Fatalf("rarityInfo = %q/%d, want permille/375", kind, permille)
	}
}

func TestRarityInfoRejectsOutOfRangePermille(t *testing.T) {
	if _, _, err := rarityInfo(&tg.StarGiftAttributeRarity{Permille: 1001}); err == nil {
		t.Fatal("out-of-range permille accepted")
	}
}

func TestDeterministicZipSortsEntries(t *testing.T) {
	first := map[string][]byte{"z.txt": []byte("last"), "a.txt": []byte("first")}
	second := map[string][]byte{"a.txt": []byte("first"), "z.txt": []byte("last")}
	one, err := deterministicZip(first)
	if err != nil {
		t.Fatalf("deterministicZip(first): %v", err)
	}
	two, err := deterministicZip(second)
	if err != nil {
		t.Fatalf("deterministicZip(second): %v", err)
	}
	if !bytes.Equal(one, two) {
		t.Fatal("same files produced different ZIP bytes")
	}
	reader, err := zip.NewReader(bytes.NewReader(one), int64(len(one)))
	if err != nil {
		t.Fatalf("open generated ZIP: %v", err)
	}
	if len(reader.File) != 2 || reader.File[0].Name != "a.txt" || reader.File[1].Name != "z.txt" {
		t.Fatalf("ZIP entry order = %+v", reader.File)
	}
}


func TestLoadGiftNamesUsesEmojiForGenericCatalogTitle(t *testing.T) {
	dir := t.TempDir()
	file := filepath.Join(dir, "Gifts_Details.json")
	data := []byte(`{"regular_gifts":[{"id":"123","full_name":"Gift 123","short_name":"gift_123","emoji":"💝"}]}`)
	if err := os.WriteFile(file, data, 0o600); err != nil {
		t.Fatalf("write fixture: %v", err)
	}
	names, err := loadGiftNames(file)
	if err != nil {
		t.Fatalf("loadGiftNames: %v", err)
	}
	if names["123"] != "Gift 💝 #123" {
		t.Fatalf("name = %q, want %q", names["123"], "Gift 💝 #123")
	}
}

func TestDeterministicZipRejectsUnsafePath(t *testing.T) {
	if _, err := deterministicZip(map[string][]byte{"../escape": []byte("bad")}); err == nil {
		t.Fatal("path traversal entry accepted")
	}
}
