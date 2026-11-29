package notify

import (
	"bytes"
	"io"
	"mime"
	"mime/multipart"
	"net/mail"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/dawei7/dawei7/apps/euler-stats/poller"
)

func sampleDownloadsResult() poller.PollResult {
	return poller.PollResult{
		PollRunID: 316, TotalDelta: 3, TotalDownloads: 1748, AssetsCount: 491,
		ChangedAssets: []poller.AssetChange{
			{ReleaseTag: "books", AssetName: "calculus_volume_2_strang_herman-cca5d296.mcbundle",
				DisplayTitle: "Calculus Volume 2", Language: "en", Edition: "all", PrevCount: 21, CurrentCount: 22, Delta: 1},
			{ReleaseTag: "curriculum", AssetName: "boot_hb1_phone-a6c8043c.pewb",
				DisplayTitle: "Bootcamp · WB 1: Very Long Workbook Title That Keeps Going And Going", Language: "de", Edition: "phone", PrevCount: 1016, CurrentCount: 1017, Delta: 1},
			{ReleaseTag: "curriculum", AssetName: "de_p_02_lineare_algebra_1_probeklausuren-03b09b91.mcbundle",
				Language: "de", Edition: "tablet", PrevCount: 8, CurrentCount: 9, Delta: 1},
		},
	}
}

func TestDownloadsEmailIsMobileSafe(t *testing.T) {
	_, htmlBody := formatDownloadsEmail(sampleDownloadsResult(), time.Date(2026, 11, 29, 15, 0, 5, 0, time.UTC), time.UTC, "https://euler-stats.dawei7.com")

	for _, want := range []string{"table-layout:fixed", "max-width:640px", "word-break:break-all", "calculus_volume_2_strang_herman-cca5d296.mcbundle", "1016 → 1017"} {
		if !strings.Contains(htmlBody, want) {
			t.Errorf("html missing %q", want)
		}
	}
	// Old 4-column layout must be gone (it overflowed on phones).
	if strings.Contains(htmlBody, "<th") {
		t.Errorf("html still contains a multi-column table header")
	}

	if p := os.Getenv("EMAIL_PREVIEW_OUT"); p != "" {
		_ = os.WriteFile(p, []byte(htmlBody), 0o644)
	}
}

func TestBuildMIMEQuotedPrintableRoundTrip(t *testing.T) {
	textBody, htmlBody := formatDownloadsEmail(sampleDownloadsResult(), time.Now(), time.UTC, "https://euler-stats.dawei7.com")
	from := &mail.Address{Name: "Euler", Address: "a@example.com"}
	to := &mail.Address{Address: "b@example.com"}
	raw := buildMIME(from, to, "subj", textBody, htmlBody)
	if n := strings.Count(string(raw), "Content-Transfer-Encoding: quoted-printable"); n != 2 {
		t.Fatalf("expected 2 quoted-printable parts, got %d", n)
	}

	for i, line := range strings.Split(string(raw), "\r\n") {
		if len(line) > 998 {
			t.Fatalf("line %d exceeds 998 chars (%d)", i, len(line))
		}
	}

	msg, err := mail.ReadMessage(bytes.NewReader(raw))
	if err != nil {
		t.Fatal(err)
	}
	_, params, err := mime.ParseMediaType(msg.Header.Get("Content-Type"))
	if err != nil {
		t.Fatal(err)
	}
	mr := multipart.NewReader(msg.Body, params["boundary"])
	var got []string
	for {
		part, err := mr.NextPart()
		if err == io.EOF {
			break
		}
		if err != nil {
			t.Fatal(err)
		}
		// multipart.Reader transparently decodes quoted-printable parts (and drops the CTE header).
		b, err := io.ReadAll(part)
		if err != nil {
			t.Fatal(err)
		}
		got = append(got, string(b))
	}
	if len(got) != 2 {
		t.Fatalf("expected 2 parts, got %d", len(got))
	}
	if strings.TrimRight(got[1], "\r\n") != normalizeCRLF(htmlBody) {
		t.Fatalf("html part did not round-trip")
	}
}
