# Discovery Tree: Real-time Portfolio Tracker v1
Goal: users connect broker accounts and see live portfolio value, P&L, and alerts.
Status: ⚪ todo · 🟡 in progress · 🟢 done · 🔴 blocked
Level:  🏔️ epic · 📘 story · ▫️ task
Updated: 2026-12-11

- [ ] 🏔️ 🟡 **E1 Broker data ingestion** — pull holdings and trades from brokers into one model
  > scope: Zerodha, Upstox, CSV import · not: US brokers, crypto
  > invariant: raw broker payloads are stored unchanged before any transform
  > dod: 3 test users see correct holdings from all 3 sources
  - [x] 📘 🟢 **S1.1 Unified holdings model** — one schema for holdings across brokers
    > scope: holdings, trades, cash · not: derivatives
    > invariant: every record keeps `source` + `source_id`
    > dod: schema reviewed; migrations run in staging
    - [x] ▫️ 🟢 T1.1.1 Define `holdings`, `trades`, `cash_balances` tables
    - [x] ▫️ 🟢 T1.1.2 Add ISIN as primary instrument key
    - [x] ▫️ 🟢 T1.1.3 Write migrations + rollback scripts
    - [x] ▫️ 🟢 T1.1.4 Seed script with 5 sample portfolios
  - [ ] 📘 🟡 **S1.2 Zerodha connector** — OAuth login + daily holdings sync
    > scope: Kite Connect API · not: order placement
    > invariant: access tokens never written to logs
    > dod: sync of 1 real account matches Kite console exactly
    - [x] ▫️ 🟢 T1.2.1 OAuth redirect + callback handler
    - [x] ▫️ 🟢 T1.2.2 Encrypt tokens at rest (KMS)
    - [ ] ▫️ 🟡 T1.2.3 Holdings fetch + map to unified model
    - [ ] ▫️ ⚪ T1.2.4 Trades fetch (last 365 days)
    - [ ] ▫️ ⚪ T1.2.5 Handle token expiry → prompt re-login
  - [ ] 📘 🔴 **S1.3 Upstox connector** — OAuth login + daily holdings sync — blocked by: API partner approval (@owner)
    > scope: Upstox v2 API · not: order placement
    > invariant: same mapping rules as S1.2
    > dod: sync of 1 real account matches Upstox console
    - [ ] ▫️ 🔴 T1.3.1 Register partner app — blocked by: business PAN verification
    - [ ] ▫️ ⚪ T1.3.2 OAuth flow (reuse S1.2 handler)
    - [ ] ▫️ ⚪ T1.3.3 Holdings + trades mapping
  - [ ] 📘 🟡 **S1.4 CSV import** — users upload broker tradebook CSV
    > scope: Zerodha + Groww CSV formats · not: PDF contract notes
    > invariant: import is idempotent (same file twice = no duplicates)
    > dod: 10 real tradebooks import with zero manual fixes
    - [x] ▫️ 🟢 T1.4.1 Upload endpoint + 5 MB limit
    - [ ] ▫️ 🟡 T1.4.2 Parser for Zerodha tradebook
    - [ ] ▫️ ⚪ T1.4.3 Parser for Groww tradebook
    - [ ] ▫️ ⚪ T1.4.4 Dedupe by (source, trade_id, date)
    - [ ] ▫️ ⚪ T1.4.5 Error report: show bad rows to the user
  - [ ] 📘 ⚪ **S1.5 Corporate actions** — adjust holdings for splits and bonuses
    > scope: splits, bonuses · not: mergers, demergers
    > invariant: adjusted cost basis = original total cost
    > dod: 5 known 2025–26 splits give correct quantities
    - [ ] ▫️ ⚪ T1.5.1 Source corporate action feed (NSE)
    - [ ] ▫️ ⚪ T1.5.2 Adjustment job, runs before P&L calc
    - [ ] ▫️ ⚪ T1.5.3 Test with historical split cases

- [ ] 🏔️ 🟡 **E2 Live pricing** — show current value of every holding during market hours
  > scope: NSE/BSE equities, mutual fund NAV · not: F&O, intraday charts
  > invariant: a displayed price is never older than 60 s in market hours
  > dod: portfolio value on screen matches manual calc within ₹1
  - [x] 📘 🟢 **S2.1 Price feed selection** — pick and contract a market data vendor
    > dod: vendor signed; test API key works
    - [x] ▫️ 🟢 T2.1.1 Compare 3 vendors on cost, latency, coverage
    - [x] ▫️ 🟢 T2.1.2 Sign contract
  - [ ] 📘 🟡 **S2.2 Equity price stream** — websocket feed into price cache
    > scope: subscribed ISINs only · not: full market
    > invariant: one subscription per ISIN, shared by all users
    > dod: 500 ISINs stream for 1 full session with no gaps > 60 s
    - [x] ▫️ 🟢 T2.2.1 Websocket client with reconnect + backoff
    - [ ] ▫️ 🟡 T2.2.2 Redis price cache (key: ISIN, TTL 5 min)
    - [ ] ▫️ ⚪ T2.2.3 Subscription manager (ref-count per ISIN)
    - [ ] ▫️ ⚪ T2.2.4 Staleness alarm if no tick > 60 s
  - [ ] 📘 ⚪ **S2.3 Mutual fund NAV** — daily NAV from AMFI
    > invariant: NAV date shown next to value
    > dod: 50 random funds match AMFI site
    - [ ] ▫️ ⚪ T2.3.1 Daily AMFI NAV fetch job
    - [ ] ▫️ ⚪ T2.3.2 Map scheme code → ISIN
  - [ ] 📘 ⚪ **S2.4 Market hours handling** — show last close outside market hours
    > dod: UI shows "as of <time>" correctly on weekends + holidays
    - [ ] ▫️ ⚪ T2.4.1 NSE holiday calendar import
    - [ ] ▫️ ⚪ T2.4.2 "As of" label logic

- [ ] 🏔️ ⚪ **E3 Portfolio analytics** — value, P&L, and allocation per user
  > scope: equity + MF · not: tax reports, XIRR per lot
  > invariant: all numbers derive from E1 data + E2 prices only
  > dod: numbers for 5 test portfolios match a reviewed spreadsheet
  - [ ] 📘 ⚪ **S3.1 Current value + day P&L** — top-line numbers on home screen
    > invariant: day P&L = Σ(qty × (price − prev_close))
    > dod: matches spreadsheet for 5 portfolios
    - [ ] ▫️ ⚪ T3.1.1 Value calc service
    - [ ] ▫️ ⚪ T3.1.2 Day P&L calc
    - [ ] ▫️ ⚪ T3.1.3 Cache per user, refresh on price tick
  - [ ] 📘 ⚪ **S3.2 Overall P&L + XIRR** — total return since first trade
    > invariant: FIFO lot matching
    > dod: XIRR within 0.1% of spreadsheet XIRR
    - [ ] ▫️ 🔴 T3.2.1 Lot matching engine — blocked by: S1.5 corporate actions
    - [ ] ▫️ ⚪ T3.2.2 XIRR calc on portfolio cash flows
    - [ ] ▫️ ⚪ T3.2.3 Edge case: partial sells across lots
  - [ ] 📘 ⚪ **S3.3 Allocation view** — split by sector, market cap, asset type
    > dod: pie + table render for 5 portfolios
    - [ ] ▫️ ⚪ T3.3.1 Sector + market cap tags per ISIN
    - [ ] ▫️ ⚪ T3.3.2 Allocation API
    - [ ] ▫️ ⚪ T3.3.3 Chart component

- [ ] 🏔️ ⚪ **E4 Alerts** — notify users on price and portfolio events
  > scope: push + email · not: SMS, WhatsApp
  > invariant: one alert fires at most once per trigger per day
  > dod: 3 alert types fire correctly in staging for 1 week
  - [ ] 📘 ⚪ **S4.1 Price alerts** — user sets target price per stock
    > dod: alert arrives < 2 min after price crosses target
    - [ ] ▫️ ⚪ T4.1.1 Alert rules table + CRUD API
    - [ ] ▫️ ⚪ T4.1.2 Evaluator on price tick (uses S2.2 stream)
    - [ ] ▫️ ⚪ T4.1.3 Dedupe: once per day per rule
  - [ ] 📘 ⚪ **S4.2 Portfolio drop alert** — alert if day P&L < −X%
    > dod: a staged −4% day fires one alert per user; a −2% day fires none
    - [ ] ▫️ 🔴 T4.2.1 Evaluator on portfolio value — blocked by: S3.1
    - [ ] ▫️ ⚪ T4.2.2 Default threshold −3%, user-editable
  - [ ] 📘 ⚪ **S4.3 Delivery** — push and email channels
    > dod: a test alert reaches iOS, Android, and email within 1 min; opt-outs respected
    - [ ] ▫️ ⚪ T4.3.1 FCM push setup
    - [ ] ▫️ ⚪ T4.3.2 Email via existing mailer
    - [ ] ▫️ ⚪ T4.3.3 User notification preferences

- [ ] 🏔️ ⚪ **E5 Launch readiness** — security, compliance, and beta rollout
  > scope: 50-user closed beta · not: public launch
  > invariant: no user data leaves India region
  > dod: 50 beta users onboarded; zero P0 bugs open
  - [ ] 📘 ⚪ **S5.1 Security review** — external pentest of auth + broker tokens
    > dod: pentest report has zero open high/critical findings
    - [ ] ▫️ ⚪ T5.1.1 Threat model doc
    - [ ] ▫️ ⚪ T5.1.2 Book pentest vendor
    - [ ] ▫️ ⚪ T5.1.3 Fix all high/critical findings
  - [ ] 📘 🔴 **S5.2 Compliance check** — confirm no SEBI RA/IA licence needed — blocked by: lawyer opinion (@owner)
    > dod: signed legal opinion filed; disclaimer live in app and site
    - [ ] ▫️ ⚪ T5.2.1 Written legal opinion on "tracker only, no advice"
    - [ ] ▫️ ⚪ T5.2.2 Add disclaimer to app + site
  - [ ] 📘 ⚪ **S5.3 Beta rollout** — invite, onboard, collect feedback
    > dod: 50 users onboarded; 3 weekly feedback rounds collected
    - [ ] ▫️ ⚪ T5.3.1 Invite list of 50 users
    - [ ] ▫️ ⚪ T5.3.2 Onboarding checklist in app
    - [ ] ▫️ ⚪ T5.3.3 Weekly feedback form
