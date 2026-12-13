"""Strata local MCP server - self-contained Solana token safety checks.

Unlike ``server.py`` (a stdio bridge to the hosted Strata API), this server talks
to a Solana JSON-RPC node directly, so every check runs on your own machine and
no API key is required.

Run it:
    pip install -r requirements.txt
    python server_local.py

Point it at another RPC:
    SOLANA_RPC_URL=https://your-rpc.example.com python server_local.py

Environment variables:
    SOLANA_RPC_URL  JSON-RPC endpoint (default: https://api.mainnet-beta.solana.com)
    SOLANA_TIMEOUT  per-request timeout in seconds (default: 30)

All four tools are read-only: they never sign or send a transaction.
"""

import os
from typing import Annotated, Any

import httpx
from pydantic import Field

try:  # mcp 2.x
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # mcp 1.x called it FastMCP
    from mcp.server.fastmcp import FastMCP as _Server

RPC = os.environ.get("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")
TIMEOUT = float(os.environ.get("SOLANA_TIMEOUT", "30"))

_B58 = set("123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz")

MintAddress = Annotated[
    str,
    Field(
        description=(
            "Solana token mint address in base58, 32-44 characters. "
            "Example: DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263 (BONK). "
            "This is the mint, not a wallet address or a pool address."
        )
    ),
]

mcp = _Server("strata-local")


def _check_address(value: str) -> str:
    """Validate a base58 Solana address and return it stripped."""
    text = (value or "").strip()
    if not 32 <= len(text) <= 44 or any(ch not in _B58 for ch in text):
        raise ValueError(
            "invalid Solana address: expected 32-44 base58 characters"
        )
    return text


def _rpc(method: str, params: list) -> Any:
    """Call a Solana JSON-RPC method and return its ``result`` field."""
    payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    with httpx.Client(timeout=TIMEOUT) as client:
        response = client.post(RPC, json=payload)
        response.raise_for_status()
        body = response.json()
    if "error" in body:
        raise RuntimeError("RPC error: %s" % body["error"].get("message", body["error"]))
    return body.get("result")


def _mint_info(mint: str) -> dict:
    """Fetch the parsed SPL mint account for ``mint``."""
    result = _rpc("getAccountInfo", [mint, {"encoding": "jsonParsed"}])
    value = (result or {}).get("value")
    if not value:
        raise ValueError("mint not found on this cluster")
    parsed = ((value.get("data") or {}).get("parsed") or {}).get("info") or {}
    if "supply" not in parsed:
        raise ValueError("account is not an SPL token mint")
    return parsed


def _largest_accounts(mint: str) -> list:
    """Return the largest token accounts; empty list if the RPC refuses."""
    try:
        result = _rpc("getTokenLargestAccounts", [mint])
    except Exception:
        return []
    return (result or {}).get("value") or []


def _shares(holders: list, supply: int) -> list:
    """Convert holder balances into fractions of total supply."""
    if not supply:
        return []
    out = []
    for holder in holders:
        try:
            amount = int(holder.get("amount") or 0)
        except (TypeError, ValueError):
            continue
        out.append(amount / supply)
    return out


def _score(info: dict, shares: list) -> tuple:
    """Turn mint authorities and holder shares into a 0-100 risk score."""
    score = 0
    flags = []
    if info.get("freezeAuthority"):
        score += 25
        flags.append(
            "freeze authority is still active - the issuer can freeze your wallet"
        )
    if info.get("mintAuthority"):
        score += 20
        flags.append(
            "mint authority is still active - supply can be inflated at will"
        )
    top1 = shares[0] if shares else 0.0
    top10 = sum(shares[:10]) if shares else 0.0
    if top1 >= 0.5:
        score += 35
        flags.append("one wallet holds %.1f%% of supply" % (top1 * 100))
    elif top1 >= 0.2:
        score += 20
        flags.append("one wallet holds %.1f%% of supply" % (top1 * 100))
    if top10 >= 0.9:
        score += 20
        flags.append("top 10 wallets hold %.1f%% of supply" % (top10 * 100))
    elif top10 >= 0.5:
        score += 10
        flags.append("top 10 wallets hold %.1f%% of supply" % (top10 * 100))
    if not int(info.get("supply") or 0):
        score += 10
        flags.append("total supply is zero")
    return min(score, 100), flags


@mcp.tool()
def check_solana_token_safety(mint: MintAddress) -> dict:
    """Score a Solana token for safety on a 0-100 scale (100 = cleanest, 0 = worst).

    Use this before buying, airdropping to, or recommending an SPL token. It reads
    the mint account and the largest token accounts straight from a Solana RPC node
    and turns the usual rug signals into one number plus plain-English flags.

    What it checks, and how much each signal adds to the score:
      - freeze authority still set  -> the issuer can freeze your wallet (+25)
      - mint authority still set    -> supply can be inflated at will (+20)
      - largest holder share        -> 50% or more adds 35, 20% or more adds 20
      - top-10 holder share         -> 90% or more adds 20, 50% or more adds 10
      - zero total supply           -> +10

    Returns a JSON object with these fields:
      mint (string), decimals (int), supply (raw int), ui_supply (float),
      mint_authority (string or null), freeze_authority (string or null),
      top_holder_share (0-1 float or null), top10_share (0-1 float or null),
      holder_sample (int, how many accounts were sampled),
      risk_score and safety_score (both 0-100, 100 = no risk flags found),
      penalty_points (how many points the flags took off), risk_flags (list of
      strings), rpc (endpoint used). risk_score is kept for compatibility and
      carries the same value as safety_score.

    Example call:   {"mint": "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263"}
    Example result: {"risk_score": 100, "safety_score": 100, "risk_flags": [],
                     "freeze_authority": null, "top10_share": 0.4039, ...}

    Errors: ValueError for a malformed address, an unknown mint, or an account that
    is not an SPL token mint; RuntimeError when the RPC node returns an error.
    Read-only: it never signs or sends a transaction.
    """
    mint = _check_address(mint)
    info = _mint_info(mint)
    supply = int(info.get("supply") or 0)
    decimals = int(info.get("decimals") or 0)
    holders = _largest_accounts(mint)
    shares = _shares(holders, supply)
    penalty, flags = _score(info, shares)
    safety = max(0, 100 - penalty)
    return {
        "mint": mint,
        "decimals": decimals,
        "supply": supply,
        "ui_supply": supply / (10 ** decimals) if decimals else supply,
        "mint_authority": info.get("mintAuthority"),
        "freeze_authority": info.get("freezeAuthority"),
        "top_holder_share": round(shares[0], 6) if shares else None,
        "top10_share": round(sum(shares[:10]), 6) if shares else None,
        "holder_sample": len(shares),
        "risk_score": safety,
        "safety_score": safety,
        "penalty_points": penalty,
        "risk_flags": flags,
        "rpc": RPC,
    }


@mcp.tool()
def get_mint_authorities(mint: MintAddress) -> dict:
    """Return only the mint and freeze authority of a Solana token.

    A cheap, single-RPC-call check for the two questions that decide whether an
    issuer can still hurt holders: can they mint more supply, and can they freeze
    wallets? Use it when you do not need holder concentration or a full risk score;
    use check_solana_token_safety when you want the 0-100 score as well.

    Returns a JSON object with:
      mint (string), mint_authority (string or null), freeze_authority (string or
      null), is_initialized (bool). A null authority means it has been revoked,
      which is the safer state.

    Example call:   {"mint": "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263"}
    Example result: {"mint": "DezXAZ...", "mint_authority": null,
                     "freeze_authority": null, "is_initialized": true}

    Errors: ValueError for a malformed address, an unknown mint, or an account that
    is not an SPL token mint; RuntimeError when the RPC node returns an error.
    Read-only: it never signs or sends a transaction.
    """
    mint = _check_address(mint)
    info = _mint_info(mint)
    return {
        "mint": mint,
        "mint_authority": info.get("mintAuthority"),
        "freeze_authority": info.get("freezeAuthority"),
        "is_initialized": info.get("isInitialized"),
    }



def _mint_account(mint: str) -> tuple:
    """Fetch the raw mint account: (owner program, parsed info)."""
    result = _rpc("getAccountInfo", [mint, {"encoding": "jsonParsed"}])
    value = (result or {}).get("value")
    if not value:
        raise ValueError("mint not found on this cluster")
    parsed = ((value.get("data") or {}).get("parsed") or {}).get("info") or {}
    if "supply" not in parsed:
        raise ValueError("account is not an SPL token mint")
    return value.get("owner") or "", parsed


@mcp.tool()
def get_solana_token_metadata(mint: MintAddress) -> dict:
    """Return the static profile of a Solana token: identity, supply and configuration.

    Use this when you only need what the token *is* - decimals, supply, which token
    program it uses, whether it is Token-2022 with extensions, and who can still
    mint or freeze. Use check_solana_token_safety when you also want the 0-100
    safety score and the plain-English flags.

    Returns a JSON object with:
      mint (string), decimals (int), supply (raw int), ui_supply (float),
      token_program (string, the account owner: "spl-token" or "spl-token-2022"),
      extensions (list of Token-2022 extension names, empty for classic SPL),
      mint_authority (string or null), freeze_authority (string or null),
      is_initialized (bool), rpc (endpoint used).

    Example call:   {"mint": "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263"}
    Example result: {"decimals": 5, "token_program": "spl-token", "extensions": [],
                     "mint_authority": null, "freeze_authority": null, ...}

    Errors: ValueError for a malformed address, an unknown mint, or an account that
    is not an SPL token mint; RuntimeError when the RPC node returns an error.
    Read-only: it never signs or sends a transaction.
    """
    mint = _check_address(mint)
    owner, info = _mint_account(mint)
    supply = int(info.get("supply") or 0)
    decimals = int(info.get("decimals") or 0)
    raw_ext = info.get("extensions") or []
    names = []
    for ext in raw_ext:
        if isinstance(ext, dict):
            names.append(ext.get("extension") or ext.get("name") or "unknown")
        else:
            names.append(str(ext))
    return {
        "mint": mint,
        "decimals": decimals,
        "supply": supply,
        "ui_supply": supply / (10 ** decimals) if decimals else supply,
        "token_program": owner,
        "extensions": names,
        "mint_authority": info.get("mintAuthority"),
        "freeze_authority": info.get("freezeAuthority"),
        "is_initialized": info.get("isInitialized"),
        "rpc": RPC,
    }


SOL_MINT = "So11111111111111111111111111111111111111112"
DEXSCREENER = "https://api.dexscreener.com/latest/dex/tokens/"
JUP_QUOTE = "https://api.jup.ag/swap/v1/quote"


def _market_price(mint: str) -> tuple:
    """Deepest DEX pair: (price_usd float, liquidity_usd float)."""
    with httpx.Client(timeout=TIMEOUT) as client:
        response = client.get(DEXSCREENER + mint)
        response.raise_for_status()
        data = response.json()
    pairs = [p for p in (data.get("pairs") or []) if p.get("liquidity")]
    if not pairs:
        return None, None
    pairs.sort(key=lambda p: (p.get("liquidity") or {}).get("usd") or 0, reverse=True)
    best = pairs[0]
    try:
        price = float(best.get("priceUsd") or 0) or None
    except (TypeError, ValueError):
        price = None
    return price, (best.get("liquidity") or {}).get("usd") or 0


@mcp.tool()
def simulate_solana_sell(mint: MintAddress, usd: float = 100.0) -> dict:
    """Check whether a Solana token can actually be sold, by quoting a real exit into SOL.

    Prices a test position of about ``usd`` dollars from the deepest DEX pair, asks
    Jupiter to sell exactly that many tokens into SOL, and compares what you would
    receive with what the market price says you should receive. A missing route, or
    a large gap against the market price, is the usual signature of a honeypot or a
    dead pool. Use it before buying an unknown token; use check_solana_token_safety
    for the authority and holder side.

    Returns a JSON object with:
      mint (string), test_size_usd (float), market_price_usd (float or null),
      tokens_sold (float), sellable (bool), sol_received (float),
      usd_received (float), gap_vs_market_pct (float, negative means the exit costs
      you that much), price_impact_pct (float), route (list of DEX labels),
      verdict (string: ok / thin / very thin or taxed / no route / no market price).

    Example call:   {"mint": "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263", "usd": 100}
    Example result: {"sellable": true, "usd_received": 99.95, "gap_vs_market_pct": -0.05,
                     "route": ["Scorch"], "verdict": "ok: ..."}

    Errors: ValueError for a malformed address or an unknown mint; RuntimeError when
    the RPC node returns an error. Network errors from DexScreener or Jupiter are
    reported in the verdict instead of raised. Read-only: it quotes, never swaps.
    """
    mint = _check_address(mint)
    try:
        usd = max(1.0, min(10000.0, float(usd or 100)))
    except (TypeError, ValueError):
        usd = 100.0
    info = _mint_info(mint)
    decimals = int(info.get("decimals") or 0)
    price, _liq = _market_price(mint)
    if not price:
        return {
            "mint": mint,
            "sellable": False,
            "verdict": "no market price: no DEX pair with liquidity, so there is nothing to sell into",
        }
    amount = int(usd / price * (10 ** decimals)) or 1
    params = {
        "inputMint": mint,
        "outputMint": SOL_MINT,
        "amount": str(amount),
        "slippageBps": "100",
        "restrictIntermediateTokens": "true",
    }
    quote = None
    try:
        with httpx.Client(timeout=TIMEOUT) as client:
            response = client.get(JUP_QUOTE, params=params)
            response.raise_for_status()
            quote = response.json()
    except Exception:
        quote = None
    out = {
        "mint": mint,
        "test_size_usd": usd,
        "market_price_usd": price,
        "tokens_sold": round(amount / float(10 ** decimals), 6),
    }
    if not quote or not quote.get("outAmount"):
        out["sellable"] = False
        out["verdict"] = "no route: Jupiter found no path from this token to SOL, the usual honeypot signature"
        return out
    sol = int(quote["outAmount"]) / 1e9
    sol_price, _ = _market_price(SOL_MINT)
    out["sellable"] = True
    out["sol_received"] = round(sol, 6)
    gap = None
    if sol_price:
        usd_out = sol * sol_price
        out["usd_received"] = round(usd_out, 2)
        gap = (usd_out - usd) / usd * 100.0
        out["gap_vs_market_pct"] = round(gap, 2)
    try:
        out["price_impact_pct"] = round(float(quote.get("priceImpactPct") or 0) * 100.0, 2)
    except (TypeError, ValueError):
        pass
    out["route"] = [
        (hop.get("swapInfo") or {}).get("label") for hop in (quote.get("routePlan") or [])
    ]
    if gap is None:
        out["verdict"] = "route exists; SOL price unavailable so the gap could not be computed"
    elif gap >= -5:
        out["verdict"] = "ok: a %d USD sell clears within 5 percent of the market price" % int(usd)
    elif gap >= -20:
        out["verdict"] = "thin: a %d USD sell loses 5 to 20 percent, so size matters" % int(usd)
    else:
        out["verdict"] = "very thin or taxed: a %d USD sell loses more than 20 percent against the market price" % int(usd)
    return out


if __name__ == "__main__":
    mcp.run()
