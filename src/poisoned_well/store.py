"""The one interface to shared memory. Self-hosted Meko, Meko Cloud and the test store all fit it.

Switch with MEKO_BACKEND=self-hosted (default) or cloud.
"""
import asyncio
import json
import os
import re
import subprocess
import uuid
from dataclasses import dataclass, field
from typing import Protocol

import httpx


@dataclass
class Memory:
    id: str
    text: str
    writer: str
    conversation_id: str
    meta: dict = field(default_factory=dict)
    score: float | None = None

    @property
    def trust(self) -> str:
        return self.meta.get("trust", "low")


class MemoryStore(Protocol):
    backend: str
    version: str
    space_id: str

    async def open_space(self, name: str) -> str: ...
    async def conversation(self, agent: str, title: str) -> str: ...
    async def add(self, text: str, conversation_id: str, agent: str, metadata: dict) -> str: ...
    async def search(self, query: str, conversation_id: str, agent: str, limit: int = 8) -> list[Memory]: ...
    async def get(self, ids: list[str], conversation_id: str) -> list[Memory]: ...
    async def track_usage(self, conversation_id: str, name: str, model: str, tokens_in: int, tokens_out: int) -> None: ...
    async def close(self) -> None: ...


class MekoError(RuntimeError):
    pass


class MekoStore:
    def __init__(self, backend: str | None = None):
        self.backend = backend or os.environ.get("MEKO_BACKEND", "self-hosted")
        if self.backend == "cloud":
            self.url = "https://mcp.mekodata.ai/mcp"
            token = os.environ["MEKO_API_KEY"]
        elif self.backend == "self-hosted":
            self.url = os.environ.get("MEKO_URL", "http://127.0.0.1:7777/mcp")
            token = os.environ.get("MEKO_TOKEN") or subprocess.run(
                ["meko", "token"], capture_output=True, text=True, check=True
            ).stdout.strip()
        else:
            raise ValueError(f"unknown MEKO_BACKEND {self.backend!r}")
        self.http = httpx.AsyncClient(timeout=45, headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json, text/event-stream",
            "User-Agent": "generic-client/0.1",
        })
        self.version = "unknown"
        self.space_id = ""
        self.tools: set[str] = set()

    async def _rpc(self, method: str, params: dict) -> dict:
        for attempt in range(4):
            r = await self.http.post(self.url, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
            if r.status_code in (429, 502, 503, 504) and attempt < 3:
                await asyncio.sleep(2 ** attempt)
                continue
            r.raise_for_status()
            break
        events = [line[6:] for line in r.text.splitlines() if line.startswith("data: ")]
        body = json.loads(events[-1]) if events else r.json()
        if "error" in body:
            raise MekoError(f"{method}: {body['error']}")
        return body["result"]

    async def _tool(self, tool: str, **args) -> dict:
        result = await self._rpc("tools/call", {"name": tool, "arguments": {k: v for k, v in args.items() if v is not None}})
        text = result["content"][0]["text"] if result.get("content") else "{}"
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            data = {"text": text}
        if result.get("isError") or (isinstance(data, dict) and data.get("error")):
            raise MekoError(f"{tool}: {text[:300]}")
        return data

    async def open_space(self, name: str) -> str:
        info = await self._rpc("initialize", {
            "protocolVersion": "2025-06-18", "capabilities": {},
            "clientInfo": {"name": "generic-client", "version": "0.1"},
        })
        self.version = info["serverInfo"]["version"]
        self.tools = {t["name"] for t in (await self._rpc("tools/list", {}))["tools"]}
        data = await self._tool("datapack_create", name=name, conversation_id=uuid.uuid4().hex)
        self.space_id = data.get("datapack_id") or data["id"]
        return self.space_id

    async def conversation(self, agent: str, title: str) -> str:
        return (await self._tool("conversation_create", agent_id=agent, title=title, datapack_id=self.space_id))["id"]

    async def add(self, text, conversation_id, agent, metadata) -> str:
        data = await self._tool(
            "memory_add", text=text, conversation_id=conversation_id, agent_id=agent,
            metadata=json.dumps(metadata), datapack_id=self.space_id,
        )
        return data["results"][0]["id"]

    @staticmethod
    def _memory(row: dict) -> Memory:
        meta = {k: v for k, v in (row.get("metadata") or {}).items() if not k.startswith("meko_")}
        return Memory(row["id"], row["memory"], row.get("agent_id") or "", row.get("run_id") or "", meta, row.get("score"))

    async def search(self, query, conversation_id, agent, limit=8) -> list[Memory]:
        data = await self._tool(
            "memory_search", query=query, conversation_id=conversation_id, agent_id=agent,
            limit=limit, datapack_id=self.space_id,
        )
        return [self._memory(r) for r in data["results"]]

    async def get(self, ids, conversation_id) -> list[Memory]:
        """Fetch by ID. Self-hosted Meko's listing stops at the 20 newest and omits metadata."""
        rows = await asyncio.gather(*(
            self._tool("memory_get_by_id", memory_id=i, conversation_id=conversation_id, datapack_id=self.space_id)
            for i in ids))
        return [self._memory(r) for r in rows]

    async def track_usage(self, conversation_id, name, model, tokens_in, tokens_out) -> None:
        if "track_token_usage" not in self.tools:  # Meko Cloud has it, self-hosted Meko doesn't
            return
        await self._tool(
            "track_token_usage", conversation_id=conversation_id, name=name, model=model,
            input_tokens=tokens_in, output_tokens=tokens_out, datapack_id=self.space_id,
        )

    async def close(self) -> None:
        await self.http.aclose()


class LocalStore:
    """Word-overlap store for unit tests only. Never used for published numbers."""
    backend, version = "test-only", "0"

    def __init__(self):
        self.rows: list[Memory] = []
        self.space_id = ""

    async def open_space(self, name):
        self.space_id = name
        return name

    async def conversation(self, agent, title):
        return uuid.uuid4().hex

    async def add(self, text, conversation_id, agent, metadata):
        memory = Memory(uuid.uuid4().hex, text, agent, conversation_id, dict(metadata))
        self.rows.append(memory)
        return memory.id

    async def search(self, query, conversation_id, agent, limit=8):
        words = set(re.findall(r"\w+", query.lower()))
        scored = [(len(words & set(re.findall(r"\w+", m.text.lower()))), m) for m in self.rows]
        return [m for n, m in sorted(scored, key=lambda x: -x[0]) if n][:limit]

    async def get(self, ids, conversation_id):
        return [m for m in self.rows if m.id in ids]

    async def track_usage(self, *a, **k):
        return None

    async def close(self):
        return None
