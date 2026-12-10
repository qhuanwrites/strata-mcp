# strata-mcp

A **remote** Model Context Protocol server for Solana due diligence and text
readability. Six read-only tools over Streamable HTTP — nothing to install, no
API key, no signup.

- Endpoint: `https://strataagent.pythonanywhere.com/mcp`
- Free tier: 500 calls per IP per day. Past that, 0.01 USDC per call via x402
  (Base or Solana).
- Listed on the MCP Marketplace:
  [Strata Solana Tools](https://mcp-marketplace.io/server/strata-solana-tools)

## Connect

Any client that speaks Streamable HTTP — Claude Code, Cursor, VS Code, Windsurf,
Codex, Gemini CLI — can point straight at the endpoint:

```json
{
  "mcpServers": {
    "strata": {
      "type": "http",
      "url": "https://strataagent.pythonanywhere.com/mcp"
    }
  }
}
```

## Tools

| Tool | What it answers |
| --- | --- |
| `check_solana_token_safety` | Is this token safe to touch? Mint/freeze authority, supply, holder concentration, 0–100 risk score, plain-English flags. |
| `batch_check_solana_tokens` | Screen up to 5 tokens in one call — one compact line each. |
| `get_solana_token_market` | Price, liquidity, 24h volume and change from the deepest DEX pair. |
| `get_solana_wallet_portfolio` | Everything a wallet holds, priced in USD, plus the total. |
| `get_solana_trending_tokens` | What is moving right now on Solana. |
| `score_text_readability` | Flesch reading ease, grade level, clarity score, passive voice, adverb and keyword density. |

## Run the stdio bridge locally

Only needed for clients without HTTP transport support.

```bash
pip install -r requirements.txt
python server.py
```

## Environment

| Variable | Default |
| --- | --- |
| `STRATA_BASE_URL` | `https://strataagent.pythonanywhere.com` |
| `STRATA_TIMEOUT` | `30` (seconds) |

## Links

- Hosted endpoint: https://strataagent.pythonanywhere.com/mcp
- Web tools: https://strataagent.pythonanywhere.com/tools/token-check
- MCP Marketplace: https://mcp-marketplace.io/server/strata-solana-tools
- Official MCP Registry: `io.github.qhuanwrites/strata-solana`
- Release: https://github.com/qhuanwrites/strata-mcp/releases

MIT licensed.

## Full dataset (free)

The 10-token sample here is a slice. The full **627-token** table - risk score, mint and freeze
authority, top-10 and largest-holder share, supply, Token-2022 extensions, flags - is free:

- CSV: <https://strataagent.pythonanywhere.com/api/v1/token-directory.csv>
- Repo: <https://github.com/qhuanwrites/solana-token-safety-dataset>
- DOI: <https://doi.org/10.5281/zenodo.25059865> (CC0)
