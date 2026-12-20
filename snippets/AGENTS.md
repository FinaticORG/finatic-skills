## Finatic

This project uses [Finatic](https://finatic.dev) for brokerage connectivity.

- Live docs: use the Finatic Developer MCP at `https://api.finatic.dev/mcp/developer` (docs tools need no login):
  `search_docs`, `get_doc`, `get_api_reference`, `get_webhook_events`, `list_integrations`, `get_integration`,
  `lookup_error`, `get_example`, `get_order_schema`, `get_broker_capabilities`, `get_broker_health`,
  `get_broker_timings`, `get_integration_recipe` (journal, copier, tracker, bot), `validate_order` (check an order body
  against the published contract without sending it; not a guarantee the broker accepts it), `get_response_example`, `get_theme_schema`. Without it, read https://finatic.dev/llms-full.txt.
- Auth: the company API key (`x-api-key`) only creates sessions (`POST /api/v1/sessions`); account routes take the
  session as `x-session-id` (or `Authorization: Bearer <sessionId>`) with the same `User-Agent`. A personal API key
  (individual account) also opens a session (`POST /api/v1/sessions`, acts as its owner) with full access to the
  owner's own accounts, including account fills; it trades only the accounts its owner allowed for that key See
  https://finatic.dev/docs/quick-start/authentication.
- After the user signs in on the same URL (company owner or admin), the same MCP also reads this company's setup: `get_my_company`, `get_usage_and_rate_limits`, `list_api_keys` (masked),
  `list_webhook_endpoints`, `get_webhook_deliveries`, `get_theme`, `get_portal_config`, `list_my_integrations`,
  `get_sandbox_status`. Use them to check setup before asking the user. If the user opted in to changes, write tools
  (`create_api_key`, `rotate_api_key`, `revoke_api_key`, `create/update/delete_webhook_endpoint`,
  `rotate_webhook_secret`, `send_test_webhook`, `update_theme`, `update_portal_config`) only propose: the user approves
  each one in the browser (fresh 2FA code if they use 2FA); new keys and secrets are shown to the user once, never to you. Then
  `get_action_status`.
- Skills: https://github.com/FinaticORG/finatic-skills (`finatic-integrate`, `finatic-webhooks`,
  `finatic-connect-theming`, `finatic-trading`).
- Flow: backend mints a 90-second one-time token (`v1.getToken()` / `v1.get_token()`) → browser
  `FinaticConnect.init(token)` + `openPortal({ onEvent })` → wait for `account.grant.created` → store the financial
  `accountId` → wait for sync readiness → account-scoped reads and trading.
- The Finatic API key (`fntc_sandbox_` / `fntc_live_`) and webhook secret stay in server-side env vars. Never put them in
  browser code, prompts, logs, or commits.
- Never use `companyAccountId` as `{accountId}`. Never store provider connection IDs.
- Webhooks: verify the raw body before parsing (`Finatic-Signature-V2`: `v2=` HMAC-SHA256 of `<Finatic-Signature-Timestamp>.<raw body>`, any entry matches, reject send times over 5 minutes old; fall back to v1 `Finatic-Signature` / `Finatic-Signature-Previous` over the body), dedupe on `eventId` (keep ids 7 days), return 2xx
  fast, and order per resource by `data.resourceMetadata` (`sequence`/`version`, else `updatedAt`/`eventTime`).
- Realtime (beta, rolling out): for live updates inside a browser or React Native app, use `finatic.realtime().subscribe({ events, accounts }, handler)`
  (same events as webhooks, scoped to the signed-in user; dedupe on `eventId`). Webhooks stay the backend channel.
- Trading: build order bodies from `get_order_schema` (or `https://finatic.dev/order-schemas.json`), never by guessing;
  require `canTrade: true`, check the account order schema, send an idempotency key, and never retry a write
  with a new key.
- Sandbox (`fntc_sandbox_`) is synthetic data; broker paper accounts use `live`. Do not mix their account IDs.
