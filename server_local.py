"""Strata local MCP server - self-contained Solana token checks.

Unlike ``server.py`` (a stdio bridge to the hosted Strata API), this file talks
to a Solana JSON-RPC node directly, so the whole check runs on your machine.

Run it:
    pip install -r requirements.txt
    python server_local.py

Point it at another RPC:
    SOLANA_RPC_URL=https://your-rpc.example.com python server_local.py
"""

import os
from typing import Any

import httpx

try:  # mcp 2.x
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # mcp 1.x called it FastMCP
    from mcp.server.fastmcp import FastMCP as _Server

RPC = os.environ.get("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")
TIMEOUT = float(os.environ.get("SOLANA_TIMEOUT", "30"))

_B58 = set("123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz")

mcp = _Server("strata-local")


def _check_address(value: str) -> str:
    text = (value or "").strip()
    if not 32 <= len(text) <= 44 or any(ch not in _B58 for ch in text):
        raise ValueError("invalid Solana address: expected 32-44 base58 characters")
    return text


def _rpc(method: str, params: list) -> Any:
    payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    with httpx.Client(timeout=TIMEOUT) as client:
        response = client.post(RPC, json=payload)
        response.raise_for_status()
        body = response.json()
    if "error" in body:
        raise RuntimeError("RPC error: %s" % body["error"].get("message", body["error"]))
    return body.get("result")


def _mint_info(mint: str) -> dict:
    result = _rpc("getAccountInfo", [mint, {"encoding": "jsonParsed"}])
    value = (result or {}).get("value")
    if not value:
        raise ValueError("mint not found on this cluster")
    parsed = ((value.get("data") or {}).get("parsed") or {}).get("info") or {}
    if "supply" not in parsed:
        raise ValueError("account is not an SPL token mint")
    return parsed


def _largest_accounts(mint: str) -> list:
    try:
        result = _rpc("getTokenLargestAccounts", [mint])
    except Exception:
        return []
    return (result or {}).get("value") or []


def _shares(holders: list, supply: int) -> list:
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
    score = 0
    flags = []
    if info.get("freezeAuthority"):
        score += 25
        flags.append("freeze authority is still active - the issuer can freeze your wallet")
    if info.get("mintAuthority"):
        score += 20
        flags.append("mint authority is still active - supply can be inflated at will")
    top1 = shares[0] if shares else 0.0
    top10 = sum(shares[:10])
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
def check_solana_token_safety(mint: str) -> dict:
    """Check a Solana token for the usual rug-pull signals.

    Returns mint and freeze authority status, total supply, the share held by
    the largest accounts and a 0-100 risk score (higher is riskier). Read-only:
    it never signs or sends a transaction.
    """
    mint = _check_address(mint)
    info = _mint_info(mint)
    supply = int(info.get("supply") or 0)
    decimals = int(info.get("decimals") or 0)
    holders = _largest_accounts(mint)
    shares = _shares(holders, supply)
    score, flags = _score(info, shares)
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
        "risk_score": score,
        "risk_flags": flags,
        "rpc": RPC,
    }


@mcp.tool()
def get_mint_authorities(mint: str) -> dict:
    """Return only the mint and freeze authority of a Solana token.

    Cheaper than the full report when you just need to know whether the issuer
    can still mint or freeze.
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
