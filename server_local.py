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

Both tools are read-only: they never sign or send a transaction.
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


if __name__ == "__main__":
    mcp.run()
