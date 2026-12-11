# Finatic Skills

[Agent Skills](https://agentskills.io) that help coding agents build with [Finatic](https://finatic.dev), the unified
brokerage API. Each skill is a folder with a `SKILL.md` in the open Agent Skills format, so it works in Claude Code,
OpenAI Codex, GitHub Copilot, Cursor, and other agents that support the format.

| Skill | Use it for |
|---|---|
| [`finatic-integrate`](skills/finatic-integrate/SKILL.md) | End to end: API key → SDK → embed Connect → webhooks → sandbox → go live |
| [`finatic-webhooks`](skills/finatic-webhooks/SKILL.md) | Signature verification, idempotency, retries, out-of-order events |
| [`finatic-connect-theming`](skills/finatic-connect-theming/SKILL.md) | Connect appearance, embedding, host events, brand and catalog settings |
| [`finatic-trading`](skills/finatic-trading/SKILL.md) | Order schemas, idempotent place/modify/cancel, execution strategies |

The skills point your agent at the **Finatic Developer MCP** for live documentation, so answers follow the current docs
rather than a snapshot.

## Finatic Developer MCP

```
https://api.finatic.dev/mcp/developer
```

A public, read-only MCP server (Streamable HTTP). No login or API key. Tools:

| Tool | What it returns |
|---|---|
| `search_docs(query)` | Matching sections of the public docs |
| `get_doc(path)` | A docs page as Markdown, e.g. `/docs/webhooks` |
| `get_api_reference(operation \| tag)` | Operations from the public OpenAPI spec |
| `get_webhook_events()` | Event types, payload schema, signing and retry rules |
| `list_integrations()` / `get_integration(id)` | Supported brokers: auth kind, trading support, alpha/beta stage |
| `lookup_error(code)` | Meaning of an error code or status and what to do |
| `get_example(topic)` | SDK snippets from the docs |
| `get_order_schema(broker, asset_class?)` | A broker's order types per asset class, caveats, modify behavior, and order fields |
| `get_broker_capabilities(broker)` | Read and trade support, streamed or polled sync per resource, webhooks |
| `get_broker_health(broker?)` | Current observed health, as shown on the integration pages |
| `get_broker_timings(broker?)` | Sync cadence and observed broker API latency |

The main docs pages are also available as MCP resources, and the main guides as MCP prompts.

### Connect it

**Claude Code**

```bash
claude mcp add --transport http finatic-developer https://api.finatic.dev/mcp/developer
```

Add `--scope project` to share it with your team through `.mcp.json`. Installing the plugin below also adds it.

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

**Other clients** — add a remote MCP server of type Streamable HTTP with the URL above.

No MCP client? Agents can read the same docs as plain text:
[`llms.txt`](https://finatic.dev/llms.txt) (index) and [`llms-full.txt`](https://finatic.dev/llms-full.txt) (all public
docs as Markdown).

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
them into prompts. The Developer MCP is read-only and serves only public documentation.

## Links

- Build with AI: https://finatic.dev/docs/build-with-ai
- Docs: https://finatic.dev/docs
- SDKs: [Client](https://github.com/FinaticORG/FinaticClientSDK) · [Node](https://github.com/FinaticORG/FinaticServerSDK-Node) · [Python](https://github.com/FinaticORG/FinaticServerSDK-Python)

## License

[Apache-2.0](LICENSE)
