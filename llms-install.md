# Installing Strata Solana Tools

Strata is a **remote** MCP server. Nothing is installed, built or run locally — you only add one URL.

- Endpoint: `https://strataagent.pythonanywhere.com/mcp`
- Transport: Streamable HTTP (MCP protocol `2025-06-18`)
- Auth: none. No signup, no API key, no OAuth.
- Free tier: 500 calls per IP per day. After that, paid routes answer `402` with an x402 v2 challenge (USDC on Solana, $0.01 per call).

## Cline

Open **MCP Servers → Remote Servers → Add remote server**, or add this to `cline_mcp_settings.json`:

```json
{
  "mcpServers": {
    "strata": {
      "type": "streamableHttp",
      "url": "https://strataagent.pythonanywhere.com/mcp",
      "disabled": false,
      "autoApprove": ["check_solana_token_safety", "score_text_readability"]
    }
  }
}
```

## Claude Code

```bash
claude mcp add --transport http strata https://strataagent.pythonanywhere.com/mcp
```

## Cursor / VS Code

```json
{
  "mcpServers": {
    "strata": { "url": "https://strataagent.pythonanywhere.com/mcp" }
  }
}
```

## Tools

| Tool | What it returns |
| --- | --- |
| `check_solana_token_safety` | Mint and freeze authority, Token-2022 extensions, top-10 holder share, 0-100 risk score and flags |
| `batch_check_solana_tokens` | The same screen for up to five mints in one call |
| `get_solana_token_market` | DEX price, liquidity, 24h volume and price change |
| `get_solana_trending_tokens` | Trending Solana tokens with volume and liquidity |
| `get_solana_wallet_portfolio` | SPL token balances and USD values for a wallet |
| `score_text_readability` | Flesch reading ease, grade level, clarity score and suggestions |

## Verify the install

```bash
curl -s -X POST https://strataagent.pythonanywhere.com/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"curl","version":"1.0"}}}'
```

A successful install returns a JSON-RPC result with `serverInfo.name` = `strata-token-safety`.

## Links

- Docs: https://strataagent.pythonanywhere.com/docs
- OpenAPI: https://strataagent.pythonanywhere.com/openapi.json
- x402 manifest: https://strataagent.pythonanywhere.com/.well-known/x402.json
- Glama: https://glama.ai/mcp/connectors/io.github.qhuanwrites/strata-mcp
