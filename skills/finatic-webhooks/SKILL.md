---
name: finatic-webhooks
description: Build a Finatic webhook receiver. Use when handling Finatic events (account.grant.*, account.sync.*, account balance/position/transaction updates, order.* and order.fill.created, connection.reauth.required) — verifying the HMAC-SHA256 signature (V2 with a send-time window, v1 fallback, secret rotation) on the raw body, deduplicating by eventId, acknowledging fast, surviving retries, and applying out-of-order events safely. Also covers realtime (beta) WebSocket updates (the same events delivered to a browser or mobile app): when to use realtime instead of or next to webhooks, `finatic.realtime().subscribe`, resume, and close codes.
license: Apache-2.0
metadata:
  author: Finatic
  version: "1.5"
---

# Finatic webhooks

Finatic posts JSON events to an HTTPS endpoint you control, scoped to the company account and account grant that own
the subscription.

## Use live docs first

Before coding, fetch the current contract from the Finatic Developer MCP (`https://api.finatic.dev/mcp/developer`):

- `get_webhook_events()` — event catalog, payload JSON schema, headers, signing and retry rules
- `get_doc("/docs/webhooks")` — the full webhooks guide
- `get_doc("/docs/realtime")`, `get_doc("/docs/realtime-reference")` and `get_doc("/docs/webhooks-vs-realtime")` — live updates in an app (realtime is beta)
- `get_example("verify signature")` — current Node and Python snippets

If the company tools are available on this connection (the user signed in as a company owner or admin), debug with
real data: `list_webhook_endpoints()` for the configured URLs and subscribed events, and
`get_webhook_deliveries(endpoint, event_type, since)` for recent attempts with HTTP status and errors
(`delivery_id` shows the delivered payload, with signatures and secrets removed).

Without the MCP, read `https://finatic.dev/docs/webhooks` or `https://finatic.dev/llms-full.txt`.
The event catalog is also public at `GET https://api.finatic.dev/api/v1/webhooks/catalog`. Use the catalog instead of
hard-coding the event list.

## Set up a subscription

Subscriptions are managed in the dashboard: sign in at `https://finatic.dev/home`, open **Settings → Webhooks**, and set
an HTTPS URL, the `live` or `sandbox` environment, the event types, and a signing secret. If the user allowed the app to
propose changes in the MCP, use `create_webhook_endpoint`, `update_webhook_endpoint`, `delete_webhook_endpoint`,
`rotate_webhook_secret` and `send_test_webhook` instead. Write tools only **propose**: each returns an approval link. Give it to the user; they approve in their browser (with a fresh 2FA code if they use 2FA; a "yes" in chat is not approval), then call `get_action_status(action_id)`. New API keys and webhook secrets are shown to the user once on that page and never to you: ask the user to put them in the server environment (`FINATIC_API_KEY`, `FINATIC_WEBHOOK_SECRET`) themselves, and never ask them to paste one into the chat. Store the secret server-side
(for example `FINATIC_WEBHOOK_SECRET`). Never paste it into prompts, logs, or source control.

## Delivery format

Headers include `X-Finatic-Event` (event type), `X-Finatic-Event-Id` / `Finatic-Event-Id`, `X-Finatic-Timestamp` /
`Finatic-Timestamp`, `X-Finatic-Delivery` (`live` or `test`), and the signature headers (every delivery is signed; each
header also has an `X-` twin with the same value):

- `Finatic-Signature-Timestamp`: the **send time** in unix seconds. It is regenerated on every attempt, so a retry
  carries a fresh value.
- `Finatic-Signature-V2`: one or more comma-separated `v2=<hex>` entries, each `hex(HMAC-SHA256(secret, "<t>.<raw body>"))`
  where `<t>` is the `Finatic-Signature-Timestamp` value. There is one entry per active secret (two during a rotation).
- `Finatic-Signature`: legacy v1, `sha256=<hex>` = HMAC-SHA256(secret, raw body), no timestamp.
- `Finatic-Signature-Previous`: during a secret rotation overlap, the v1 signature made with the **previous** secret.
  `Finatic-Signature` is then made with the new secret.

The body has `schemaVersion`, `eventId`, `eventType`, `createdAt`, `environment`, `companyAccountId`, `accountId`,
`grantId`, `resource` (`resourceType`, `resourceId`, ...), and `data` with `resourceMetadata`, `old` (when a prior state
was seen), and `new` (the resource after the change).

## Receiver checklist

1. Read the **raw body** bytes. Do not parse and re-serialize before verifying.
2. Verify the signature with a constant-time compare, preferring V2:
   - Read `Finatic-Signature-Timestamp` (`t`) and reject it if it is more than 5 minutes from your clock.
   - Compute `hex(HMAC-SHA256(secret, t + "." + rawBody))` and accept if it equals **any** `v2=` entry in
     `Finatic-Signature-V2`. During a rotation the header carries one entry per active secret, so a receiver on either
     the old or the new secret passes.
   - If V2 headers are absent, fall back to v1: `sha256=` + hex HMAC-SHA256(secret, raw body) against
     `Finatic-Signature`, and during a rotation also against `Finatic-Signature-Previous`. The v1 check has no
     replay bound, so rely on step 3 for it.
   Reject absent, malformed, or mismatched signatures (for example with 401). Rotate the secret in the dashboard, then
   deploy the new value; deliveries keep verifying during the overlap.
3. Insert `eventId` into a processed-events store (unique key). If it already exists, return 2xx and stop. Keep seen ids
   for at least 7 days: retries and manual redeliveries reuse the `eventId`, and the 5-minute window does not cover them.
4. Enqueue the event and return 2xx quickly. Any 2xx is success; timeouts, transport errors, and non-2xx responses are
   retried with exponential backoff and jitter up to the attempt limit.
5. In the worker, apply events per resource using the ordering rules below.
6. Route and authorize with `companyAccountId`, `accountId`, and `grantId`. Keep `live` and `test` deliveries apart.

### Node (Web Request/Response handler)

```ts
import { createHmac, timingSafeEqual } from 'node:crypto';

const TOLERANCE_SECONDS = 300;

function safeEqual(a: string, b: string): boolean {
  return a.length === b.length && timingSafeEqual(Buffer.from(a), Buffer.from(b));
}

function verify(rawBody: string, headers: Headers, secret: string): boolean {
  const hmac = (data: string) => createHmac('sha256', secret).update(data, 'utf8').digest('hex');
  const v2 = headers.get('finatic-signature-v2') ?? headers.get('x-finatic-signature-v2');
  const t = headers.get('finatic-signature-timestamp') ?? headers.get('x-finatic-signature-timestamp');
  if (v2 && t) {
    if (!/^\d+$/.test(t) || Math.abs(Date.now() / 1000 - Number(t)) > TOLERANCE_SECONDS) return false;
    const expected = hmac(`${t}.${rawBody}`);
    return v2.split(',').some((entry) => entry.trim().startsWith('v2=') && safeEqual(entry.trim().slice(3), expected));
  }
  // v1 fallback: body-only, no replay bound (dedupe on eventId is the guard).
  const expected = 'sha256=' + hmac(rawBody);
  return ['finatic-signature', 'finatic-signature-previous'].some((name) => {
    const value = headers.get(name) ?? headers.get(`x-${name}`);
    return value != null && safeEqual(value, expected);
  });
}

export async function POST(request: Request) {
  const rawBody = await request.text();
  if (!verify(rawBody, request.headers, process.env.FINATIC_WEBHOOK_SECRET!)) {
    return new Response('invalid signature', { status: 401 });
  }

  const event = JSON.parse(rawBody);
  // if (await alreadyProcessed(event.eventId)) return new Response('ok');
  // await enqueue(event);
  return new Response('ok', { status: 200 });
}
```

With Express, mount the route with `express.raw({ type: 'application/json' })` so you get the exact bytes.

### Python

```python
import hashlib
import hmac
import os
import time

TOLERANCE_SECONDS = 300


def _hmac(data: bytes) -> str:
    key = os.environ['FINATIC_WEBHOOK_SECRET'].encode('utf-8')
    return hmac.new(key, data, hashlib.sha256).hexdigest()


def is_valid_finatic_signature(raw_body: bytes, headers) -> bool:
    """headers: a case-insensitive mapping (Flask/FastAPI request.headers)."""

    def get(name: str):
        return headers.get(name) or headers.get('x-' + name)

    v2, t = get('finatic-signature-v2'), get('finatic-signature-timestamp')
    if v2 and t:
        if not t.isdigit() or abs(time.time() - int(t)) > TOLERANCE_SECONDS:
            return False
        expected = _hmac(t.encode() + b'.' + raw_body)
        return any(
            hmac.compare_digest(entry.strip()[3:], expected)
            for entry in v2.split(',')
            if entry.strip().startswith('v2=')
        )
    # v1 fallback: body-only, no replay bound (dedupe on eventId is the guard).
    expected = 'sha256=' + _hmac(raw_body)
    return any(
        hmac.compare_digest(value, expected)
        for value in (get('finatic-signature'), get('finatic-signature-previous'))
        if value
    )
```

In FastAPI use `await request.body()`; in Flask use `request.get_data()`.

The published server SDK verifiers currently check the v1 header only, with a `createdAt` window. Use the code above (or
`verifyWebhook` and add the V2 check) until the SDK adds V2.

## Out-of-order and duplicate events

Deliveries for one resource can arrive out of order, and an event can restate state you already hold.
`eventId` is only an idempotency key; it carries no order.

Order per `resource.resourceId` using `data.resourceMetadata`:

- `sequence` (when present): apply only if higher than the last applied sequence for that resource.
- `version` (when present): same rule as `sequence`.
- Otherwise `updatedAt` and `eventTime`: ignore events older than the state you already applied.
- An event whose fields equal what you already applied is a safe no-op.
- Absent fields mean "not provided", never zero.

```ts
function isNewer(incoming: Meta, applied?: Meta): boolean {
  if (!applied) return true;
  if (incoming.sequence != null && applied.sequence != null) return incoming.sequence > applied.sequence;
  if (incoming.version != null && applied.version != null) return incoming.version > applied.version;
  const a = Date.parse(incoming.updatedAt ?? incoming.eventTime ?? '');
  const b = Date.parse(applied.updatedAt ?? applied.eventTime ?? '');
  if (Number.isNaN(a) || Number.isNaN(b)) return true; // cannot compare: re-read the resource instead of guessing
  return a >= b; // equal timestamps: see order.created rule below
}
```

## Order events

| Event | Sent when | `data.new` |
|---|---|---|
| `order.created` | Finatic first sees the order (once) | order |
| `order.updated` | Status or terms change without a final state, e.g. `PARTIALLY_FILLED` (can repeat) | order |
| `order.filled` | Order reaches `FILLED` (once) | order |
| `order.fill.created` | One execution is recorded (once per fill) | fill |
| `order.cancelled` | Cancelled or expired (once) | order |
| `order.rejected` | Broker rejected it (once) | order |

- Every order emits `order.created` first. An order first seen already final produces `order.created` plus the final
  state event; when their timestamps are equal, apply `order.created` first and treat the state event as newer.
- Execution prices and quantities come from `order.fill.created` (`data.new.fillId`, `orderId`, `quantity`, `price`,
  `executedAt`, optional `commission` and `venue`). Fills and state events can arrive in either order.
- In `order.fill.created`, `data.new.fillId` is the broker execution id and `data.new.orderId` the broker order id. REST
  rows use Finatic ids for `fillId`/`orderId`. To match a webhook fill with a REST fill, key on
  `(accountId, executionId ?? tradeId)`; match orders on the REST order's `brokerOrderId`.
- `side` can be `UNKNOWN` — direction not proven. Never treat it as `BUY` or `SELL`; for order mirroring, hold or skip
  until a later event or read carries a proven side.

## Delivery timing

Stream-enabled brokers send order events as the broker reports them. Other brokers are polled in the background
(about every 5 minutes, never longer than 15). Which brokers and resources are streamed changes over time: read it from
`get_broker_timings(broker)` (Developer MCP) or `syncMode` per resource on `GET /api/v1/integrations`; never hard-code
a list. Consume webhooks rather than polling yourself; after your endpoint was down, re-read the affected accounts or
orders once.

## Testing

- Use a `sandbox` subscription while integrating. In sandbox, events fire only for your own actions: connecting an
  account in the portal; placing, modifying, or cancelling orders through the API (a market order fills at once and
  sends `order.filled` and `order.fill.created`); **Simulate expired access (sandbox)** in Connect
  (`connection.reauth.required`); removing access (`account.grant.revoked`). `FNTC.*` scenario orders send nothing.
- Full sandbox test: see `finatic-integrate` Step 6 (open Connect from your app, complete it, verify webhooks, scenario
  orders, simulate expiry, reconnect, revoke).
- Use dashboard test sends to validate routing and signatures.
- Prove that a parsed-and-re-serialized body fails verification and that a duplicate `eventId` causes no second effect.

## Live updates in an app (realtime, beta)

> **Beta.** Realtime is in beta: it is rolling out and may not be enabled on every environment yet.

Webhooks are the server-to-server channel. When the user is looking at a screen that should update as an order fills or
a position changes, use realtime: the same events over one WebSocket, straight to a browser or React Native app, with no
server of yours in the loop. Read `/docs/realtime` and `/docs/realtime-reference` with `get_doc` before coding; this is
the short version.

- **Common pattern.** Load state over REST, subscribe, and on `resume_gap` reload over REST. REST is also the backfill
  and the recovery path.
- **Use both when the app needs both.** Webhooks keep your database correct whether or not a user is online. Realtime
  keeps the visible screen current. Never treat a socket as your only record of an event.
- **Same events.** Same catalog, bodies, `eventId` values and order as webhooks. Dedupe on `eventId` across both channels
  and across reconnects (delivery is at-least-once). Each realtime frame adds a `sequence`, which exists only for resume.
- **Narrower scope.** A connection gets events for one end user (the session's user), in one environment, for accounts
  that user granted to the company, and only the data clusters of each grant. Other users' events and company-level
  events never arrive. Do not use realtime to feed a backend that needs every user's events.
- **Client SDK, no API key in the app.** The server starts the session as before. The app calls
  `finatic.realtime().subscribe({ events, accounts }, handler)`, which returns `{ id, unsubscribe() }`. The handler gets
  `{ sequence, subscriptionId, event }`, where `event` is the webhook body. The SDK gets the one-time ticket, connects,
  reconnects with backoff, resumes from the last `sequence`, and dedupes per subscription on `eventId`. Omit `events` or
  `accounts` for all. Listen with `onStatusChange`, `onError`, and `onResumeGap` (reload via REST). On Node pass
  `finatic.realtime({ WebSocket })` from `ws`. React: `useFinaticRealtime(finatic, { events, accounts, onResumeGap },
  handler)` from `@finatic/client/react`, which returns `{ status }`. Works in browsers and React Native. A backgrounded mobile app should use push, not a socket.
- **Without the SDK:** `POST /api/v1/realtime/ticket` with the session headers (single use, 30 seconds), then connect to
  `wss://realtime.finatic.dev/v1/stream?ticket=...`. Never put the session id in a URL. Send JSON control messages
  (`subscribe`, `unsubscribe`, `ping`, `resume`; 4 KB, 10 per second, up to 20 subscriptions). Server messages are
  `ready`, `ack`, `event`, `pong`, `error`, `resume_gap`, `resumed`.
- **Resume.** After a drop, get a new ticket, `subscribe`, then send `resume` once with the last processed `sequence`.
  Events are buffered for 24 hours. On `resume_gap`, reload state through the REST API.
- **Close codes.** `1001`, `1011`, `4503`: new ticket, backoff, resume. `4401`: new ticket. `4410`: session expired or
  24-hour connection age; new ticket (needs a valid session), resume. `4429`: company connection limit for this
  environment; back off. `4403`: no granted account left; send the user through Connect again. `4400`: malformed message;
  fix the client, do not loop.
- **Limits.** Free plan: 5 concurrent connections per company per environment (live and sandbox counted separately).
  Enterprise limits are set per company by contract; do not assume a number.

Docs: https://finatic.dev/docs/webhooks and https://finatic.dev/docs/realtime
