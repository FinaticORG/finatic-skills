# Finatic Skills

[![mcptry](https://mcptry.com/badge/dev.finatic/developer)](https://mcptry.com/servers/dev.finatic/developer)
[![Finatic Developer MCP MCP connector – tool definition quality and endpoint health on Glama](https://glama.ai/mcp/connectors/dev.finatic/developer/badges/score.svg)](https://glama.ai/mcp/connectors/dev.finatic/developer)
[![Finatic Skills on AI Agents Listing](https://aiagentslisting.com/finatic-skills/badge.svg?claim=467f06f562512c5ce7a26d77b1a085c3)](https://aiagentslisting.com/mcp/finatic-skills)
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-finaticorg-finatic-skills-ead26361/badge.svg)](https://www.tensorblock.co/mcp/servers/github-finaticorg-finatic-skills-ead26361)
[![Finatic Developer MCP on mcprush](https://mcprush.com/badge/finatic-developer-mcp/score.svg)](https://mcprush.com/to/finatic-developer-mcp?ref=badge)
[![Finatic Portfolio MCP on mcprush](https://mcprush.com/badge/finatic-portfolio-mcp/score.svg)](https://mcprush.com/to/finatic-portfolio-mcp?ref=badge)

[Agent Skills](https://agentskills.io) that help coding agents build with [Finatic](https://finatic.dev), the unified
brokerage API. Each skill is a folder with a `SKILL.md` in the open Agent Skills format, so it works in Claude Code,
OpenAI Codex, GitHub Copilot, Cursor, and other agents that support the format.

**Install:** `npx skills add FinaticORG/finatic-skills` (any agent) or, in Claude Code,
`/plugin marketplace add FinaticORG/finatic-skills` then `/plugin install finatic@finatic` (skills plus the MCP server).

| Skill | Use it for |
|---|---|
| [`finatic-integrate`](skills/finatic-integrate/SKILL.md) | End to end: API key → SDK → embed Connect → webhooks → sandbox → go live |
| [`finatic-webhooks`](skills/finatic-webhooks/SKILL.md) | Signature verification, idempotency, retries, out-of-order events, and realtime (beta) WebSocket updates for apps |
| [`finatic-connect-theming`](skills/finatic-connect-theming/SKILL.md) | Connect appearance, embedding, host events, brand and catalog settings |
| [`finatic-trading`](skills/finatic-trading/SKILL.md) | Order schemas, idempotent place/modify/cancel, execution strategies |

The skills point your agent at the **Finatic Developer MCP** for live documentation, so answers follow the current docs
rather than a snapshot.

## Finatic Developer MCP

```
https://api.finatic.dev/mcp/developer
```

An MCP server (Streamable HTTP). The public docs tools need no login or API key. Company owners and admins can sign in
with OAuth 2.1 on the same URL to read their company's setup, and can opt in to tools that only propose changes, which
they approve in the browser. Public tools:

| Tool | What it returns |
|---|---|
| `search_docs(query)` | Matching sections of the public docs |
| `get_doc(path)` | A docs page as Markdown, e.g. `/docs/webhooks` |
| `get_api_reference(operation \| tag)` | Operations from the public OpenAPI spec |
| `get_webhook_events()` | Event types, payload schema, signing and retry rules |
| `list_integrations()` / `get_integration(id)` | Supported brokers: auth kind, trading support, alpha/beta stage |
| `lookup_error(code)` | Meaning of an error code or status and what to do |
| `get_example(topic)` | SDK snippets from the docs |
| `get_order_schema(broker, action?, asset_type?)` | A broker's exact order bodies: order types per asset type, required fields, `timeInForce` values, multi-leg, modify and cancel behavior, validated example bodies, and the JSON Schema. Also public without MCP at `https://finatic.dev/order-schemas.json` and `GET https://api.finatic.dev/api/v1/integrations/{broker}/order-schema` |
| `get_broker_capabilities(broker)` | Read and trade support, streamed or polled sync per resource, webhooks |
| `get_broker_health(broker?)` | Current observed health, as shown on the integration pages |
| `get_broker_timings(broker?)` | Sync cadence and observed broker API latency |
| `get_integration_recipe(use_case)` | End-to-end guidance for a trade journal, copier, portfolio tracker, or trading bot |
| `validate_order(broker, order)` | Checks an order body against the broker's published schema without sending it; does not guarantee the broker accepts it |
| `get_response_example(endpoint, broker?)` | A schema-valid 200 response for accounts, balances, positions, orders, fills, transactions, or placing an order |
| `get_theme_schema(group?)` | Connect theme tokens, formats, defaults, and example themes |

The main docs pages are also available as MCP resources, and the main guides as MCP prompts.

### Company tools (sign in)

Same URL. When you ask for something about your company (for example "which Finatic company am I connected to?"), your
assistant asks you to sign in to Finatic (with your 2FA code if your account uses 2FA), and you pick one
company you are an **owner** or **admin** of. The assistant then also gets these read tools for that company:

| Tool | What it returns |
|---|---|
| `get_my_company()` | Company name and id, plan, subscription status, limits, this month's usage |
| `get_usage_and_rate_limits()` | Requests per minute, live and sandbox API calls this month, connected users, enforced limits |
| `list_api_keys()` | Production and sandbox keys, **masked**, with created, expiry and last-used dates |
| `list_webhook_endpoints()` | Endpoints and the live and sandbox events each receives (never the signing secret) |
| `get_webhook_deliveries(endpoint?, event_type?, since?)` | Recent deliveries with status and errors; `delivery_id` shows one payload |
| `get_theme()` / `get_portal_config()` | Saved Connect theme and catalog filters |
| `list_my_integrations()` | Institutions your Connect shows, and whether trading is on for your company |
| `get_sandbox_status()` | Sandbox key, sandbox calls, sandbox webhooks, next steps |

Each tool checks your role on every call, like the dashboard. Full API keys and webhook secrets are never returned.

If you tick **Let the app propose changes** when you connect, the assistant also gets write tools: `create_api_key`,
`rotate_api_key`, `revoke_api_key`, `create_webhook_endpoint`, `update_webhook_endpoint`, `delete_webhook_endpoint`,
`rotate_webhook_secret`, `send_test_webhook`, `update_theme`, `update_portal_config`, and `get_action_status`. They only
propose a change: you approve each one on a Finatic page in your browser, with a fresh 2FA code if you use 2FA
(production key changes require 2FA). Proposals expire after 15 minutes. New keys and secrets are shown to you once there and never to the
assistant. Details: https://finatic.dev/docs/build-with-ai#company-admin-changes

### Connect it

**Claude Code**

```bash
claude mcp add --transport http finatic-developer https://api.finatic.dev/mcp/developer
```

Add `--scope project` to share it with your team through `.mcp.json`. Installing the plugin below also adds it.
For the company tools, keep the same URL: when a company tool needs sign-in, run `/mcp` and choose **Authenticate**.
Other clients below show their own sign-in prompt on the same URL.

**Cursor** — `.cursor/mcp.json` in your project, or `~/.cursor/mcp.json` for all projects:

```json
{
  "mcpServers": {
    "finatic-developer": { "url": "https://api.finatic.dev/mcp/developer" }
  }
}
```

**OpenAI Codex** — `~/.codex/config.toml` (or `.codex/config.toml` in a trusted project):

```toml
[mcp_servers.finatic-developer]
url = "https://api.finatic.dev/mcp/developer"
```

or `codex mcp add finatic-developer --url https://api.finatic.dev/mcp/developer`.

**VS Code / GitHub Copilot** — workspace-root `.mcp.json`:

```json
{
  "mcpServers": {
    "finatic-developer": { "type": "http", "url": "https://api.finatic.dev/mcp/developer" }
  }
}
```

Older setups that use `.vscode/mcp.json` take `{"servers": {"finatic-developer": {"type": "http", "url": "https://api.finatic.dev/mcp/developer"}}}`.

**Cline** — MCP Servers → Configure → `cline_mcp_settings.json`:

```json
{
  "mcpServers": {
    "finatic-developer": { "type": "streamableHttp", "url": "https://api.finatic.dev/mcp/developer" }
  }
}
```

**Other clients** — add a remote MCP server of type Streamable HTTP with the URL above.

No MCP client? Agents can read the same docs as plain text:
[`llms.txt`](https://finatic.dev/llms.txt) (index) and [`llms-full.txt`](https://finatic.dev/llms-full.txt) (all public
docs as Markdown).

## Reading your own brokerage accounts

This plugin is for building on Finatic. If you want your AI assistant to read **your own** brokerage accounts instead,
use the separate **Finatic Portfolio** connector in the Claude directory (search for "Finatic Portfolio"). It is not part
of this plugin.

Official MCP Registry name for this plugin's server: `dev.finatic/developer`.

## Supported brokers

Which integrations can read data, place orders, and for which asset classes. This table is regenerated from the live
Finatic catalog by [`scripts/broker_matrix.py`](scripts/broker_matrix.py); a scheduled workflow opens a pull request
when the catalog changes.

<!-- broker-matrix:start -->
<!-- Generated by scripts/broker_matrix.py from the live Finatic catalog. Do not edit by hand. -->

123 integrations, generated from the public catalog at [`https://api.finatic.dev/api/v1/integrations`](https://api.finatic.dev/api/v1/integrations). Each name links to its page on [finatic.dev/integrations](https://finatic.dev/integrations).

**Read**: account data (accounts, balances, positions, orders, transactions; exact resources vary by integration). **Trade**: placing orders through Finatic. In the asset columns, *Trade* means orders can be placed for that asset class and *Read* means holdings and orders sync but cannot be placed through Finatic. **Status**: Stable, Beta, or Alpha release stage.

| Broker | Type | Read | Trade | Stocks | Options | Futures | Forex/CFD | Crypto | Auth | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| [Alpaca](https://finatic.dev/integrations/alpaca) | Broker | Yes | Yes | Trade | Trade | — | — | Trade | OAuth | Stable |
| [eToro](https://finatic.dev/integrations/etoro) | Broker | Yes | Yes | Trade | — | — | Trade | Trade | OAuth | Stable |
| [Interactive Brokers](https://finatic.dev/integrations/interactive_brokers) | Broker | Yes | — | Read | Read | — | Read | — | API key | Stable |
| [MetaTrader 4](https://finatic.dev/integrations/mt4) | Broker | Yes | Yes | — | — | — | Trade | — | Terminal EA | Stable |
| [MetaTrader 5](https://finatic.dev/integrations/mt5) | Broker | Yes | Yes | Trade | — | Trade | Trade | Trade | Terminal EA | Stable |
| [NinjaTrader](https://finatic.dev/integrations/ninja_trader) | Broker | Yes | Yes | — | Read | Trade | Trade | — | OAuth | Stable |
| [Public](https://finatic.dev/integrations/public) | Broker | Yes | Yes | Trade | Trade | — | — | Trade | OAuth | Stable |
| [Rithmic](https://finatic.dev/integrations/rithmic) | Broker | Yes | Yes | — | — | Trade | — | — | Login | Stable |
| [Robinhood](https://finatic.dev/integrations/robinhood) | Broker | Yes | Yes | Trade | Trade | — | — | Trade | Login | Stable |
| [tastytrade](https://finatic.dev/integrations/tasty_trade) | Broker | Yes | Yes | Trade | Trade | Trade | — | Read | OAuth | Stable |
| [TradeLocker](https://finatic.dev/integrations/tradelocker) | Broker | Yes | Yes | — | — | — | Trade | — | Login | Stable |
| [TradeStation](https://finatic.dev/integrations/tradestation) | Broker | Yes | Yes | Trade | Trade | Trade | — | — | OAuth | Stable |
| [Trading 212](https://finatic.dev/integrations/trading212) | Broker | Yes | Yes | Trade | — | — | — | — | API key | Stable |
| [Webull](https://finatic.dev/integrations/webull) | Broker | Yes | Yes | Trade | Trade | — | — | — | OAuth | Stable |
| [Aark Digital](https://finatic.dev/integrations/aark_digital) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Beta |
| [Aries](https://finatic.dev/integrations/aries) | Broker | Yes | Yes | Trade | Trade | — | — | — | OAuth | Beta |
| [Capital.com](https://finatic.dev/integrations/capital_com) | Broker | Yes | Yes | — | — | — | Trade | — | API key | Beta |
| [cTrader](https://finatic.dev/integrations/ctrader) | Broker | Yes | Partial | — | — | — | Trade | — | OAuth | Beta |
| [Gains Network gTrade](https://finatic.dev/integrations/gains_network_gtrade) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Beta |
| [GMX](https://finatic.dev/integrations/gmx_synthetics) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Beta |
| [Hyperliquid](https://finatic.dev/integrations/hyperliquid) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Beta |
| [OANDA](https://finatic.dev/integrations/oanda) | Broker | Yes | Yes | — | — | — | Trade | — | API key | Beta |
| [Storm Trade](https://finatic.dev/integrations/storm_trade) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Beta |
| [Veranta (formerly Avantis)](https://finatic.dev/integrations/avantis) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Beta |
| [Alp](https://finatic.dev/integrations/alp) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [ApeX Omni](https://finatic.dev/integrations/apex_omni) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Arkham](https://finatic.dev/integrations/arkham) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Ascendex](https://finatic.dev/integrations/ascendex) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Aster (Perpetuals DEX)](https://finatic.dev/integrations/aster) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Alpha |
| [B2TRADER](https://finatic.dev/integrations/b2trader) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Backpack](https://finatic.dev/integrations/backpack) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Bequant](https://finatic.dev/integrations/bequant) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Bigone](https://finatic.dev/integrations/bigone) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Binance COIN-M Futures](https://finatic.dev/integrations/binancecoinm) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Binance Spot](https://finatic.dev/integrations/binance) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Binance USD-M Futures](https://finatic.dev/integrations/binanceusdm) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Binance.US](https://finatic.dev/integrations/binanceus) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Alpha |
| [Bingx](https://finatic.dev/integrations/bingx) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Bit2Me](https://finatic.dev/integrations/bit2me) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Alpha |
| [Bitbns](https://finatic.dev/integrations/bitbns) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Bitfinex](https://finatic.dev/integrations/bitfinex) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Bitflyer](https://finatic.dev/integrations/bitflyer) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Bitget](https://finatic.dev/integrations/bitget) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Alpha |
| [BitMEX](https://finatic.dev/integrations/bitmex) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Bitopro](https://finatic.dev/integrations/bitopro) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Bitrue](https://finatic.dev/integrations/bitrue) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Bitso](https://finatic.dev/integrations/bitso) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Bitstamp](https://finatic.dev/integrations/bitstamp) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Bitteam](https://finatic.dev/integrations/bitteam) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Bittrade](https://finatic.dev/integrations/bittrade) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Bitvavo](https://finatic.dev/integrations/bitvavo) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Blockchaincom](https://finatic.dev/integrations/blockchaincom) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Blofin](https://finatic.dev/integrations/blofin) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Brex](https://finatic.dev/integrations/brex) | Bank | Yes | — | — | — | — | — | — | API key | Alpha |
| [BTC Markets](https://finatic.dev/integrations/btcmarkets) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Alpha |
| [Bydfi](https://finatic.dev/integrations/bydfi) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [CEX.IO](https://finatic.dev/integrations/cex) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Alpha |
| [Charles Schwab](https://finatic.dev/integrations/schwab) | Broker | Yes | Yes | Trade | Trade | — | — | — | OAuth | Alpha |
| [Coinbase](https://finatic.dev/integrations/coinbase_ccxt) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Coinbase Exchange (Pro API)](https://finatic.dev/integrations/coinbaseexchange) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Coinbase International](https://finatic.dev/integrations/coinbaseinternational) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Coincatch](https://finatic.dev/integrations/coincatch) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Coincheck](https://finatic.dev/integrations/coincheck) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Coinmate](https://finatic.dev/integrations/coinmate) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Coinsph](https://finatic.dev/integrations/coinsph) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Crypto.com Exchange](https://finatic.dev/integrations/cryptocom) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Currencycloud](https://finatic.dev/integrations/currencycloud) | Bank | Yes | — | — | — | — | — | — | API key | Alpha |
| [Deepcoin](https://finatic.dev/integrations/deepcoin) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Defx (Perps DEX)](https://finatic.dev/integrations/defx) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [DEGIRO](https://finatic.dev/integrations/degiro) | Broker | Yes | Yes | Trade | — | — | — | — | Login | Alpha |
| [Delta Exchange](https://finatic.dev/integrations/delta) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Alpha |
| [Deribit](https://finatic.dev/integrations/deribit) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Derive (Options & Perps)](https://finatic.dev/integrations/derive) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [DigiFinex](https://finatic.dev/integrations/digifinex) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Dukascopy](https://finatic.dev/integrations/dukascopy_jforex) | Broker | Yes | Yes | — | — | — | Trade | — | Login | Alpha |
| [dYdX](https://finatic.dev/integrations/dydx) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Exmo](https://finatic.dev/integrations/exmo) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Fmfwio](https://finatic.dev/integrations/fmfwio) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Foxbit](https://finatic.dev/integrations/foxbit) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [FXCM](https://finatic.dev/integrations/fxcm) | Broker | Yes | Yes | — | — | — | Trade | — | Login | Alpha |
| [Gate](https://finatic.dev/integrations/gate) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Alpha |
| [Gemini](https://finatic.dev/integrations/gemini_ccxt) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Hargreaves Lansdown](https://finatic.dev/integrations/hargreaves_lansdown) | Broker | Yes | — | — | — | — | — | — | Login | Alpha |
| [HashKey Global](https://finatic.dev/integrations/hashkey) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Alpha |
| [Hibachi](https://finatic.dev/integrations/hibachi) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Hitbtc](https://finatic.dev/integrations/hitbtc) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Hollaex](https://finatic.dev/integrations/hollaex) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [HTX (Huobi)](https://finatic.dev/integrations/htx) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [IG Group](https://finatic.dev/integrations/ig_group) | Broker | Yes | Yes | — | — | — | Trade | — | API key | Alpha |
| [Increase](https://finatic.dev/integrations/increase_api) | Bank | Yes | — | — | — | — | — | — | API key | Alpha |
| [INDODAX](https://finatic.dev/integrations/indodax) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Alpha |
| [Korbit](https://finatic.dev/integrations/korbit) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Alpha |
| [Kraken](https://finatic.dev/integrations/kraken_ccxt) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [KuCoin](https://finatic.dev/integrations/kucoin) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Alpha |
| [Kucoinfutures](https://finatic.dev/integrations/kucoinfutures) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Latoken](https://finatic.dev/integrations/latoken) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Luno](https://finatic.dev/integrations/luno) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [MEXC](https://finatic.dev/integrations/mexc) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Alpha |
| [Mode Trade (L2 Perps)](https://finatic.dev/integrations/modetrade) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [moomoo](https://finatic.dev/integrations/moomoo) | Broker | Yes | Yes | Trade | Trade | — | — | — | OAuth | Alpha |
| [Myokx](https://finatic.dev/integrations/myokx) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [NDAX](https://finatic.dev/integrations/ndax) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Alpha |
| [Novadax](https://finatic.dev/integrations/novadax) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [OKX](https://finatic.dev/integrations/okx) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Alpha |
| [Okxus](https://finatic.dev/integrations/okxus) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Oxfun](https://finatic.dev/integrations/oxfun) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Paradex](https://finatic.dev/integrations/paradex) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Alpha |
| [PayPal](https://finatic.dev/integrations/paypal_rest_api) | Bank | Yes | — | — | — | — | — | — | API key | Alpha |
| [Phemex](https://finatic.dev/integrations/phemex) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Poloniex](https://finatic.dev/integrations/poloniex) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Polymarket](https://finatic.dev/integrations/polymarket) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [RixTrade](https://finatic.dev/integrations/rixtrade) | Broker | Yes | Yes | — | Trade | — | — | — | API key | Alpha |
| [Timex](https://finatic.dev/integrations/timex) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Tokocrypto](https://finatic.dev/integrations/tokocrypto) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Toobit](https://finatic.dev/integrations/toobit) | Crypto exchange | Yes | Yes | — | — | — | — | Trade | API key | Alpha |
| [Trade Republic](https://finatic.dev/integrations/trade_republic) | Broker | Yes | Yes | Trade | — | — | — | — | Login | Alpha |
| [Upbit](https://finatic.dev/integrations/upbit) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Wealthsimple](https://finatic.dev/integrations/wealthsimple) | Broker | Yes | Yes | Trade | — | — | — | — | Login | Alpha |
| [Whitebit](https://finatic.dev/integrations/whitebit) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [WOO X](https://finatic.dev/integrations/woo) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [WOO X Pro](https://finatic.dev/integrations/woofipro) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [XT.com](https://finatic.dev/integrations/xt) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |
| [Zonda](https://finatic.dev/integrations/zonda) | Crypto exchange | Yes | — | — | — | — | — | Read | API key | Alpha |

Plus 432 broker-branded entries that reuse a connector listed above, such as MetaTrader brokers. They are listed on [finatic.dev/integrations](https://finatic.dev/integrations).
<!-- broker-matrix:end -->

## Install the skills

### Claude Code (plugin marketplace)

```
/plugin marketplace add FinaticORG/finatic-skills
/plugin install finatic@finatic
```

From a shell: `claude plugin marketplace add FinaticORG/finatic-skills` then `claude plugin install finatic@finatic`.
The plugin adds the four skills (as `/finatic:finatic-integrate` and so on) and the Finatic Developer MCP server.

To install the skills only, copy the folders into `.claude/skills/` (project) or `~/.claude/skills/` (personal).

### OpenAI Codex

Copy the skill folders into `.agents/skills/` in your repository, or `~/.agents/skills/` for all projects:

```bash
git clone --depth 1 https://github.com/FinaticORG/finatic-skills.git
mkdir -p .agents/skills && cp -R finatic-skills/skills/* .agents/skills/
```

Restart Codex if the skills do not appear.

### GitHub Copilot

Copy the skill folders into `.github/skills/` in your repository (or `~/.copilot/skills/` for personal use):

```bash
mkdir -p .github/skills && cp -R finatic-skills/skills/* .github/skills/
```

Copilot loads project skills from `.github/skills`, `.claude/skills`, or `.agents/skills` in the cloud agent, Copilot
CLI, and agent mode in VS Code.

### Cursor

Copy the skill folders into `.cursor/skills/` or `.agents/skills/` in your project (or `~/.cursor/skills/` for all
projects).

### Any other agent

Copy the `skills/<name>/` folders wherever your agent loads Agent Skills, or paste
[`snippets/AGENTS.md`](snippets/AGENTS.md) into your repository's `AGENTS.md`.

## AGENTS.md snippet

[`snippets/AGENTS.md`](snippets/AGENTS.md) is a short block for your repository's `AGENTS.md` (or `CLAUDE.md`) that
tells any coding agent how to work with Finatic safely and where the live docs are.

## Security

The skills never need your API key or webhook secret. Keep them in server-side environment variables and do not paste
them into prompts. Without sign-in the Developer MCP serves only public documentation and broker data. Signed in
(OAuth 2.1 with PKCE), it reads your own company's setup and never returns full API keys or webhook secrets; write tools
only propose a change that you approve in the browser. It cannot place orders or move money.

## Links

- Build with AI: https://finatic.dev/docs/build-with-ai
- Docs: https://finatic.dev/docs
- SDKs: [Client](https://github.com/FinaticORG/FinaticClientSDK) · [Node](https://github.com/FinaticORG/FinaticServerSDK-Node) · [Python](https://github.com/FinaticORG/FinaticServerSDK-Python)

## License

[Apache-2.0](LICENSE)
