---
name: finatic-connect-theming
description: Configure how Finatic Connect looks and behaves in your app. Use when embedding Connect with openPortal (iframe) or getPortalUrl (redirect), choosing light or dark mode, pre-filling the user's email, handling portal host events, or when a user asks to brand Connect or choose which brokers appear.
license: Apache-2.0
metadata:
  author: Finatic
  version: "1.2"
---

# Finatic Connect appearance and embedding

Connect is the hosted portal where an end user signs in to their broker, picks accounts, and grants your company access.

## Use live docs first

Check the current options with the Finatic Developer MCP (`https://api.finatic.dev/mcp/developer`):
`get_doc("/docs/quick-start/portal-configuration")`, `get_doc("/docs/quick-start/connecting-brokers")`,
`get_example("open portal")`. Without the MCP, read `https://finatic.dev/llms-full.txt`.
Only use options the docs describe; do not invent SDK parameters.
If the company tools are available on this connection (the user signed in as a company owner or admin), read the
company's current settings first: `get_theme()` (saved Theme Studio theme), `get_portal_config()` (catalog filters) and
`list_my_integrations()` (which institutions Connect shows). If the user allowed the app to propose changes, use
`update_theme(light, dark)` (token changes merged into the saved theme; `null` removes a token) and
`update_portal_config(allowed_broker_ids, kind, asset_types, stages)`. Each returns a link the user opens to approve in
the browser (with a fresh 2FA code if they use 2FA); then check `get_action_status(action_id)`. Otherwise changes are made in the console.

## Where each setting lives

| What | Where |
|---|---|
| Light or dark appearance for one open | `mode: 'light' \| 'dark'` on `openPortal()` / `getPortalUrl()` |
| Pre-filled user email | `email` on `openPortal()` / `getPortalUrl()` |
| Company brand, colors, portal styling | Finatic console → **Connect → Theme Studio** |
| Which institutions appear | Finatic console → **Connect → Catalog** |

Brand and institution availability are **not** SDK parameters. If the user wants custom colors or a reduced broker list,
point them to Theme Studio or Catalog in the console (`https://finatic.dev/home`) instead of writing code.
`mode` changes the appearance of a single open; it does not change the company theme.

## Client SDK (iframe)

Your backend mints a one-time token with `getToken()` / `get_token()` (90 seconds) and passes only the token to the
browser.

```ts
import { FinaticConnect } from '@finatic/client';

const finatic = await FinaticConnect.init(oneTimeToken, undefined, { apiEnvironment: 'sandbox' });

await finatic.openPortal({
  mode: 'dark',
  email: 'user@example.com',
  onSuccess: (userId) => console.log('Portal user linked:', userId),
  onEvent: (eventName, payload) => {
    if (eventName === 'account.grant.created') {
      // durable access: store the accountId, then wait for sync readiness
    }
  },
  onError: (error) => console.error(error),
  onClose: () => console.log('Portal closed'),
});
```

Optional `openPortal` props: `email`, `mode`, `onSuccess`, `onEvent`, `onError`, `onClose`.

`openPortal()` creates the iframe and sets `parent_origin` to your page origin so Connect can `postMessage` back.

Host events:

- `portal-success` — user linked to the session
- `portal-close` — user dismissed the portal
- `account.grant.created` / `account.grant.updated` / `account.grant.revoked` — durable grant lifecycle

Do **not** close the iframe on `onSuccess`: it means the session is ready, not that a grant exists. Durable access is
`onEvent('account.grant.created', payload)`.

## Server SDK (redirect)

```ts
const session = await finatic.v1.startSession();
if (!session.session_id) throw new Error(session.error ?? 'Session start failed');
const portalUrl = await finatic.v1.getPortalUrl({ mode: 'light' });
// Redirect the browser to portalUrl.
```

```python
session = await finatic.v1.start_session()
portal_url = await finatic.v1.get_portal_url(mode='light')
```

The returned URL is short-lived and contains a portal token: treat it as a secret, do not log or persist it, and do not
also pass a Client SDK token. It is meant for a top-level redirect. If you put it in your own iframe, add
`parent_origin` yourself — the Server SDK does not.

## Troubleshooting

- Portal does not open: check the token is fresh (90 s), `FinaticConnect.init()` ran first, and the browser console.
- No grant event: the user must select an account and approve access; broker sign-in alone is not completion.
- A broker is missing: check **Connect → Catalog** in the console and `list_integrations()` in the MCP.

Docs: https://finatic.dev/docs/quick-start/portal-configuration
