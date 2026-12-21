#!/usr/bin/env python3
"""Apply the AstralGram Twilio OTP adapter to the pinned OpenGram server source."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one match, found {count}")
    return text.replace(old, new, 1)


def write_source(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text(encoding="utf-8") == content:
        return
    path.write_text(content, encoding="utf-8", newline="\n")


TWILIO_SOURCE = """package twilio

import (
    "context"
    "encoding/json"
    "fmt"
    "io"
    "net/http"
    "net/url"
    "regexp"
    "strings"
    "time"

    "go.uber.org/zap"

    "telesrv/internal/otpdelivery"
)

const maxResponseBytes = 64 << 10

var (
    accountSIDPattern = regexp.MustCompile("^AC[0-9a-fA-F]{32}$")
    serviceSIDPattern = regexp.MustCompile("^MG[0-9a-fA-F]{32}$")
    e164Pattern = regexp.MustCompile("^\\\\+[1-9][0-9]{7,14}$")
)

type Config struct {
    AccountSID          string
    AuthToken           string
    From                string
    MessagingServiceSID string
    AppName             string
    Timeout             time.Duration
    BaseURL             string
    AllowInsecureHTTP    bool // Explicit opt-in for local tests only; production must use HTTPS.
    Client              *http.Client
    Logger              *zap.Logger
}

type Sender struct {
    accountSID          string
    authToken           string
    from                string
    messagingServiceSID string
    appName             string
    endpoint            string
    client              *http.Client
    logger              *zap.Logger
}

type responseBody struct {
    SID     string
    Code    int
    Message string
}

func New(cfg Config) (*Sender, error) {
    cfg.AccountSID = strings.TrimSpace(cfg.AccountSID)
    cfg.AuthToken = strings.TrimSpace(cfg.AuthToken)
    cfg.From = strings.TrimSpace(cfg.From)
    cfg.MessagingServiceSID = strings.TrimSpace(cfg.MessagingServiceSID)
    if !accountSIDPattern.MatchString(cfg.AccountSID) {
        return nil, fmt.Errorf("Twilio account SID must be AC followed by 32 hexadecimal characters")
    }
    if cfg.AuthToken == "" {
        return nil, fmt.Errorf("Twilio auth token is required")
    }
    if cfg.From == "" && cfg.MessagingServiceSID == "" {
        return nil, fmt.Errorf("Twilio From or Messaging Service SID is required")
    }
    if cfg.From != "" && !e164Pattern.MatchString(cfg.From) {
        return nil, fmt.Errorf("Twilio From must be an E.164 phone number")
    }
    if cfg.MessagingServiceSID != "" && !serviceSIDPattern.MatchString(cfg.MessagingServiceSID) {
        return nil, fmt.Errorf("Twilio Messaging Service SID must be MG followed by 32 hexadecimal characters")
    }
    if cfg.Timeout <= 0 {
        cfg.Timeout = 10 * time.Second
    }
    baseURL := strings.TrimRight(strings.TrimSpace(cfg.BaseURL), "/")
    if baseURL == "" {
        baseURL = "https://api.twilio.com"
    }
    parsed, err := url.Parse(baseURL)
    if err != nil || (parsed.Scheme != "https" && !(cfg.AllowInsecureHTTP && parsed.Scheme == "http")) || parsed.Host == "" || parsed.User != nil {
        return nil, fmt.Errorf("Twilio API base URL must be an absolute HTTPS URL without userinfo (HTTP is permitted only with explicit test opt-in)")
    }
    client := cfg.Client
    if client == nil {
        client = &http.Client{
            Timeout: cfg.Timeout,
            CheckRedirect: func(_ *http.Request, _ []*http.Request) error {
                return http.ErrUseLastResponse
            },
        }
    }
    logger := cfg.Logger
    if logger == nil {
        logger = zap.NewNop()
    }
    endpoint := baseURL + "/2010-04-01/Accounts/" + url.PathEscape(cfg.AccountSID) + "/Messages.json"
    appName := strings.TrimSpace(cfg.AppName)
    if appName == "" {
        appName = "AstralGram"
    }
    return &Sender{
        accountSID: cfg.AccountSID,
        authToken: cfg.AuthToken,
        from: cfg.From,
        messagingServiceSID: cfg.MessagingServiceSID,
        appName: appName,
        endpoint: endpoint,
        client: client,
        logger: logger,
    }, nil
}

func (s *Sender) Deliver(ctx context.Context, delivery otpdelivery.Request) (otpdelivery.Result, error) {
    now := time.Now()
    if err := delivery.Validate(now); err != nil {
        return otpdelivery.Result{}, err
    }
    if delivery.Channel != otpdelivery.ChannelSMS {
        return otpdelivery.Result{}, fmt.Errorf("Twilio cannot deliver channel %q", delivery.Channel)
    }
    recipient := strings.TrimSpace(delivery.Recipient)
    if !strings.HasPrefix(recipient, "+") {
        recipient = "+" + recipient
    }
    if !e164Pattern.MatchString(recipient) {
        return otpdelivery.Result{}, fmt.Errorf("Twilio recipient must be a canonical E.164 phone number")
    }
    ttl := delivery.ExpiresAt.Sub(now).Round(time.Second)
    if ttl <= 0 {
        ttl = time.Second
    }
    bodyText := fmt.Sprintf("Your %s verification code is %s. It expires in %s. Do not share this code.",
        s.appName, delivery.Code, humanTTL(ttl))
    form := url.Values{}
    form.Set("To", recipient)
    form.Set("Body", bodyText)
    if s.messagingServiceSID != "" {
        form.Set("MessagingServiceSid", s.messagingServiceSID)
    } else {
        form.Set("From", s.from)
    }
    req, err := http.NewRequestWithContext(ctx, http.MethodPost, s.endpoint, strings.NewReader(form.Encode()))
    if err != nil {
        return otpdelivery.Result{}, fmt.Errorf("create Twilio message request: %w", err)
    }
    req.SetBasicAuth(s.accountSID, s.authToken)
    req.Header.Set("Content-Type", "application/x-www-form-urlencoded")
    req.Header.Set("Accept", "application/json")
    resp, err := s.client.Do(req)
    if err != nil {
        s.logger.Warn("Twilio OTP delivery outcome is unknown",
            zap.String("delivery_id", delivery.DeliveryID),
            zap.String("purpose", string(delivery.Purpose)),
            zap.Error(err))
        return otpdelivery.Result{}, &otpdelivery.OutcomeUnknownError{Cause: err}
    }
    defer resp.Body.Close()
    payload, readErr := io.ReadAll(io.LimitReader(resp.Body, maxResponseBytes+1))
    if readErr != nil || len(payload) > maxResponseBytes {
        cause := readErr
        if cause == nil {
            cause = fmt.Errorf("Twilio response exceeds %d bytes", maxResponseBytes)
        }
        if resp.StatusCode >= 200 && resp.StatusCode < 300 {
            return otpdelivery.Result{}, &otpdelivery.OutcomeUnknownError{Cause: cause}
        }
        return otpdelivery.Result{}, &otpdelivery.RejectedError{
            StatusCode: resp.StatusCode,
            Code: "TWILIO_RESPONSE_UNREADABLE",
            Retryable: resp.StatusCode == http.StatusTooManyRequests || resp.StatusCode >= 500,
        }
    }
    var provider responseBody
    _ = json.Unmarshal(payload, &provider)
    if resp.StatusCode < 200 || resp.StatusCode >= 300 {
        code := "TWILIO_HTTP_ERROR"
        if provider.Code != 0 {
            code = fmt.Sprintf("TWILIO_%d", provider.Code)
        }
        return otpdelivery.Result{}, &otpdelivery.RejectedError{
            StatusCode: resp.StatusCode,
            Code: code,
            Retryable: resp.StatusCode == http.StatusTooManyRequests || resp.StatusCode >= 500,
        }
    }
    if strings.TrimSpace(provider.SID) == "" {
        cause := fmt.Errorf("Twilio returned success without a message SID")
        s.logger.Warn("Twilio OTP acknowledgement is incomplete",
            zap.String("delivery_id", delivery.DeliveryID),
            zap.Int("status", resp.StatusCode))
        return otpdelivery.Result{}, &otpdelivery.OutcomeUnknownError{Cause: cause}
    }
    return otpdelivery.Result{ProviderMessageID: provider.SID}, nil
}

func humanTTL(ttl time.Duration) string {
    if ttl <= 0 {
        return "a short time"
    }
    ttl = ttl.Round(time.Second)
    if ttl%time.Minute == 0 {
        minutes := int(ttl / time.Minute)
        if minutes == 1 {
            return "1 minute"
        }
        return fmt.Sprintf("%d minutes", minutes)
    }
    return ttl.String()
}
"""


TWILIO_CONFIG_TEST = """func TestLoadTwilioProviderConfiguration(t *testing.T) {
    disableDefaultConfigFile(t)
    t.Setenv("TELESRV_PHONE_CODE_DELIVERY_PROVIDER", "twilio")
    t.Setenv("TELESRV_TWILIO_ACCOUNT_SID", "ACaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
    t.Setenv("TELESRV_TWILIO_AUTH_TOKEN", "test-token")
    t.Setenv("TELESRV_TWILIO_FROM", "+15557654321")
    cfg, err := Load()
    if err != nil {
        t.Fatalf("Load: %v", err)
    }
    if cfg.PhoneCodeDeliveryProvider != "twilio" || cfg.TwilioAccountSID == "" || cfg.TwilioAuthToken == "" || cfg.TwilioFrom == "" || cfg.TwilioTimeout <= 0 {
        t.Fatalf("Twilio config not loaded: %+v", cfg)
    }
}

func TestLoadTwilioProviderRequiresSenderIdentity(t *testing.T) {
    disableDefaultConfigFile(t)
    t.Setenv("TELESRV_PHONE_CODE_DELIVERY_PROVIDER", "twilio")
    t.Setenv("TELESRV_TWILIO_ACCOUNT_SID", "ACaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
    t.Setenv("TELESRV_TWILIO_AUTH_TOKEN", "test-token")
    t.Setenv("TELESRV_TWILIO_FROM", "")
    t.Setenv("TELESRV_TWILIO_MESSAGING_SERVICE_SID", "")
    if _, err := Load(); err == nil {
        t.Fatal("Twilio provider without From or Messaging Service SID was accepted")
    }
}
"""

TWILIO_TEST = """package twilio

import (
    "context"
    "encoding/json"
    "errors"
    "net/http"
    "net/http/httptest"
    "strings"
    "testing"
    "time"

    "telesrv/internal/otpdelivery"
)

const testAccountSID = "ACaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"

func testDelivery() otpdelivery.Request {
    return otpdelivery.Request{
        DeliveryID: "otp_test_123",
        Purpose: otpdelivery.PurposeLoginSMS,
        Channel: otpdelivery.ChannelSMS,
        Recipient: "15551234567",
        Code: "482913",
        ExpiresAt: time.Now().Add(5 * time.Minute),
        Locale: "en",
    }
}

func writeJSON(w http.ResponseWriter, value any) {
    w.Header().Set("Content-Type", "application/json")
    _ = json.NewEncoder(w).Encode(value)
}

func TestTwilioSenderRejectsInsecureHTTPByDefault(t *testing.T) {
    _, err := New(Config{AccountSID: testAccountSID, AuthToken: "test-auth-token", From: "+15557654321", BaseURL: "http://127.0.0.1:8080"})
    if err == nil {
        t.Fatal("insecure HTTP endpoint accepted without explicit opt-in")
    }
}

func TestTwilioSenderPostsSMSAndReturnsProviderSID(t *testing.T) {
    server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        if r.Method != http.MethodPost || r.URL.Path != "/2010-04-01/Accounts/"+testAccountSID+"/Messages.json" {
            t.Fatalf("request = %s %s", r.Method, r.URL.Path)
        }
        user, pass, ok := r.BasicAuth()
        if !ok || user != testAccountSID || pass != "test-auth-token" {
            t.Fatalf("BasicAuth = %q/%q/%v", user, pass, ok)
        }
        if err := r.ParseForm(); err != nil {
            t.Fatalf("ParseForm: %v", err)
        }
        if r.Form.Get("To") != "+15551234567" || r.Form.Get("From") != "+15557654321" {
            t.Fatalf("form = %+v", r.Form)
        }
        body := r.Form.Get("Body")
        if !strings.Contains(body, "AstralGram") || !strings.Contains(body, "482913") {
            t.Fatalf("SMS body = %q", body)
        }
        w.WriteHeader(http.StatusCreated)
        writeJSON(w, map[string]string{"sid": "SMaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "status": "queued"})
    }))
    defer server.Close()

    sender, err := New(Config{
        AccountSID: testAccountSID, AuthToken: "test-auth-token",
        From: "+15557654321", AppName: "AstralGram", BaseURL: server.URL, AllowInsecureHTTP: true,
    })
    if err != nil {
        t.Fatalf("New: %v", err)
    }
    result, err := sender.Deliver(context.Background(), testDelivery())
    if err != nil || result.ProviderMessageID != "SMaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa" {
        t.Fatalf("Deliver = %+v, %v", result, err)
    }
}

func TestTwilioSenderUsesMessagingServiceSID(t *testing.T) {
    server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        if err := r.ParseForm(); err != nil {
            t.Fatalf("ParseForm: %v", err)
        }
        if r.Form.Get("MessagingServiceSid") != "MGbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb" || r.Form.Get("From") != "" {
            t.Fatalf("form = %+v", r.Form)
        }
        writeJSON(w, map[string]string{"sid": "SMbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"})
    }))
    defer server.Close()
    sender, err := New(Config{
        AccountSID: testAccountSID, AuthToken: "test-auth-token",
        MessagingServiceSID: "MGbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb", BaseURL: server.URL, AllowInsecureHTTP: true,
    })
    if err != nil {
        t.Fatalf("New: %v", err)
    }
    result, err := sender.Deliver(context.Background(), testDelivery())
    if err != nil || result.ProviderMessageID == "" {
        t.Fatalf("Deliver = %+v, %v", result, err)
    }
}

func TestTwilioSenderMapsProviderRejection(t *testing.T) {
    server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        w.WriteHeader(http.StatusBadRequest)
        writeJSON(w, map[string]any{"code": 21211, "message": "invalid phone number"})
    }))
    defer server.Close()
    sender, err := New(Config{AccountSID: testAccountSID, AuthToken: "test-auth-token", From: "+15557654321", BaseURL: server.URL, AllowInsecureHTTP: true})
    if err != nil {
        t.Fatalf("New: %v", err)
    }
    _, err = sender.Deliver(context.Background(), testDelivery())
    var rejected *otpdelivery.RejectedError
    if !errors.As(err, &rejected) || rejected.Code != "TWILIO_21211" || rejected.Retryable {
        t.Fatalf("error = %v, want non-retryable Twilio 21211 rejection", err)
    }
}

func TestTwilioSenderKeepsCodeWhenSuccessfulAcknowledgementIsIncomplete(t *testing.T) {
    server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        w.WriteHeader(http.StatusCreated)
        writeJSON(w, map[string]string{"status": "queued"})
    }))
    defer server.Close()
    sender, err := New(Config{AccountSID: testAccountSID, AuthToken: "test-auth-token", From: "+15557654321", BaseURL: server.URL, AllowInsecureHTTP: true})
    if err != nil {
        t.Fatalf("New: %v", err)
    }
    _, err = sender.Deliver(context.Background(), testDelivery())
    if !errors.Is(err, otpdelivery.ErrOutcomeUnknown) {
        t.Fatalf("error = %v, want outcome unknown", err)
    }
}

func TestTwilioSenderRejectsInvalidChannelAndRecipient(t *testing.T) {
    server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        w.WriteHeader(http.StatusCreated)
        writeJSON(w, map[string]string{"sid": "SMcccccccccccccccccccccccccccccccc"})
    }))
    defer server.Close()
    sender, err := New(Config{AccountSID: testAccountSID, AuthToken: "test-auth-token", From: "+15557654321", BaseURL: server.URL, AllowInsecureHTTP: true})
    if err != nil {
        t.Fatalf("New: %v", err)
    }
    email := testDelivery()
    email.Channel = otpdelivery.ChannelEmail
    if _, err := sender.Deliver(context.Background(), email); err == nil {
        t.Fatal("email delivery unexpectedly accepted")
    }
    invalid := testDelivery()
    invalid.Recipient = "not-a-phone"
    if _, err := sender.Deliver(context.Background(), invalid); err == nil {
        t.Fatal("invalid phone recipient unexpectedly accepted")
    }
}

func TestTwilioSenderRejectsInvalidConfiguration(t *testing.T) {
    cases := []Config{
        {AccountSID: "not-an-account", AuthToken: "token", From: "+15557654321"},
        {AccountSID: testAccountSID, From: "+15557654321"},
        {AccountSID: testAccountSID, AuthToken: "token"},
        {AccountSID: testAccountSID, AuthToken: "token", MessagingServiceSID: "bad"},
    }
    for i, cfg := range cases {
        if _, err := New(cfg); err == nil {
            t.Fatalf("case %d: New unexpectedly succeeded", i)
        }
    }
}
"""

WALLET_AUTH_TESTS = """func TestParseWebAppSessionRejectsMissingAuthDate(t *testing.T) {
	values := url.Values{}
	values.Set("user", `{"id":1780243210,"first_name":"Alice"}`)
	if _, err := parseWebAppSession(values.Encode(), "", time.Hour); err == nil {
		t.Fatal("missing auth_date accepted")
	}
}

func TestParseWebAppSessionRejectsFutureAuthDate(t *testing.T) {
	values := url.Values{}
	values.Set("auth_date", strconv.FormatInt(time.Now().Add(2*time.Minute).Unix(), 10))
	values.Set("user", `{"id":1780243210,"first_name":"Alice"}`)
	if _, err := parseWebAppSession(values.Encode(), "", time.Hour); err == nil {
		t.Fatal("future auth_date accepted")
	}
}
"""


def prepare(root: Path) -> None:
    config_path = root / "internal/config/config.go"
    text = config_path.read_text(encoding="utf-8")
    fields_marker = "\tOTPWebhookTimeout time.Duration\n"
    fields = fields_marker + "\tTwilioAccountSID          string\n\tTwilioAuthToken           string\n\tTwilioFrom                string\n\tTwilioMessagingServiceSID string\n\tTwilioTimeout             time.Duration\n"

    env_marker = '\t\tOTPWebhookTimeout:           envDurationOr("TELESRV_OTP_WEBHOOK_TIMEOUT", 5*time.Second),\n'
    env_fields = env_marker + '\t\tTwilioAccountSID:             envOr("TELESRV_TWILIO_ACCOUNT_SID", ""),\n\t\tTwilioAuthToken:              envOr("TELESRV_TWILIO_AUTH_TOKEN", ""),\n\t\tTwilioFrom:                   envOr("TELESRV_TWILIO_FROM", ""),\n\t\tTwilioMessagingServiceSID:    envOr("TELESRV_TWILIO_MESSAGING_SERVICE_SID", ""),\n\t\tTwilioTimeout:                envDurationOr("TELESRV_TWILIO_TIMEOUT", 10*time.Second),\n'
    text = replace_once(text, fields_marker, fields, "Twilio config fields")
    text = replace_once(text, env_marker, env_fields, "Twilio environment variables")

    provider_marker = "\tswitch cfg.PhoneCodeDeliveryProvider {\n\tcase \"development\", \"webhook\":\n\tdefault:\n\t\treturn fmt.Errorf(\"TELESRV_PHONE_CODE_DELIVERY_PROVIDER must be development or webhook\")\n\t}\n"
    provider_replacement = "\tswitch cfg.PhoneCodeDeliveryProvider {\n\tcase \"development\", \"webhook\", \"twilio\":\n\tdefault:\n\t\treturn fmt.Errorf(\"TELESRV_PHONE_CODE_DELIVERY_PROVIDER must be development, webhook or twilio\")\n\t}\n\tif cfg.PhoneCodeDeliveryProvider == \"twilio\" {\n\t\tif strings.TrimSpace(cfg.TwilioAccountSID) == \"\" || strings.TrimSpace(cfg.TwilioAuthToken) == \"\" {\n\t\t\treturn fmt.Errorf(\"TELESRV_TWILIO_ACCOUNT_SID and TELESRV_TWILIO_AUTH_TOKEN are required for Twilio SMS\")\n\t\t}\n\t\tif strings.TrimSpace(cfg.TwilioFrom) == \"\" && strings.TrimSpace(cfg.TwilioMessagingServiceSID) == \"\" {\n\t\t\treturn fmt.Errorf(\"TELESRV_TWILIO_FROM or TELESRV_TWILIO_MESSAGING_SERVICE_SID is required for Twilio SMS\")\n\t\t}\n\t\tif cfg.TwilioTimeout <= 0 {\n\t\t\treturn fmt.Errorf(\"TELESRV_TWILIO_TIMEOUT must be positive\")\n\t\t}\n\t}\n"
    text = replace_once(text, provider_marker, provider_replacement, "Twilio provider validation")
    config_path.write_text(text, encoding="utf-8", newline="\n")

    main_path = root / "cmd/telesrv/main.go"
    text = main_path.read_text(encoding="utf-8")
    import_marker = '\totpwebhook "telesrv/internal/otpdelivery/webhook"\n'
    text = replace_once(text, import_marker, import_marker + '\totptwilio "telesrv/internal/otpdelivery/twilio"\n', "Twilio main import")

    sender_marker = "\tvar phoneCodeSender otpdelivery.Sender\n\tif cfg.PhoneCodeDeliveryProvider == \"webhook\" {\n\t\tphoneCodeSender = webhookSender\n\t\taccountOptions = append(accountOptions, account.WithPhoneCodeDelivery(phoneCodeSender, cfg.PhoneCodeLength))\n\t}\n"
    sender_replacement = "\tvar phoneCodeSender otpdelivery.Sender\n\tswitch cfg.PhoneCodeDeliveryProvider {\n\tcase \"webhook\":\n\t\tphoneCodeSender = webhookSender\n\tcase \"twilio\":\n\t\tconfigured, err := otptwilio.New(otptwilio.Config{\n\t\t\tAccountSID: cfg.TwilioAccountSID,\n\t\t\tAuthToken: cfg.TwilioAuthToken,\n\t\t\tFrom: cfg.TwilioFrom,\n\t\t\tMessagingServiceSID: cfg.TwilioMessagingServiceSID,\n\t\t\tAppName: cfg.PublicAppName,\n\t\t\tTimeout: cfg.TwilioTimeout,\n\t\t\tLogger: logger.Named(\"otp\").Named(\"twilio\"),\n\t\t})\n\t\tif err != nil {\n\t\t\treturn fmt.Errorf(\"configure Twilio OTP delivery: %w\", err)\n\t\t}\n\t\tphoneCodeSender = configured\n\t\tlogger.Info(\"Twilio SMS OTP delivery enabled\")\n\t}\n\tif phoneCodeSender != nil {\n\t\taccountOptions = append(accountOptions, account.WithPhoneCodeDelivery(phoneCodeSender, cfg.PhoneCodeLength))\n\t}\n"
    text = replace_once(text, sender_marker, sender_replacement, "Twilio sender wiring")
    main_path.write_text(text, encoding="utf-8", newline="\n")

    write_source(root / "internal/otpdelivery/twilio/sender.go", TWILIO_SOURCE)
    write_source(root / "internal/otpdelivery/twilio/sender_test.go", TWILIO_TEST)
    config_tests = root / "internal/config/config_test.go"
    config_test_text = config_tests.read_text(encoding="utf-8")
    if "TestLoadTwilioProviderConfiguration" not in config_test_text:
        config_tests.write_text(config_test_text + "\n" + TWILIO_CONFIG_TEST, encoding="utf-8", newline="\n")

    # Telegram Mini App init data must contain a recent, non-future auth_date.
    wallet_main = root / "cmd/walletminiapp/main.go"
    wallet_text = wallet_main.read_text(encoding="utf-8")
    auth_date_old = '''\tvar authDate int64
\tif rawDate := values.Get("auth_date"); rawDate != "" {
\t\tauthDate, err = strconv.ParseInt(rawDate, 10, 64)
\t\tif err != nil || authDate <= 0 {
\t\t\treturn webAppSession{}, errors.New("auth_date invalid")
\t\t}
\t\tif maxAge > 0 && time.Since(time.Unix(authDate, 0)) > maxAge {
\t\t\treturn webAppSession{}, errors.New("auth_date expired")
\t\t}
\t}
'''
    auth_date_new = '''\trawDate := values.Get("auth_date")
\tif rawDate == "" {
\t\treturn webAppSession{}, errors.New("auth_date missing")
\t}
\tvar authDate int64
\tauthDate, err = strconv.ParseInt(rawDate, 10, 64)
\tif err != nil || authDate <= 0 {
\t\treturn webAppSession{}, errors.New("auth_date invalid")
\t}
\tissuedAt := time.Unix(authDate, 0)
\tnow := time.Now()
\tif issuedAt.After(now.Add(30 * time.Second)) {
\t\treturn webAppSession{}, errors.New("auth_date is in the future")
\t}
\tif maxAge > 0 && now.Sub(issuedAt) > maxAge {
\t\treturn webAppSession{}, errors.New("auth_date expired")
\t}
'''
    wallet_text = replace_once(wallet_text, auth_date_old, auth_date_new, "Wallet Mini App auth_date validation")
    wallet_main.write_text(wallet_text, encoding="utf-8", newline="\\n")

    wallet_tests = root / "cmd/walletminiapp/main_test.go"
    wallet_test_text = wallet_tests.read_text(encoding="utf-8")
    if "TestParseWebAppSessionRejectsMissingAuthDate" not in wallet_test_text:
        wallet_test_text = wallet_test_text.rstrip() + "\\n\\n" + WALLET_AUTH_TESTS
        wallet_tests.write_text(wallet_test_text, encoding="utf-8", newline="\\n")

    docs = root / "docs/otp-delivery.md"
    if docs.is_file():
        text = docs.read_text(encoding="utf-8")
        text = text.replace(
            "development preserves the local fixed code. webhook generates random SMS codes for login, registration,",
            "development preserves the local fixed code. webhook sends random SMS codes to a signed external endpoint; twilio sends them directly through the Twilio Messages API. Both generate random SMS codes for login, registration,"
        )
        text += """

## Built-in Twilio SMS provider

Set TELESRV_PHONE_CODE_DELIVERY_PROVIDER=twilio and configure the provider
through environment variables:

- TELESRV_TWILIO_ACCOUNT_SID: Twilio Account SID (AC followed by 32 hex characters).
- TELESRV_TWILIO_AUTH_TOKEN: Twilio API auth token (secret).
- TELESRV_TWILIO_FROM: verified E.164 sender number, or
- TELESRV_TWILIO_MESSAGING_SERVICE_SID: Twilio Messaging Service SID (MG followed by 32 hex characters).
- TELESRV_TWILIO_TIMEOUT: request timeout (default 10s).

Credentials are read from the process environment and are never committed.
Explicit provider rejections invalidate the triggering attempt; transport
errors or incomplete success acknowledgements preserve the code as an unknown
outcome because Twilio may already have queued the SMS. Logs include only
opaque delivery IDs and status metadata, never phone numbers or one-time codes.
Trial accounts may only send to verified recipient numbers.
"""
        docs.write_text(text, encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("server_root", type=Path)
    args = parser.parse_args()
    root = args.server_root.resolve()
    try:
        prepare(root)
    except Exception as exc:
        print(f"OpenGram server preparation failed: {exc}", file=sys.stderr)
        return 1
    print("prepared: Twilio OTP SMS adapter")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
