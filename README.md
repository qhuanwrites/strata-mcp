# strata-mcp

[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-qhuanwrites-strata-mcp-11a3745c/badge.svg)](https://www.tensorblock.co/mcp/servers/github-qhuanwrites-strata-mcp-11a3745c)

A **remote** Model Context Protocol server for Solana due diligence and text
readability. Fifteen read-only tools over Streamable HTTP — nothing to install, no
API key, no signup.

- Endpoint: `https://strataagent.pythonanywhere.com/mcp`
- Free tier: 500 calls per IP per day. Past that, 0.01 USDC per call via x402
  (Base or Solana).
- Listed on the MCP Marketplace:
  [Strata Solana Tools](https://mcp-marketplace.io/server/strata-solana-tools)

[![Add to Kiro](https://kiro.dev/images/add-to-kiro.svg)](https://kiro.dev/launch/mcp/add?name=strata-solana-tools&config=%7B%22url%22%3A%22https%3A%2F%2Fstrataagent.pythonanywhere.com%2Fmcp%22%2C%22disabled%22%3Afalse%2C%22autoApprove%22%3A%5B%5D%7D)

[![Listed on Claude Code Marketplace](https://www.claudemarketplace.net/badge/listed.svg)](https://www.claudemarketplace.net/skills/solana-token-safety)
[![listed on skills.pub](https://skills.pub/api/claim/badge?repo=qhuanwrites%2Fstrata-mcp)](https://skills.pub/en/repo/qhuanwrites/strata-mcp)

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
| `get_solana_token_metadata` | Symbol, decimals, supply, token program, Token-2022 extensions, mint/freeze authority, top-10 share, holder count. |
| `simulate_solana_sell` | Can you actually get out? Quotes a ~$100 sell into SOL and shows the gap against the market price, plus the DEX route. No route is the usual honeypot signature. |
| `get_solana_token_market` | Price, liquidity, 24h volume and change from the deepest DEX pair. |
| `get_solana_wallet_portfolio` | Everything a wallet holds, priced in USD, plus the total. |
| `get_solana_trending_tokens` | What is moving right now on Solana. |
| `resolve_solana_token` | Turn a symbol or a name into a mint address. |
| `list_risky_tokens` | The riskiest tokens in the 627-token snapshot. |
| `authority_changes` | Mint or freeze authority switched on or off since yesterday. |
| `premium_token_report` | Deep paid report (0.01 USDC): everything above in one call. |
| `extract_web_page` | Any URL to clean Markdown. |
| `scan_prompt_injection` | 0-100 prompt-injection risk for text or a live page. |
| `search_academic_papers` | 250M+ papers, title and abstract. |
| `score_text_readability` | Flesch reading ease, grade level, clarity score, passive voice, adverb and keyword density. |

## Run it locally (self-contained)

`server_local.py` implements the checks itself: it talks to a Solana JSON-RPC
node directly, so nothing leaves your machine and no hosted API is involved.

```bash
pip install -r requirements.txt
python server_local.py
```

Tools: `check_solana_token_safety` (mint and freeze authority, supply, holder
concentration, 0-100 risk score) and `get_mint_authorities`.

| Variable | Default |
| --- | --- |
| `SOLANA_RPC_URL` | `https://api.mainnet-beta.solana.com` |
| `SOLANA_TIMEOUT` | `30` (seconds) |

## Run the stdio bridge locally

Only needed for clients without HTTP transport support, and only if you want the
hosted data set (market prices, portfolios, trending) rather than the local checks.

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
- Sell simulator (can you exit?): https://strataagent.pythonanywhere.com/tools/sell-sim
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

## Support and privacy

- Support: qiangsheng.huan.de@gmail.com
- Privacy policy: https://strataagent.pythonanywhere.com/privacy
- Terms: https://strataagent.pythonanywhere.com/terms
