# Installing the Finatic Developer MCP (for AI agents)

The Finatic Developer MCP is a hosted remote server. There is nothing to clone, build or install, and no API key.

1. Add this entry to the client's MCP settings (for Cline: `cline_mcp_settings.json`):

```json
{
  "mcpServers": {
    "finatic-developer": {
      "type": "streamableHttp",
      "url": "https://api.finatic.dev/mcp/developer"
    }
  }
}
```

   Clients that name the transport differently use type `http` or "Streamable HTTP" with the same URL.

2. Reload the MCP servers. These read-only tools work without sign-in: `search_docs`, `get_doc`,
   `get_api_reference`, `get_webhook_events`, `list_integrations`, `get_integration`, `lookup_error`, `get_example`,
   `get_order_schema`, `get_broker_capabilities`, `get_broker_health`, `get_broker_timings`, `get_integration_recipe`,
   `validate_order`, `get_response_example`, `get_theme_schema`. Company tools are listed too and ask to sign in when
   called.

3. Check it works: call `search_docs` with `{"query": "webhooks"}`. It should return docs sections with URLs.

Optional, for company owners and admins: keep the same URL. When the user asks about their company, the client opens a
Finatic sign-in page (OAuth 2.1; a 2FA code if the account uses 2FA) and then gets read tools for that company's setup, plus tools that only
propose changes if the user opts in. Do not ask the user
for a Finatic API key or webhook secret; the server never needs them.
