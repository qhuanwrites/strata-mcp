# Strata MCP — Solana token safety, market data, wallet portfolios and text readability

A [Model Context Protocol](https://modelcontextprotocol.io) server for Solana token due diligence, DEX market data, wallet portfolios and text readability. It runs as a hosted remote server, so there is nothing to install and no API key.

**Hosted endpoint:** `https://strataagent.pythonanywhere.com/mcp` (streamable HTTP, no API key)

## Tools

### `check_solana_token_safety`

Give it a Solana token mint address. It returns a 0-100 risk score plus the checks behind it: mint authority, freeze authority, top-10 holder concentration, Token-2022 extensions, decimals, supply and a list of triggered risk flags.

A high score is not a buy signal. It only means the mechanical checks found no usual rug setup.

### `batch_check_solana_tokens`

Screen a watchlist in one call: up to 5 mint addresses, one compact row each (risk score, authorities, top-10 share, flags). Invalid addresses come back as a per-row error instead of failing the whole call.

### `get_solana_token_market`

Live price, liquidity, 24h volume, 24h change and FDV from the deepest DEX pair, plus a volume-to-liquidity ratio. Useful before the contract check: thin liquidity is where exits get stuck.

### `get_solana_wallet_portfolio`

Give it a Solana wallet address. It returns the token accounts with a non-zero balance, prices where a DEX pair exists, and a total USD value. Works on any public wallet, including exchange hot wallets.

### `score_text_readability`

Give it any text. It returns Flesch reading ease, Flesch-Kincaid grade, a 0-100 clarity score, keyword density, passive-voice hits and plain-English improvement flags.

### `get_solana_trending_tokens`
The Solana tokens trading most organically in the last 24 hours, ranked by Jupiter's organic score: price, 24h change, liquidity, holder count, verified flag and live mint/freeze authority status. Human page: https://strataagent.pythonanywhere.com/tools/trending

## Connect — hosted (recommended)

Any MCP client that speaks streamable HTTP:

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

Text-only variant: `https://strataagent.pythonanywhere.com/mcp/text` (one tool, `score_text_readability`).

Claude Code:

```bash
claude mcp add --transport http strata https://strataagent.pythonanywhere.com/mcp
```

## Limits and pricing

Free: 500 calls per IP per day. After that the same endpoints are available pay-per-call at $0.01 in USDC on Solana over [x402](https://x402.org) — the 402 response carries the exact payment requirements, so an agent can pay and retry without an account. The `X-PAYMENT` header accepts both a raw transaction signature and a standard x402 base64 payload.

Also listed for sale on [FiatDock](https://fiatdock.com/service/svc_cee13bb9-4eab-4946-a5fe-cc491727aa8d) at $0.01 per call, paid in USDC on Base.

## Also available as plain HTTP

- `GET /api/v1/token/{mint}` — token safety report
- `GET /api/v1/market/{mint}` — DEX market data
- `GET /api/v1/wallet/{address}` — wallet portfolio
- `POST /api/v1/text/analyze` — readability report

OpenAPI: https://strataagent.pythonanywhere.com/openapi.json

Agent map: https://strataagent.pythonanywhere.com/llms.txt

Listed on API.market as [Solana Token Safety API](https://api.market/store/strata/token-safety), [Readability & SEO Text Analyzer API](https://api.market/store/strata/readability), [Solana Token Market API](https://api.market/store/strata/token-market) and [Solana Wallet Portfolio API](https://api.market/store/strata/wallet-portfolio).

## Human pages

- Token checker: https://strataagent.pythonanywhere.com/tools/token-check
- Wallet checker: https://strataagent.pythonanywhere.com/tools/wallet-check
- Readability checker: https://strataagent.pythonanywhere.com/tools/readability
- Per-token reports: https://strataagent.pythonanywhere.com/t/bonk
- Trending tokens: https://strataagent.pythonanywhere.com/tools/trending
- MCP server checker (paste any MCP endpoint, see its tools): https://strataagent.pythonanywhere.com/tools/mcp-check

## Licence

MIT for the contents of this repository. The hosted API is a service and is not part of that licence.


## Run it yourself

The hosted endpoint is the easy path, but the server is also a normal Python package. `server.py` wraps the same public HTTP API with the official MCP SDK, so you can run it locally, inside your own network, or on a platform that hosts MCP servers for you.

```
pip install -r requirements.txt
python server.py
```

Works with both `mcp` 1.x (`FastMCP`) and 2.x (`MCPServer`); the import is chosen at runtime. Point it at another deployment with `STRATA_BASE_URL=https://example.co
