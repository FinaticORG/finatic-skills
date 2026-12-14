---
name: finatic-trading
description: Place, modify, cancel, and track brokerage orders through Finatic. Use when writing order code with the Finatic SDKs or REST API — checking canTrade on the grant, fetching the account order schema, sending idempotent order commands, handling executionStrategy (cancel-replace, native modify, async MetaTrader commands), Event Contract eligibility, and reconciling orders after timeouts.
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
- `get_order_schema("<broker id>", "<asset class>")` — order types, caveats, modify behavior, and required and optional order fields for that broker
- `validate_order("<broker id>", <order>)` — checks an order body against that schema without sending it, and catches
  read-model fields copied by mistake (`accountId`, `quantity`, `side`)
- `get_integration_recipe("copier")` / `get_integration_recipe("trading_bot")` — the end-to-end plan
- `get_broker_capabilities("<broker id>")` — whether the broker supports trading, and place/modify/cancel support
- `get_broker_health("<broker id>")` — current observed health before you debug a failing order
- `get_example("place order")`, `lookup_error("<code>")`

Without the MCP, read `https://finatic.dev/llms-full.txt`.

## Requirements for every command

- An active account grant with `canTrade: true`. Read access does not authorize trading; if `canTrade` is false, send
  the user back through Connect to grant trading for that account.
- A valid financial `accountId`.
- Broker-specific fields from the account's order schema.
- An idempotency key per distinct command.

## Workflow

1. Confirm the grant has `canTrade: true`.
2. Fetch the schema: `finatic.v1.getAccountOrderSchema({ accountId, action: 'place' })`
   (`GET /api/v1/accounts/{accountId}/order-schemas?action=place`). Actions: `place`, `modify`, `cancel`.
   Use `supportedOrderTypesByAssetClass` and the field requirements instead of hard-coding a broker matrix.
3. Submit `{ order: { ... } }` with an idempotency key. `accountId` goes in the URL path only; never put it in
   `order` (schemas reject it). The `accountId` inside `order` in responses is the read model.
4. Check `accepted` and the embedded order snapshot.
5. Track state with `listOrders`, `getAccountOrderFills`, or webhooks (`order.*`, `order.fill.created`). For all
   executions in a date range use `GET /api/v1/accounts/{accountId}/fills` (paged with `pageToken`).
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
  accountId, orderId, idempotencyKey: 'partner-order-123-modify-1',
  body: { order: { orderQty: 2, price: 185.25 } },
});
await finatic.v1.cancelAccountOrder({ accountId, orderId, idempotencyKey: 'partner-order-123-cancel-1' });
```

Python: `modify_account_order(account_id, order_id, {...}, idempotency_key=...)`,
`cancel_account_order(account_id, order_id, idempotency_key=...)`.

## Instruments

When a read returns `instrument.finaticInstrumentId`, send that opaque value as `finaticInstrumentId` in the order.
Never derive IDs from a product root or contract code, and never substitute another contract month. Some brokers need
broker-native fields (for example `instrumentId` and `amount`/`units`); the place schema tells you which.

`finaticInstrumentId` is optional. For a futures contract no read has returned yet, send `assetType: "future"` and the
contract symbol exactly as that broker lists it (formats differ per broker); Finatic resolves the broker's instrument id
and the broker rejects symbols it does not list. There is no public contract search endpoint yet, so never build a
contract symbol from a root.

## Who can trade

- Company products: a company API key, Connect, and a grant with `canTrade: true` per account.
- Individuals trading their own accounts: the Portfolio MCP (`https://api.finatic.dev/mcp`) with OAuth. Trading is
  allowed per account and per app at consent, which sets `canTrade` on that app's grant. Personal API keys are
  read-only and cannot trade.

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
  Broker paper accounts run under `live`. Test failure paths with the symbols `FNTC.PARTIAL`, `FNTC.REJECT`,
  `FNTC.REAUTH` and `FNTC.DELAYED` (deterministic outcomes, not stored, no webhooks).

Docs: https://finatic.dev/docs/quick-start/trading
