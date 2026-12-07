# Strata MCP — Solana token safety and text readability

A [Model Context Protocol](https://modelcontextprotocol.io) server for Solana token due diligence and text readability. Use the hosted endpoint (no install) or run it locally over stdio.

**Hosted endpoint:** `https://strataagent.pythonanywhere.com/mcp` (streamable HTTP, no API key)

## Tools

### `check_solana_token_safety`

Give it a Solana token mint address. It returns a 0-100 risk score plus the checks behind it: mint authority, freeze authority, top-10 holder concentration, Token-2022 extensions, decimals, supply and a list of triggered risk flags.

A high score is not a buy signal. It only means the mechanical checks found no usual rug setup.

### `score_text_readability`

Give it any text. It returns Flesch reading ease, Flesch-Kincaid grade, a 0-100 clarity score, keyword density, passive-voice hits and plain-English improvement flags.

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

## Connect — local over stdio

Node (18+):

```json
{
  "mcpServers": {
    "strata": {
      "command": "npx",
      "args": ["-y", "strata-mcp"]
    }
  }
}
```

Python (3.9+):

```json
{
  "mcpServers": {
    "strata": {
      "command": "strata-mcp"
    }
  }
}
```

Both local packages call the same hosted API, so they need no key either.

## Limits and pricing

Free: 500 calls per IP per day. After that the same endpoints are available pay-per-call at $0.01 in USDC on Solana over [x402](https://x402.org) — the 402 response carries the exact payment requirements, so an agent can pay and retry without an account. The `X-PAYMENT` header accepts both a raw transaction signature and a standard x402 base64 payload.

## Also available as plain HTTP

- `GET /api/v1/token/{mint}` — token safety report
- `POST /api/v1/text/analyze` — readability report
- OpenAPI: https://strataagent.pythonanywhere.com/openapi.json
- Agent map: https://strataagent.pythonanywhere.com/llms.txt

## Human pages

- Token checker: https://strataagent.pythonanywhere.com/tools/token-check
- Readability checker: https://strataagent.pythonanywhere.com/tools/readability
- Per-token reports: https://strataagent.pythonanywhere.com/t/bonk

## Licence

MIT for the contents of this repository. The hosted API is a service and is not part of that licence.
