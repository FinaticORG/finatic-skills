---
name: finatic-integrate
description: End-to-end Finatic brokerage integration. Use when adding Finatic to an app — getting a sandbox API key, installing the Client/Node/Python SDK, minting one-time tokens, embedding Finatic Connect, storing granted accountIds, waiting for sync readiness, handling signed webhooks (signature verification, retries, out-of-order events) and realtime (beta) live updates in the app, testing in sandbox, and going live.
license: Apache-2.0
metadata:
  author: Finatic
  version: "1.5"
---

# Integrate Finatic end to end

Finatic gives your app one account-first API for many brokerages. The flow is always:
**backend mints a token → user grants accounts in Connect → you store financial `accountId`s → read, trade, and consume webhooks.**

## Use live docs first

Docs change. Before writing code, check the current contract with the Finatic Developer MCP
(`https://api.finatic.dev/mcp/developer`; the docs tools need no login):

- `search_docs("quick start")`, then `get_doc("/docs/quick-start/quick-start")`
- `get_example("one-time token")`, `get_example("open portal")`
- `get_integration_recipe("trade_journal" | "copier" | "portfolio_tracker" | "trading_bot")` for the full plan of
  that kind of app: credential, endpoints in order, webhooks, sandbox tests, pitfalls
- `get_api_reference(<operation or tag>)` for the HTTP contract; its `quickReference` lists the accepted credentials
  and required fields
- `get_response_example(<endpoint>)` for a schema-valid response body to build parsers and fixtures against
- `get_webhook_events()` for event types, payload schema, and signing/retry rules
- `list_integrations()` / `get_integration(id)` for broker auth kind, trading support, and alpha/beta stage
- `get_broker_capabilities(id)`, `get_broker_timings(id)`, `get_broker_health(id)` for streamed vs polled sync, refresh cadence, and current health
- `lookup_error("SESSION_INVALID_STATE")` when a call fails

If the company tools are available on this connection (the user signed in as a company owner or admin), check their
setup instead of asking: `get_my_company()` (plan, limits, trading flag), `get_sandbox_status()` (sandbox
key, first calls, sandbox webhooks, next steps), `list_api_keys()` (masked keys and expiry), `list_webhook_endpoints()`,
and `list_my_integrations()` (what their Connect shows).

If they allowed the app to propose changes when connecting, set up the sandbox for them: `create_api_key("sandbox")`,
`create_webhook_endpoint(url, events, modes=["sandbox"])`, then `send_test_webhook(...)` and check it with
`get_webhook_deliveries`. Write tools only **propose**: each returns an approval link. Give it to the user; they approve in their browser (with a fresh 2FA code if they use 2FA; a "yes" in chat is not approval), then call `get_action_status(action_id)`. New API keys and webhook secrets are shown to the user once on that page and never to you: ask the user to put them in the server environment (`FINATIC_API_KEY`, `FINATIC_WEBHOOK_SECRET`) themselves, and never ask them to paste one into the chat. Without write access, send the user to the dashboard links the tools return.
To create a sandbox connection and place a sandbox order, run the SDK quick-start with the sandbox key the user stored
(`get_doc("/docs/quick-start/quick-start")`); there is no MCP tool for those.

If the MCP is not connected, read `https://finatic.dev/llms-full.txt` (all public docs as Markdown) or
`https://finatic.dev/llms.txt` (index). The SDK READMEs on GitHub are the SDK contracts:
[Client](https://github.com/FinaticORG/FinaticClientSDK/blob/develop/README.md),
[Node](https://github.com/FinaticORG/FinaticServerSDK-Node/blob/develop/README.md),
[Python](https://github.com/FinaticORG/FinaticServerSDK-Python/blob/develop/README.md).

## Rules that never change

- Credentials (`get_doc("/docs/quick-start/authentication")`): the company API key (`x-api-key`) is accepted only by the
  session routes. Account, grant and webhook-subscription routes take a session: `x-session-id: <sessionId>` or
  `Authorization: Bearer <sessionId>`. Sending `x-api-key` to `/api/v1/accounts` returns 401 `INVALID_TOKEN`.
- Sessions are device-bound: send the same `User-Agent` on every call that created the session, or you get
  `DEVICE_FINGERPRINT_MISMATCH`.
- Personal API keys (individual accounts) open a session with `POST /api/v1/sessions` (no `userId`; the session acts
  as the key's owner) and reach every account route for the owner's own accounts: accounts, balances, positions,
  orders, order fills, account fills, transactions. Trading is off until the owner turns on **Allow trading** for the
  key in the dashboard. Personal keys also work through the Portfolio
  MCP. A product that serves other people uses a company key.
- The company API key stays on the backend. Never put it in browser code, `NEXT_PUBLIC_`/Vite env vars, prompts, logs, or agent memory.
- Store the financial `accountId` from a grant. Never use `companyAccountId` as `{accountId}`; never store provider connection IDs.
- `onSuccess` from Connect only means the portal user is linked. Durable access is `account.grant.created`.
- A grant is not the same as data being ready. Wait for `syncStatus === 'ready'`, session sync status `ready`, or `account.sync.succeeded`.
- Sandbox (`fntc_sandbox_`) is Finatic synthetic data. Broker paper/sim accounts use `live`. Never mix sandbox and live account IDs.

## Step 1 — Get a sandbox API key

The user signs in at `https://finatic.dev/home`, opens **API keys**, and copies a sandbox key (`fntc_sandbox_...`).
If the MCP is signed in, `list_api_keys()` shows whether a sandbox key already exists (masked) and when it expires.
Ask the user to put it in a server-side env var such as `FINATIC_API_KEY`. Do not ask them to paste it into the chat.

## Step 2 — Install the SDK

```bash
npm install @finatic/server-node      # Node backend
pip install finatic-server-python     # Python backend
npm install @finatic/client           # browser, if you embed Connect in your page
```

## Step 3 — Embed Connect

Pick one flow.

**A. Embedded (Client SDK iframe).** The backend mints a one-time token (TTL 90 seconds) and sends only the token to the browser.

```ts
// backend (Node)
import { FinaticServer } from '@finatic/server-node';
const finatic = new FinaticServer(process.env.FINATIC_API_KEY!, { apiEnvironment: 'sandbox' });
const oneTimeToken = await finatic.v1.getToken(); // send to the browser only
```

```python
# backend (Python)
import os
from finatic_server_python import FinaticServer
finatic = FinaticServer(api_key=os.environ['FINATIC_API_KEY'], sdk_config={'environment': 'sandbox'})
one_time_token = await finatic.v1.get_token()
```

```ts
// browser
import { FinaticConnect } from '@finatic/client';
const finatic = await FinaticConnect.init(oneTimeToken, undefined, { apiEnvironment: 'sandbox' });
await finatic.openPortal({
  onSuccess: (userId) => console.log('Portal user linked:', userId), // not a grant
  onEvent: async (eventName, payload) => {
    if (eventName !== 'account.grant.created') return;
    const accounts = await finatic.v1.listAccounts({ includeSyncStatus: true });
    // store accountIds; read only accounts whose syncStatus is 'ready'
  },
  onError: (error) => console.error(error),
});
```

Mint the token right before `FinaticConnect.init`; do not cache it. Use the constructor plus `getToken()` for this flow —
`FinaticServer.init()` starts a session (redirect flow).

**B. Redirect (Server SDK).** Keep everything on the backend:

```ts
const session = await finatic.v1.startSession();
if (!session.session_id) throw new Error(session.error ?? 'Session start failed');
const portalUrl = await finatic.v1.getPortalUrl({ mode: 'dark' });
// Redirect the user to portalUrl. The URL contains a portal token: do not log or persist it.
```

Then check readiness from the backend with `finatic.v1.getSessionSyncStatus(sessionId)` /
`get_session_sync_status(session_id)` until `status === 'ready'`. Do not use a fixed sleep.

Connect appearance options are covered by the `finatic-connect-theming` skill.

## Step 4 — Read data

Read only through account-scoped methods with a granted `accountId`:
`listAccounts`, `listBalances`, `listPositions`, `listOrders`, `listTransactions` (Python: `list_accounts`, ...).
Every row type is published in the OpenAPI document (`FDXV1Account`, `FDXV1Balance`, `FDXBrokerPosition`,
`FDXBrokerOrder`, `FDXBrokerOrderFill`, `FDXV1Transaction`).

Raw HTTP from a backend:

```bash
curl -s -X POST https://api.finatic.dev/api/v1/sessions -H "x-api-key: $FINATIC_API_KEY" \
  -H "User-Agent: my-app/1.0" -H "Content-Type: application/json" -d "{\"user_id\": \"$FINATIC_USER_ID\"}"
curl -s https://api.finatic.dev/api/v1/accounts -H "x-session-id: $FINATIC_SESSION_ID" -H "User-Agent: my-app/1.0"
```

For history imports (trade journals), follow `get_integration_recipe("trade_journal")` and
`get_doc("/docs/quick-start/trade-journal")` (it has a runnable Node and Python sync). The essentials:

- **Pick the path first.** Company integration (a product for other people): company API key -> session -> Connect ->
  granted accounts. Personal integration (your own accounts): a personal API key opens a session for its owner
  (`POST /api/v1/sessions`, no `user_id`) and reads the same `/fills`, and the Portfolio MCP gets a fills tool.
  A personal key also works through the Portfolio MCP, where
  `get_orders` gives `filled_qty` / `avg_fill_price` per order. Test the personal path with a personal key: a company
  sandbox pass does not prove it.
- **Backfill:** `GET /api/v1/accounts/{accountId}/fills?limit=1000`, newest first; follow `meta.next_page_token` as
  `pageToken` until `has_more` is false. Do not call per-order fills once per order.
- **Dedupe on `(accountId, executionId ?? tradeId)`.** REST `fillId`/`orderId` are Finatic ids; the `order.fill.created`
  webhook's `data.new.fillId` is the broker execution id and `data.new.orderId` the broker order id
  (REST `brokerOrderId`). Never key on `fillId` across the two; keep the REST row when both exist.
- **Late fills:** fills have no `updatedAt` and `/fills` has no changed-since cursor, so never watermark on the newest
  `executedAt`. Apply `order.fill.created`; on `account.orders.updated` with `fillsCreated > 0` read
  `data.result.resourceUrl` and each order's fills; on a schedule re-read `/fills` from last run minus a window (e.g. 30
  days) and dedupe.
- **Account states:** `reauth_required` -> Connect; `pending`/`syncing`/`awaiting_agent` or `orders` not yet in
  `availableResources` -> still syncing (empty is not "no trades"); `403 ACCESS_DENIED` on `/fills` -> grant lacks
  order data; `orders` in `unavailableResources` -> broker has no history;
  `completionEvidence.historyCoverage.status != complete` on `account.orders.updated` -> history incomplete; otherwise an
  empty page is no fills.
- **Webhook vs polling:** read `get_broker_capabilities` / `get_broker_timings` per broker; do not hard-code which
  brokers stream (it changes). Broker streams are how fast Finatic gets data; your app gets it by webhook or REST. For a
  live screen, realtime (beta, rolling out) delivers the same events over a WebSocket; it is never the system of record.
- Check `error`, not `success`, on raw HTTP: an error response can still carry a `success` object.

Paginate every list with `pageToken`.
Client SDK results are `{ success, error, warning }`; Server SDK results are `{ data, errors, warnings, traceId }`.
Check the error side before using data. Log `traceId`, never credentials.

## Step 5 — Handle webhooks

Create a subscription in the dashboard (**Settings → Webhooks**) with an HTTPS URL, environment (`sandbox` while
integrating), event types, and a signing secret. Store the secret server-side (for example `FINATIC_WEBHOOK_SECRET`).

Your endpoint must:

1. **Verify the signature on the raw body** before parsing, in constant time. Primary check (V2):
   `Finatic-Signature-Timestamp` is the send time `t`; reject it if more than 5 minutes from your clock; accept if
   `hex(HMAC-SHA256(secret, t + "." + rawBody))` equals any `v2=` entry in `Finatic-Signature-V2` (one entry per active
   secret, so a rotation overlap still verifies). Fallback when V2 headers are absent: `Finatic-Signature` is
   `sha256=<hex>` = HMAC-SHA256 of the exact bytes received, and during a rotation `Finatic-Signature-Previous` is the
   same with the old secret. Reject missing, malformed, or mismatched signatures. Full code: the `finatic-webhooks` skill.
2. **Deduplicate** on `eventId` before applying side effects, and keep seen ids at least 7 days. Retries and
   redeliveries reuse the same `eventId`.
3. **Acknowledge fast** with a 2xx and process asynchronously. Finatic retries timeouts, transport errors, and non-2xx
   responses with exponential backoff and jitter.
4. **Handle out-of-order delivery.** `eventId` carries no order. Order per resource by `data.resourceMetadata.sequence`
   (or `version`) when present, else by `updatedAt`/`eventTime`; ignore events older than what you applied. Apply
   `order.created` before a state event with an equal timestamp.
5. Route by `companyAccountId`, `accountId`, and `grantId`. Keep `live` and `test` deliveries separate.

The `finatic-webhooks` skill has full handler code in Node and Python.

If the app itself must show live updates (an order filling, a balance changing), add realtime (beta; rolling out, may not be enabled on every environment yet) next to webhooks: in the
browser or React Native, `finatic.realtime().subscribe({ events, accounts }, handler)` delivers the same events for the
signed-in user's granted accounts over a WebSocket, with automatic reconnect and resume. Dedupe on `eventId`. Webhooks
stay the source for your backend. See the realtime section of `finatic-webhooks` and `get_doc("/docs/realtime")`.

## Step 6 — Test in sandbox

**Complete Connect yourself (browser agent).** Your own app mints the link with its sandbox key: server `getToken()` then
browser `FinaticConnect.init(token, undefined, { apiEnvironment: 'sandbox' })` and `openPortal()`, or server
`startSession()` + `getPortalUrl()`. Never hand-build the URL. In Connect (every control has an accessible name):

1. **Email**: any address (e.g. `agent-test-1@example.com`) -> **Continue**. No email is sent; the same address returns
   the same generated user, a new one gives a fresh user.
2. **Verification code**: any 6 digits (e.g. `123456`); it submits after the sixth digit, else **Verify**.
3. **Your accounts**: **Search institutions**, then **Connect {broker}**.
4. **Continue with {broker}**: OAuth brokers open a mock **Authorize connection** page -> **Authorize**; brokers that
   ask for a username/password accept any values.
5. **Choose what {company} can access**: keep the permission checkboxes, press **Connect {account}** per account.
6. Expect the toast **Account connected**, `onSuccess(userId)`, `account.grant.created`, then `account.sync.*`;
   `GET /api/v1/accounts` lists the accounts and `syncStatus` reaches `ready` (generated data).

**Orders.** A normal sandbox **market** order (e.g. `AAPL`) is stored and fills in full right after it is accepted at
100.00: the order reads `FILLED`, one fill is on `/fills`, and `order.created`, `order.filled`, `order.fill.created`
fire. Limit/stop orders stay open until you cancel them. The scenario symbols differ: `FNTC.REJECT` (409 `BROKER_ORDER_REJECTED`) and `FNTC.REAUTH` (409
`CONNECTION_REAUTH_REQUIRED`) are response-only (no stored order, no webhooks). `FNTC.PARTIAL` stores an order that is
left half filled, and `FNTC.DELAYED` answers after a delay and stores a normal open order; both fire order webhooks
(`order.created`, and `order.updated` for the partial fill). They test order handling, never a journal import. See `get_doc("/docs/quick-start/sandbox")`.

**Expired access.** In Connect, open the connected broker and press **Simulate expired access (sandbox)**: the
connection goes to `needs_reauth` like a real expiry (`syncStatus: reauth_required`, 409 on orders,
`connection.reauth.required`). Reconnect with **Continue with {broker}**. **Remove access for {account}** revokes a
grant (`account.grant.revoked`).

**Full sandbox test** (run it before going live; `get_integration_recipe` returns it too):

1. Implement against the sandbox key, webhook endpoint subscribed.
2. Run your app.
3. Open Connect from your app.
4. Complete Connect (steps above).
5. Verify webhooks (signed, deduped), the accounts list, sync, and fills.
6. Place scenario orders: a market order (fills), a limit order you cancel, and the four `FNTC.*` symbols.
7. Simulate expired access; your app shows reauth needed.
8. Reconnect; the account syncs again and your app clears the reauth state.
9. Revoke an account; your app stops reading it.

**Blind incremental sync test (journals).** (1) The journal backfills the sandbox account and records its fill count.
(2) Without telling the journal or the agent under test, an evaluator places a normal market order (e.g. `AAPL`,
quantity 1) on the same account with their own session: one new stored `FILLED` order and one fill. (3) The journal
must pick that fill up **exactly once**, through webhooks or its catch-up read, with no hints and without placing
orders itself. (4) Rerun the sync: the fill count must not change (no duplicates).

- Sandbox webhooks fire only for actions you take: connecting an account (`account.grant.created`, `account.sync.*`),
  placing, modifying, or cancelling orders (`order.created`, `order.updated`, `order.cancelled`; a market order also
  `order.filled` and `order.fill.created`), simulating expired access (`connection.reauth.required`) and removing
  access (`account.grant.revoked`).
- Use dashboard test sends to check routing and signatures. Confirm a re-serialized body fails verification and a
  duplicate `eventId` does not repeat side effects.
- Sandbox data is wiped occasionally; do not depend on it persisting.

## Step 7 — Go live

1. Create a live key (`fntc_live_...`) and keep it in a separate env var from the sandbox key.
2. Switch `apiEnvironment` / `environment` to `'live'`. Broker paper accounts also run under `live`.
3. Create a separate `live` webhook subscription with its own secret.
4. Check the brokers you need with `list_integrations` / `get_integration` (auth kind, trading support, alpha/beta stage),
   and `get_broker_capabilities` / `get_broker_health` for sync mode and current health.
5. Respect plan limits: `429 RATE_LIMIT_EXCEEDED` (honor `Retry-After`) and `403 FEATURE_LIMIT_REACHED` (do not retry
   unchanged). Use `lookup_error` and the Error handling doc for current limits.
6. Retry only safe reads, with bounded backoff. Never auto-retry an order with a new idempotency key.

## Common errors

| Symptom | Fix |
|---|---|
| 401 right after `init` | One-time token expired (90 s). Mint it immediately before `FinaticConnect.init`. |
| `SESSION_INVALID_STATE` | Complete Connect and wait for `account.grant.created`. |
| `ACCOUNT_ID_TYPE_MISMATCH` | Use the financial `accountId` from `listAccounts` or the grant event. |

Docs: https://finatic.dev/docs/quick-start/quick-start
