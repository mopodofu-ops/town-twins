"""Flashpoint.AI MCP client: wallet sign-in + automatic x402 (USDC on Base) payment per tool call.

Server: https://api.flashpoint.ai/mcp (MCP Streamable HTTP, JSON-RPC 2.0)
Auth:   wallet JWT - sign an EIP-191 challenge with the wallet key (docs: /authentication#mcp-wallet-jwt)
Pay:    paid tools answer HTTP 402 with x402 terms; x402HttpxClient signs an EIP-3009 USDC
        authorization and retries. Flashpoint only settles when the tool succeeds.

Safety: every payment is checked against FLASHPOINT_BUDGET_USD (total, default $8) and a
$1 per-call cap, and logged to results/flashpoint_spend.jsonl. Payments still in flight count
against the budget, so parallel calls in one process can't overshoot it together.

Env (.env): FLASHPOINT_WALLET_KEY, FLASHPOINT_WALLET_ADDRESS, FLASHPOINT_BUDGET_USD
"""
import asyncio
import json
import os
import ssl
import time
from pathlib import Path

import certifi
import httpx
from eth_account import Account
from eth_account.messages import encode_defunct
from x402 import x402Client
from x402.http.clients import x402HttpxClient
from x402.mechanisms.evm.exact.register import register_exact_evm_client
from x402.mechanisms.evm.signers import EthAccountSigner
from x402.schemas.hooks import AbortResult

from . import engine  # loads .env

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://api.flashpoint.ai"
SPEND_LOG = ROOT / "results" / "flashpoint_spend.jsonl"
BUDGET = float(os.environ.get("FLASHPOINT_BUDGET_USD", "8"))
SSL = ssl.create_default_context(cafile=certifi.where())
_IN_FLIGHT = {}  # id(client) -> USD signed but not yet settled, shared by every client in this process


def spent_so_far():
    if not SPEND_LOG.exists():
        return 0.0
    return sum(json.loads(l)["usd"] for l in SPEND_LOG.read_text().splitlines() if l.strip())


class FlashpointMCP:
    def __init__(self):
        self.acct = Account.from_key(os.environ["FLASHPOINT_WALLET_KEY"])
        self.jwt = None
        self.jwt_exp = 0
        self.session_id = None
        self._id = 0
        self._current_tool = None
        self._max_usd = 1.0
        self._pending = None
        pay = x402Client()
        register_exact_evm_client(pay, EthAccountSigner(self.acct), networks="eip155:8453")
        pay.set_spend_controls({"max_amount_per_payment": "$1.00"})
        pay.on_before_payment_creation(self._before_pay)
        pay.on_after_payment_creation(self._after_pay)
        self.http = x402HttpxClient(pay, timeout=httpx.Timeout(900.0, connect=30.0), verify=SSL)

    # ---- spend guard
    @staticmethod
    def _usd(ctx):
        return int(ctx.selected_requirements.amount) / 1e6  # USDC has 6 decimals

    def _before_pay(self, ctx):
        usd = self._usd(ctx)
        if usd > self._max_usd:
            return AbortResult(reason="price", message=f"{self._current_tool} asked ${usd:.2f}, ceiling ${self._max_usd:.2f}")
        in_flight = sum(_IN_FLIGHT.values())
        if spent_so_far() + in_flight + usd > BUDGET:
            return AbortResult(reason="budget", message=f"Flashpoint budget ${BUDGET:.2f} would be exceeded "
                                                        f"(${in_flight:.2f} already in flight)")
        _IN_FLIGHT[id(self)] = usd  # reserve before signing
        return None

    def _after_pay(self, ctx):
        # Signed, not yet charged: Flashpoint settles only if the tool call succeeds.
        self._pending = {"tool": self._current_tool, "usd": self._usd(ctx), "network": ctx.selected_requirements.network}

    def _commit_payment(self):
        if self._pending:
            SPEND_LOG.parent.mkdir(exist_ok=True)
            with SPEND_LOG.open("a") as f:
                f.write(json.dumps({"t": time.strftime("%Y-%m-%d %H:%M:%S"), **self._pending}) + "\n")
        self._pending = None
        _IN_FLIGHT.pop(id(self), None)  # now in the log (or never charged): release the reservation

    # ---- auth
    async def _auth(self):
        if self.jwt and time.time() < self.jwt_exp - 120:
            return
        async with httpx.AsyncClient(verify=SSL, timeout=30) as h:
            ch = (await h.post(f"{BASE}/auth/wallet/challenge", json={"address": self.acct.address})).raise_for_status().json()
            sig = self.acct.sign_message(encode_defunct(text=ch["message_to_sign"])).signature.hex()
            sig = sig if sig.startswith("0x") else "0x" + sig
            tok = (await h.post(f"{BASE}/auth/wallet/token",
                                json={"address": self.acct.address, "nonce": ch["nonce"], "signature": sig})).raise_for_status().json()
        self.jwt, self.jwt_exp, self.session_id = tok["token"], float(tok.get("expires_at") or time.time() + 3600), None

    # ---- JSON-RPC over Streamable HTTP
    async def _rpc(self, method, params=None, notify=False):
        await self._auth()
        headers = {"Authorization": f"Bearer {self.jwt}", "Accept": "application/json, text/event-stream",
                   "Content-Type": "application/json", "MCP-Protocol-Version": "2025-06-18"}
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id
        msg = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        if not notify:
            self._id += 1
            msg["id"] = self._id
        async with self.http.stream("POST", f"{BASE}/mcp", json=msg, headers=headers) as r:
            if sid := r.headers.get("mcp-session-id"):
                self.session_id = sid
            if notify:
                return None
            if r.status_code >= 400:
                body = (await r.aread()).decode()[:800]
                raise RuntimeError(f"Flashpoint {method} HTTP {r.status_code}: {body}")
            if r.headers.get("content-type", "").startswith("text/event-stream"):
                async for line in r.aiter_lines():
                    if line.startswith("data:"):
                        data = json.loads(line[5:].strip() or "{}")
                        if data.get("id") == msg["id"]:
                            return self._unwrap(data)
                raise RuntimeError("stream ended without a response")
            return self._unwrap(json.loads(await r.aread()))

    @staticmethod
    def _unwrap(data):
        if "error" in data:
            raise RuntimeError(f"Flashpoint error: {data['error']}")
        return data["result"]

    async def connect(self):
        await self._rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                       "clientInfo": {"name": "town-twins", "version": "0.1"}})
        await self._rpc("notifications/initialized", notify=True)

    async def call(self, tool, args, max_usd=1.0):
        """Call a tool. Refuses to pay more than max_usd for this call."""
        if not self.session_id:
            await self.connect()
        self._current_tool, self._max_usd, self._pending = tool, max_usd, None
        try:
            res = await self._rpc("tools/call", {"name": tool, "arguments": args})
            if res.get("isError"):
                self._pending = None  # tool error -> Flashpoint does not settle
                raise RuntimeError(f"{tool} failed: {self.text(res)[:800]}")
            self._commit_payment()
            return res
        finally:
            _IN_FLIGHT.pop(id(self), None)

    @staticmethod
    def text(res):
        if res.get("structuredContent"):
            return json.dumps(res["structuredContent"])
        return "\n".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")

    @staticmethod
    def data(res):
        if res.get("structuredContent"):
            sc = res["structuredContent"]
            return sc.get("result", sc) if isinstance(sc, dict) else sc
        t = FlashpointMCP.text(res)
        try:
            return json.loads(t)
        except Exception:
            return {"text": t}

    async def aclose(self):
        await self.http.aclose()


def run(coro):
    return asyncio.run(coro)
