---
name: finatic-trading
description: Place, modify, cancel, and track brokerage orders through Finatic. Use when writing order code with the Finatic SDKs or REST API — looking up a broker's exact order body (order types, required fields, timeInForce, example bodies) from its public order schema, checking canTrade on the grant, fetching the account order schema, sending idempotent order commands, handling executionStrategy (cancel-replace, native modify, async MetaTrader commands), Event Contract eligibility, and reconciling orders after timeouts.
license: Apache-2.0
metadata:
  author: Finatic
  version: "1.1"
---

# Trading with Finatic

Orders are account-scoped. The route `accountId` is the financial account ID from a grant, never `companyAccountId`.

## Use live docs first

Broker support changes. Before writing order code, check with the Finatic Developer MCP
(`https://api.finatic.dev/mcp/developer`):

- `get_doc("/docs/quick-start/trading")` — current trading guide
- `get_api_reference(<operation or tag>)` — HTTP request/response schema for the order routes under
  `/api/v1/accounts/{accountId}/orders`
- `get_order_schema("<broker id>", action="place", asset_type="<asset type>")` — the broker's exact order body: order
  types per asset type, required fields, accepted `timeInForce` values, multi-leg support, modify and cancel behavior,
  example request bodies checked against Finatic's order code, and the full JSON Schema. `action` is `place`, `modify`
  or `cancel`; `asset_type` is `equity`, `equity_option`, `crypto`, `future`, `forex`, `cfd` or `event_contract`
- `get_broker_capabilities("<broker id>")` — whether the broker supports trading, and place/modify/cancel support
- `get_broker_health("<broker id>")` — current observed health before you debug a failing order
- `get_example("place order")`, `lookup_error("<code>")`

Without the MCP, the same order schemas are public with no sign-in or API key:

- `GET https://api.finatic.dev/api/v1/integrations/{broker}/order-schema?action=place&assetType=equity_option`
- `https://finatic.dev/order-schemas.json` (every broker that trades through Finatic, in one file)
- the **Trading** section of `https://finatic.dev/integrations/{broker}`

Never guess an order body: copy the fields and enum values from the order schema. For the docs, read
`https://finatic.dev/llms-full.txt`.

## Order body rules

- Lowercase values: `"action": "buy"`, `"orderType": "limit"`, `"timeInForce": "day"`. Options use
  `"assetType": "equity_option"` (not `option` or `OPTION`).
- Size is `orderQty` (or `notional` where the schema allows it). The limit price is `price`; the stop trigger is
  `stopPrice`. There is no `limitPrice` in an order body.
- Order reads and webhooks use a different read model (uppercase `BUY`/`LIMIT`, `quantity`, `limitPrice`). Do not copy
  read-model fields into an order.
- The public schema is broker-wide. A connected account can be narrower (trading enabled, options level, region), so
  check the account's own schema before placing.

Example, a single-leg Robinhood option (from `get_order_schema("robinhood", asset_type="equity_option")`), sent to
`POST /api/v1/accounts/{accountId}/orders` with an `Idempotency-Key` header:

```json
{
  "broker": "robinhood",
  "order": {
    "assetType": "equity_option",
    "action": "buy",
    "orderType": "limit",
    "timeInForce": "day",
    "symbol": "AAPL",
    "expirationDate": "2027-01-15",
    "strikePrice": 230,
    "optionType": "call",
    "positionEffect": "open",
    "orderQty": 1,
    "price": 2.15
  }
}
```

## Requirements for every command

- An active account grant with `canTrade: true`. Read access does not authorize trading; if `canTrade` is false, send
  the user back through Connect to grant trading for that account.
- A valid financial `accountId`.
- The fields the broker's order schema requires (public schema first, account schema for account limits).
- An idempotency key per distinct command.

## Workflow

1. Confirm the grant has `canTrade: true`.
2. Build the body from the broker's order schema (`get_order_schema` or the public route above). Before placing,
   fetch the account's schema: `finatic.v1.getAccountOrderSchema({ accountId, action: 'place' })`
   (`GET /api/v1/accounts/{accountId}/order-schemas?action=place`); it can be narrower than the broker-wide one.
   Actions: `place`, `modify`, `cancel`. Never hard-code a broker matrix.
3. Submit `{ order: { ... } }` with an idempotency key.
4. Check `accepted` and the embedded order snapshot.
5. Track state with `listOrders`, `getAccountOrderFills`, or webhooks (`order.*`, `order.fill.created`).
6. Modify or cancel only while the broker and the returned schema allow it.

## Place

```ts
const result = await finatic.v1.createAccountOrder({
  accountId,
  idempotencyKey: 'partner-order-123',
  body: {
    order: {
      orderType: 'market',
      assetType: 'equity',
      action: 'buy',
      timeInForce: 'day',
      symbol: 'AAPL',
      orderQty: 1,
    },
  },
});
```

```python
result = await finatic.v1.create_account_order(
    account_id,
    {'order': {'orderType': 'market', 'assetType': 'equity', 'action': 'buy',
               'timeInForce': 'day', 'symbol': 'AAPL', 'orderQty': 1}},
    idempotency_key='partner-order-123',
)
```

An optional top-level `broker` must match the grant's broker. The result includes `action`, `accepted`,
`executionStrategy`, `order`, `clientOrderId`, `supersededOrderId`, and `message`.

| `executionStrategy` | Meaning |
|---|---|
| `CANCEL_REPLACE` | Broker requires cancel plus replacement; `supersededOrderId` can be set |
| `NATIVE_MODIFY` | Broker supports same-ID modification |
| `ASYNC_COMMAND` | MetaTrader 4/5: queued to the customer's EA; `accepted: true` is not execution proof |

For `ASYNC_COMMAND`, handle `MT_COMMAND_TIMEOUT` and `MT_COMMAND_REJECTED` explicitly; acknowledgements can take up to
90 seconds.

## Modify and cancel

Send only changed fields and a **new** idempotency key for each distinct command.

```ts
await finatic.v1.modifyAccountOrder({
  accountId, orderId, idempotencyKey: 'partner-order-124',
  body: { order: { orderQty: 2, price: 185.25 } },
});
await finatic.v1.cancelAccountOrder({ accountId, orderId, idempotencyKey: 'partner-order-123-cancel-1' });
```

The modify schema (`get_order_schema(broker, action="modify")`) lists which fields each broker can change; some brokers
also need `orderType`.

Python: `modify_account_order(account_id, order_id, {...}, idempotency_key=...)`,
`cancel_account_order(account_id, order_id, idempotency_key=...)`.

## Instruments

When a read returns `instrument.finaticInstrumentId`, send that opaque value as `finaticInstrumentId` in the order.
Never derive IDs from a product root or contract code, and never substitute another contract month. Send `symbol` as
the broker lists it; Finatic resolves the broker's own instrument id (eToro included).

## Event Contracts

Use the account order schema's `eventContract` capability. Open orders only when `publicEnabled === true`,
`accountEntitled === true`, and `closingOnly !== true`. Treat anything else, including a missing capability, as a hard
block. Do not infer support from a provider-wide trading flag or catalog visibility.

## Safety rules

- Never auto-retry place, modify, or cancel with a new idempotency key. A timeout can happen after the broker accepted
  the command: keep the original key and reconcile order state first.
- Reuse a key only for the exact same command.
- An order `side` of `UNKNOWN` means the direction is not proven; never act on it as `BUY` or `SELL`.
- Show users the operation, a stable error code, and a trace reference. Never show raw broker bodies, tokens,
  credentials, or account identifiers.
- Log `traceId` (same as the `X-Request-Id` header) with your own order ID and idempotency key, and quote it to support.
- In sandbox, trading is simulated and fires `order.created`, `order.updated`, and `order.cancelled` webhooks.
  Broker paper accounts run under `live`.

Docs: https://finatic.dev/docs/quick-start/trading
