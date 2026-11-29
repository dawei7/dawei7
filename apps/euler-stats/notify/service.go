package notify

import (
	"context"
	"errors"
	"fmt"
	"html"
	"log"
	"strings"
	"sync"
	"time"

	"github.com/dawei7/dawei7/apps/euler-stats/db"
	"github.com/dawei7/dawei7/apps/euler-stats/poller"
)

// Store defines the persistence operations used by the notification service.
type Store interface {
	GetNotificationSettings(ctx context.Context, defaultRecipient string) (db.NotificationSettings, error)
	UpdateNotificationSettings(ctx context.Context, upd db.NotificationSettingsUpdate) (db.NotificationSettings, error)
	GetCrashAlertStates(ctx context.Context) (map[string]int64, error)
	UpsertCrashAlertStates(ctx context.Context, updates map[string]int64) error
	InsertNotificationLog(ctx context.Context, entry db.NotificationLogEntry) (int64, error)
	GetNotificationLogs(ctx context.Context, limit int) ([]db.NotificationLogEntry, error)
	GetRecentCrashSignals(ctx context.Context, pkgName string, since time.Time, includeANRs bool, minVersionCode int64) ([]db.CrashSignal, []db.PlayTrackRow, error)
}

// NotificationStatusResponse bundles config, SMTP state, and recent alert logs for the UI.
type NotificationStatusResponse struct {
	Settings       db.NotificationSettings   `json:"settings"`
	SMTP           SMTPStatus                `json:"smtp"`
	AdminProtected bool                      `json:"admin_protected"`
	Logs           []db.NotificationLogEntry `json:"logs"`
}

// Service evaluates asset download deltas and post-update Play crashes and dispatches emails.
type Service struct {
	store        Store
	sender       Sender
	packageName  string
	dashboardURL string
	loc          *time.Location
	mu           sync.Mutex
}

// NewService constructs a Notification Service backed by Postgres and an email Sender.
func NewService(store Store, sender Sender, packageName, dashboardURL string) *Service {
	loc, err := time.LoadLocation("Europe/Zurich")
	if err != nil {
		loc = time.UTC
	}
	if strings.TrimSpace(dashboardURL) == "" {
		dashboardURL = "https://euler-stats.dawei7.com"
	}
	return &Service{
		store:        store,
		sender:       sender,
		packageName:  packageName,
		dashboardURL: strings.TrimRight(dashboardURL, "/"),
		loc:          loc,
	}
}

// GetOverview loads settings, SMTP readiness, and recent notification logs.
func (s *Service) GetOverview(ctx context.Context, limit int, adminProtected bool) (NotificationStatusResponse, error) {
	settings, err := s.store.GetNotificationSettings(ctx, s.sender.Status().DefaultDest)
	if err != nil {
		return NotificationStatusResponse{}, err
	}
	logs, err := s.store.GetNotificationLogs(ctx, limit)
	if err != nil {
		return NotificationStatusResponse{}, err
	}
	return NotificationStatusResponse{
		Settings:       settings,
		SMTP:           s.sender.Status(),
		AdminProtected: adminProtected,
		Logs:           logs,
	}, nil
}

// UpdateSettings validates and updates mutable alert configuration.
func (s *Service) UpdateSettings(ctx context.Context, upd db.NotificationSettingsUpdate) (db.NotificationSettings, error) {
	// Ensure singleton row exists first.
	if _, err := s.store.GetNotificationSettings(ctx, s.sender.Status().DefaultDest); err != nil {
		return db.NotificationSettings{}, err
	}
	return s.store.UpdateNotificationSettings(ctx, upd)
}

// CheckAndNotifyDownloads inspects a completed GitHub poll and emails when asset downloads changed.
func (s *Service) CheckAndNotifyDownloads(ctx context.Context, res poller.PollResult) {
	s.mu.Lock()
	defer s.mu.Unlock()

	if res.IsBaseline || res.TotalDelta <= 0 || len(res.ChangedAssets) == 0 {
		return
	}

	settings, err := s.store.GetNotificationSettings(ctx, s.sender.Status().DefaultDest)
	if err != nil {
		log.Printf("notify downloads: load settings error: %v", err)
		return
	}
	if !settings.Enabled || !settings.DownloadAlertsEnabled || res.TotalDelta < settings.MinDownloadDelta {
		return
	}

	ts := res.PolledAt
	if ts.IsZero() {
		ts = time.Now().UTC()
	}
	subject := fmt.Sprintf("[Euler Stats] +%d asset download(s) (Total: %d)", res.TotalDelta, res.TotalDownloads)
	textBody, htmlBody := formatDownloadsEmail(res, ts, s.loc, s.dashboardURL)

	meta := map[string]any{
		"poll_run_id":     res.PollRunID,
		"total_delta":     res.TotalDelta,
		"total_downloads": res.TotalDownloads,
		"changed_count":   len(res.ChangedAssets),
		"changed_assets":  res.ChangedAssets,
	}
	s.dispatchAndLog(ctx, "asset_downloads", settings.RecipientEmail, subject, textBody, htmlBody, meta)
}

// CheckAndNotifyPlayCrashes inspects Play Reporting hourly vitals and daily crash CSVs
// and sends an email whenever newly detected post-update crashes increase.
func (s *Service) CheckAndNotifyPlayCrashes(ctx context.Context) {
	s.mu.Lock()
	defer s.mu.Unlock()

	settings, err := s.store.GetNotificationSettings(ctx, s.sender.Status().DefaultDest)
	if err != nil {
		log.Printf("notify crashes: load settings error: %v", err)
		return
	}
	if !settings.Enabled || !settings.CrashAlertsEnabled {
		return
	}

	signals, tracks, err := s.store.GetRecentCrashSignals(
		ctx,
		s.packageName,
		settings.CrashSince,
		settings.IncludeANRs,
		settings.CrashMinVersionCode,
	)
	if err != nil {
		log.Printf("notify crashes: query signals error: %v", err)
		return
	}
	if len(signals) == 0 {
		return
	}

	prevStates, err := s.store.GetCrashAlertStates(ctx)
	if err != nil {
		log.Printf("notify crashes: load crash state error: %v", err)
		return
	}

	var newSignals []db.CrashSignal
	stateUpdates := make(map[string]int64)
	var totalNewDelta int64

	for _, sig := range signals {
		prev := prevStates[sig.StateKey]
		if sig.Count <= prev {
			continue
		}
		sig.NewDelta = sig.Count - prev
		totalNewDelta += sig.NewDelta
		newSignals = append(newSignals, sig)
		stateUpdates[sig.StateKey] = sig.Count
	}

	if len(newSignals) == 0 {
		return
	}

	prodLabel := productionReleaseLabel(tracks)
	subject := fmt.Sprintf("[Euler Stats] Google Play Crash Alert: +%d new (%s)", totalNewDelta, prodLabel)
	textBody, htmlBody := formatCrashesEmail(s.packageName, totalNewDelta, newSignals, tracks, s.loc, s.dashboardURL)

	meta := map[string]any{
		"package_name":    s.packageName,
		"total_new_delta": totalNewDelta,
		"signals":         newSignals,
	}
	status := s.dispatchAndLog(ctx, "play_crash", settings.RecipientEmail, subject, textBody, htmlBody, meta)
	if status == "sent" || status == "skipped" {
		if err := s.store.UpsertCrashAlertStates(ctx, stateUpdates); err != nil {
			log.Printf("notify crashes: save crash state error: %v", err)
		}
	}
}

// SendTest sends an immediate verification email to verify Gmail SMTP credentials end-to-end.
func (s *Service) SendTest(ctx context.Context) (db.NotificationLogEntry, error) {
	s.mu.Lock()
	defer s.mu.Unlock()

	settings, err := s.store.GetNotificationSettings(ctx, s.sender.Status().DefaultDest)
	if err != nil {
		return db.NotificationLogEntry{}, err
	}

	now := time.Now().UTC()
	subject := "[Euler Stats] Test Notification (Gmail SMTP Active)"
	textBody := fmt.Sprintf(
		"Professor Euler Notification Service test\n"+
			"Time (%s): %s\n"+
			"Recipient: %s\n"+
			"Play Crash Alerts: %v (since %s, min versionCode: %d, include ANRs: %v)\n"+
			"Asset Download Delta Alerts: %v (min delta: %d)\n\n"+
			"Dashboard: %s\n",
		s.loc.String(),
		now.In(s.loc).Format("2006-01-02 15:04:05 MST"),
		settings.RecipientEmail,
		settings.CrashAlertsEnabled,
		settings.CrashSince.In(s.loc).Format("2006-01-02 15:04"),
		settings.CrashMinVersionCode,
		settings.IncludeANRs,
		settings.DownloadAlertsEnabled,
		settings.MinDownloadDelta,
		s.dashboardURL,
	)
	htmlBody := emailShell(
		"#1e4636",
		"Professor Euler · Test Notification",
		"Your Gmail SMTP notification pipeline is active.",
		emailRow("Time", now.In(s.loc).Format("2006-01-02 15:04:05 MST"), "", "", "", "")+
			emailRow("Recipient", settings.RecipientEmail, "", "", "", "")+
			emailRow("Play Crash Alerts", fmt.Sprintf("%v (since %s)", settings.CrashAlertsEnabled, settings.CrashSince.In(s.loc).Format("2006-01-02 15:04")), "", "", "", "")+
			emailRow("Asset Download Alerts", fmt.Sprintf("%v (delta ≥ %d)", settings.DownloadAlertsEnabled, settings.MinDownloadDelta), "", "", "", ""),
		"Open Dashboard →",
		s.dashboardURL,
	)

	sendErr := s.sender.Send(ctx, settings.RecipientEmail, subject, textBody, htmlBody)
	entry := db.NotificationLogEntry{
		CreatedAt: now,
		EventType: "test",
		Recipient: settings.RecipientEmail,
		Subject:   subject,
		BodyText:  textBody,
		Status:    "sent",
	}
	if errors.Is(sendErr, ErrNotConfigured) {
		entry.Status = "skipped"
		entry.ErrorMessage = sendErr.Error()
	} else if sendErr != nil {
		entry.Status = "error"
		entry.ErrorMessage = sendErr.Error()
	}
	id, logErr := s.store.InsertNotificationLog(ctx, entry)
	if logErr == nil {
		entry.ID = id
	}
	return entry, sendErr
}

func (s *Service) dispatchAndLog(
	ctx context.Context,
	eventType, recipient, subject, textBody, htmlBody string,
	meta map[string]any,
) string {
	sendErr := s.sender.Send(ctx, recipient, subject, textBody, htmlBody)
	status := "sent"
	errMsg := ""
	if errors.Is(sendErr, ErrNotConfigured) {
		status = "skipped"
		errMsg = sendErr.Error()
		log.Printf("[notify:%s] skipped (%s): %s", eventType, errMsg, subject)
	} else if sendErr != nil {
		status = "error"
		errMsg = sendErr.Error()
		log.Printf("[notify:%s] failed sending to %s: %v", eventType, recipient, sendErr)
	} else {
		log.Printf("[notify:%s] email sent to %s: %s", eventType, recipient, subject)
	}

	if _, err := s.store.InsertNotificationLog(ctx, db.NotificationLogEntry{
		EventType:    eventType,
		Recipient:    recipient,
		Subject:      subject,
		BodyText:     textBody,
		Status:       status,
		ErrorMessage: errMsg,
		Metadata:     meta,
	}); err != nil {
		log.Printf("[notify:%s] log insert error: %v", eventType, err)
	}
	return status
}

func productionReleaseLabel(tracks []db.PlayTrackRow) string {
	for _, t := range tracks {
		if t.TrackName == "production" && t.ReleaseName != "" {
			if t.VersionCodes != "" {
				return fmt.Sprintf("Prod v%s / code %s", t.ReleaseName, t.VersionCodes)
			}
			return fmt.Sprintf("Prod v%s", t.ReleaseName)
		}
	}
	return "com.mathn.tablet"
}

func formatDownloadsEmail(
	res poller.PollResult,
	ts time.Time,
	loc *time.Location,
	dashboardURL string,
) (string, string) {
	timeStr := fmt.Sprintf("%s (%s)", ts.In(loc).Format("2006-01-02 15:04 MST"), ts.UTC().Format("15:04 UTC"))

	var tb strings.Builder
	fmt.Fprintf(&tb, "Professor Euler Asset Download Change Report\n")
	fmt.Fprintf(&tb, "Poll #%d · %s\n\n", res.PollRunID, timeStr)
	fmt.Fprintf(&tb, "Total new downloads (delta): +%d\n", res.TotalDelta)
	fmt.Fprintf(&tb, "Current GitHub releases total: %d downloads across %d assets\n\n", res.TotalDownloads, res.AssetsCount)
	fmt.Fprintf(&tb, "Changed Assets (%d):\n", len(res.ChangedAssets))
	for _, a := range res.ChangedAssets {
		title := a.DisplayTitle
		if title == "" {
			title = a.AssetName
		}
		fmt.Fprintf(&tb, "- %s [%s · %s/%s] +%d (%d -> %d)\n  file: %s\n",
			title, a.ReleaseTag, a.Language, a.Edition, a.Delta, a.PrevCount, a.CurrentCount, a.AssetName)
	}
	fmt.Fprintf(&tb, "\nView dashboard: %s\n", dashboardURL)

	var rows strings.Builder
	for _, a := range res.ChangedAssets {
		title := a.DisplayTitle
		if title == "" {
			title = a.AssetName
		}
		rows.WriteString(emailRow(
			title,
			fmt.Sprintf("%s · %s/%s", a.ReleaseTag, a.Language, a.Edition),
			a.AssetName,
			fmt.Sprintf("+%d", a.Delta), "#1e4636",
			fmt.Sprintf("%d → %d", a.PrevCount, a.CurrentCount),
		))
	}
	hb := emailShell(
		"#1e4636",
		fmt.Sprintf("+%d New Asset Download(s)", res.TotalDelta),
		fmt.Sprintf("Poll #%d · %s · Total: %d", res.PollRunID, timeStr, res.TotalDownloads),
		rows.String(),
		"Open Statistics Dashboard →",
		dashboardURL,
	)

	return tb.String(), hb
}

// emailShell wraps rows in a mobile-safe email layout: a single fluid column
// (max 640px) built from tables with table-layout:fixed, so long unbreakable
// tokens (asset filenames) wrap instead of pushing past the card border on
// narrow screens. Uses inline styles only, since Gmail ignores most <style>.
func emailShell(accent, heading, subtitle, rowsHTML, linkText, linkURL string) string {
	var b strings.Builder
	b.WriteString(`<!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>`)
	b.WriteString(`<body style="margin:0;padding:0;background:#faf7f1;">`)
	b.WriteString(`<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;table-layout:fixed;background:#faf7f1;"><tr><td align="center" style="padding:12px 8px;">`)
	b.WriteString(`<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:640px;table-layout:fixed;background:#faf7f1;color:#1c1914;border:1px solid #d5cdb8;border-radius:12px;">`)
	fmt.Fprintf(&b, `<tr><td style="padding:18px 16px 6px;font-family:Georgia,serif;font-size:20px;line-height:1.3;font-weight:700;color:%s;overflow-wrap:anywhere;word-break:break-word;">%s</td></tr>`,
		accent, html.EscapeString(heading))
	fmt.Fprintf(&b, `<tr><td style="padding:0 16px 14px;font-family:Arial,sans-serif;font-size:13px;line-height:1.5;color:#6e6558;overflow-wrap:anywhere;word-break:break-word;">%s</td></tr>`,
		html.EscapeString(subtitle))
	b.WriteString(`<tr><td style="padding:0 12px;">`)
	b.WriteString(`<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;table-layout:fixed;border-collapse:collapse;background:#fffcf6;border:1px solid #e7e0d2;border-radius:8px;font-family:Arial,sans-serif;">`)
	b.WriteString(rowsHTML)
	b.WriteString(`</table></td></tr>`)
	fmt.Fprintf(&b, `<tr><td style="padding:16px 16px 18px;font-family:Arial,sans-serif;font-size:14px;"><a href="%s" style="color:#1e4636;font-weight:700;text-decoration:underline;">%s</a></td></tr>`,
		html.EscapeString(linkURL), html.EscapeString(linkText))
	b.WriteString(`</table></td></tr></table></body></html>`)
	return b.String()
}

// emailRow renders one stacked list item: title, meta line and a wrapping
// monospace detail on the left; a narrow fixed-width figure column on the right.
func emailRow(title, meta, detail, figure, figureColor, subFigure string) string {
	var b strings.Builder
	b.WriteString(`<tr style="border-top:1px solid #ece5d7;">`)
	if figure == "" && subFigure == "" {
		b.WriteString(`<td colspan="2" style="padding:10px 12px;vertical-align:top;border-top:1px solid #ece5d7;overflow-wrap:anywhere;word-break:break-word;">`)
	} else {
		b.WriteString(`<td style="padding:10px 12px;vertical-align:top;border-top:1px solid #ece5d7;overflow-wrap:anywhere;word-break:break-word;">`)
	}
	fmt.Fprintf(&b, `<div style="font-size:14px;line-height:1.35;font-weight:700;color:#1c1914;">%s</div>`, html.EscapeString(title))
	if meta != "" {
		fmt.Fprintf(&b, `<div style="font-size:12px;line-height:1.4;color:#4a4338;margin-top:2px;">%s</div>`, html.EscapeString(meta))
	}
	if detail != "" && detail != title {
		fmt.Fprintf(&b, `<div style="font-size:11px;line-height:1.4;color:#6e6558;font-family:Menlo,Consolas,monospace;margin-top:2px;word-break:break-all;overflow-wrap:anywhere;">%s</div>`, html.EscapeString(detail))
	}
	b.WriteString(`</td>`)
	if figure == "" && subFigure == "" {
		b.WriteString(`</tr>`)
		return b.String()
	}
	b.WriteString(`<td width="88" style="width:88px;padding:10px 12px 10px 4px;vertical-align:top;text-align:right;border-top:1px solid #ece5d7;">`)
	fmt.Fprintf(&b, `<div style="font-size:16px;line-height:1.3;font-weight:700;color:%s;white-space:nowrap;">%s</div>`, figureColor, html.EscapeString(figure))
	if subFigure != "" {
		fmt.Fprintf(&b, `<div style="font-size:11px;line-height:1.4;color:#6e6558;margin-top:2px;overflow-wrap:anywhere;">%s</div>`, html.EscapeString(subFigure))
	}
	b.WriteString(`</td></tr>`)
	return b.String()
}

func formatCrashesEmail(
	pkgName string,
	totalNewDelta int64,
	signals []db.CrashSignal,
	tracks []db.PlayTrackRow,
	loc *time.Location,
	dashboardURL string,
) (string, string) {
	nowStr := time.Now().In(loc).Format("2006-01-02 15:04 MST")

	var tb strings.Builder
	fmt.Fprintf(&tb, "Google Play Crash Alert for %s\n", pkgName)
	fmt.Fprintf(&tb, "Detected at: %s\n", nowStr)
	fmt.Fprintf(&tb, "Production release: %s\n", productionReleaseLabel(tracks))
	fmt.Fprintf(&tb, "Newly reported crash/ANR delta: +%d\n\n", totalNewDelta)
	for _, sig := range signals {
		ver := "all versions"
		if sig.VersionCode > 0 {
			ver = fmt.Sprintf("versionCode %d", sig.VersionCode)
		}
		fmt.Fprintf(&tb, "- [%s · %s] %s (%s): +%d new (bucket total: %d, users: %d)\n",
			sig.Source, sig.TimeLabel, sig.ReportType, ver, sig.NewDelta, sig.Count, sig.DistinctUsers)
	}
	fmt.Fprintf(&tb, "\nOpen Google Play dashboard: %s\n", dashboardURL)

	var rows strings.Builder
	for _, sig := range signals {
		ver := "all versions"
		if sig.VersionCode > 0 {
			ver = fmt.Sprintf("vCode %d", sig.VersionCode)
		}
		rows.WriteString(emailRow(
			sig.TimeLabel,
			fmt.Sprintf("%s · %s", sig.ReportType, ver),
			sig.Source,
			fmt.Sprintf("+%d", sig.NewDelta), "#a4513a",
			fmt.Sprintf("%d total · %d users", sig.Count, sig.DistinctUsers),
		))
	}
	hb := emailShell(
		"#a4513a",
		fmt.Sprintf("Google Play Crash Alert (+%d new)", totalNewDelta),
		fmt.Sprintf("Package: %s · %s · %s", pkgName, productionReleaseLabel(tracks), nowStr),
		rows.String(),
		"Inspect on Dashboard →",
		dashboardURL,
	)

	return tb.String(), hb
}
