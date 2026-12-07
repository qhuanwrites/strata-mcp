# strata-mcp

A **remote** Model Context Protocol server for Solana due diligence, wrapped as a
zero-dependency stdio bridge so any MCP client can use it — Claude Desktop, Cline,
Cursor, Windsurf, VS Code, or your own agent.

No API key. No signup. 500 free calls per IP per day, then 0.01 USDC per call via x402.

## Install

From the release (works today):

```bash
pip install https://github.com/qhuanwrites/strata-mcp/releases/download/v1.0.0/strata_mcp-1.0.0-py3-none-any.whl
```

From source:

```bash
git clone https://github.com/qhuanwrites/strata-mcp
pip install ./strata-mcp
```

## Configure

Claude Desktop (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "strata": {
      "command": "strata-mcp"
    }
  }
}
```

Clients that speak streamable HTTP can skip this package and connect straight to
`https://strataagent.pythonanywhere.com/mcp`.

## Tools

| Tool | What it answers |
| --- | --- |
| `check_solana_token_safety` | Is this token safe to touch? Mint/freeze authority, supply, holder concentration, 0–100 risk score, plain-English flags. |
| `batch_check_solana_tokens` | Screen up to 5 tokens in one call — one compact line each. |
| `get_solana_token_market` | Price, liquidity, 24h volume and change from the deepest DEX pair. |
| `get_solana_wallet_portfolio` | Everything a wallet holds, priced in USD, plus the total. |
| `get_solana_trending_tokens` | What is moving right now on Solana. |
| `score_text_readability` | Flesch reading ease, grade level, clarity score, passive voice, adverb and keyword density. |

## Environment

| Variable | Default |
| --- | --- |
| `STRATA_MCP_ENDPOINT` | `https://strataagent.pythonanywhere.com/mcp` |
| `STRATA_MCP_TIMEOUT` | `60` (seconds) |

## Links

- Hosted endpoint: <https://strataagent.pythonanywhere.com/mcp>
- Web tools: <https://strataagent.pythonanywhere.com/tools/token-check>
- Release: <https://github.com/qhuanwrites/strata-mcp/releases/tag/v1.0.0>
- Official MCP Registry: `io.github.qhuanwrites/strata-token-safety`

MIT licensed. Standard library only — no dependencies.
