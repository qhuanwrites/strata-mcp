"""Strata MCP server.

Solana token safety, DEX market data, wallet portfolios, trending tokens and
text readability, exposed as MCP tools. Every tool is a thin wrapper around the
public Strata HTTP API, so the same numbers are available to agents and to
plain scripts.

Run it locally:
    pip install -r requirements.txt
    python server.py

Point it at another deployment:
    STRATA_BASE_URL=https://example.com python server.py
"""

import os
import urllib.parse

import httpx

try:  # mcp 2.x
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # mcp 1.x called it FastMCP
    from mcp.server.fastmcp import FastMCP as _Server

BASE = os.environ.get("STRATA_BASE_URL", "https://strataagent.pythonanywhere.com").rstrip("/")
TIMEOUT = float(os.environ.get("STRATA_TIMEOUT", "30"))

_B58 = set("123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz")


def _address(value, field="address"):
    """Reject anything that is not a plausible base58 Solana address.

    Keeps user input out of the URL path unless it is 32-44 base58 characters,
    so a stray slash, query string or unicode cannot reshape the request.
    """
    text = (value or "").strip()
    if not 32 <= len(text) <= 44 or any(ch not in _B58 for ch in text):
        raise ValueError(
            "invalid Solana %s: expected 32-44 base58 characters, got %r" % (field, text[:60])
        )
    return urllib.parse.quote(text, safe="")


mcp = _Server("strata")


def _get(path: str, **params) -> dict:
    with httpx.Client(timeout=TIMEOUT) as client:
        response = client.get(BASE + path, params=params)
        response.raise_for_status()
        return response.json()


def _post(path: str, payload: dict) -> dict:
    with httpx.Client(timeout=TIMEOUT) as client:
        response = client.post(BASE + path, json=payload)
        response.raise_for_status()
        return response.json()


@mcp.tool()
def check_solana_token_safety(mint: str) -> dict:
    """Risk-check a Solana token by its mint address.

    Returns a 0-100 risk score plus the checks behind it: mint authority,
    freeze authority, top-10 holder concentration, Token-2022 extensions,
    decimals, supply and the list of triggered risk flags. A high score only
    means the mechanical checks found no usual rug setup; it is not a buy signal.
    """
    return _get("/api/v1/token/" + _address(mint, "mint"))


@mcp.tool()
def batch_check_solana_tokens(mints: list[str]) -> dict:
    """Screen a watchlist of up to five Solana mints in one call.

    Returns one compact row per mint: risk score, mint and freeze authority,
    top-10 holder share and flags. A bad address comes back as a per-row error
    instead of failing the whole batch.
    """
    rows = []
    for mint in list(mints or [])[:5]:
        try:
            data = _get("/api/v1/token/" + _address(mint, "mint"))
            rows.append(
                {
                    "mint": mint.strip(),
                    "symbol": data.get("symbol"),
                    "risk_score": data.get("risk_score"),
                    "mint_authority": data.get("mint_authority"),
                    "freeze_authority": data.get("freeze_authority"),
                    "top10_share": data.get("top10_share"),
                    "flags": data.get("flags", []),
                }
            )
        except Exception as exc:  # noqa: BLE001 - one bad row must not kill the batch
            rows.append({"mint": str(mint)[:60], "error": str(exc)[:120]})
    return {"count": len(rows), "tokens": rows}


@mcp.tool()
def get_solana_token_market(mint: str) -> dict:
    """Live market data for a Solana token from its deepest DEX pair.

    Returns price, liquidity, 24h volume, 24h change, FDV and a
    volume-to-liquidity ratio. Thin liquidity is where exits get stuck, so check
    this before the contract.
    """
    return _get("/api/v1/market/" + _address(mint, "mint"))


@mcp.tool()
def get_solana_wallet_portfolio(address: str) -> dict:
    """Every token holding in a public Solana wallet, with USD values.

    Returns the token accounts with a non-zero balance, prices where a DEX pair
    exists, and a total USD value. Works on any public wallet.
    """
    return _get("/api/v1/wallet/" + _address(address))


@mcp.tool()
def get_solana_trending_tokens(limit: int = 10) -> dict:
    """The Solana tokens trading most organically in the last 24 hours.

    Ranked by Jupiter's organic score, which weighs how much of the volume looks
    like real, varied participation rather than a loop between a few wallets.
    Each row carries price, 24h change, liquidity, holder count and live
    mint/freeze authority flags.
    """
    limit = max(1, min(20, int(limit)))
    return _get("/api/v1/trending", limit=limit)


@mcp.tool()
def score_text_readability(text: str) -> dict:
    """Readability and clarity report for any English text.

    Returns Flesch reading ease, Flesch-Kincaid grade, a 0-100 clarity score,
    keyword density, passive-voice and adverb hits, and plain-English
    improvement flags.
    """
    return _post("/api/v1/text/analyze", {"text": text})


if __name__ == "__main__":
    mcp.run()
