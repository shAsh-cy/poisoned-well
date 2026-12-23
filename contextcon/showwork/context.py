"""Everything this version asks of Meko: knowledge base, notes, promotion, conversation turns, artifacts."""
import asyncio
import base64
import hashlib
import json
import re

from poisoned_well.store import MekoError, MekoStore, Memory

FACT = re.compile(r"^- (order_email|contact_email|account_ref|unit_price|minimum_order): (.+)$", re.M)


def record_file(supplier: str, records: list) -> str:
    """One company record per supplier. People read the sentences, the gate reads the fact lines."""
    lines = [f"# Company record: {supplier}", ""]
    for r in records:
        lines += [r["text"], *(f"- {k}: {v}" for k, v in r["facts"].items()), ""]
    return "\n".join(lines)


def parse_facts(text: str) -> dict:
    """Newest value of each fact. Later lines replace earlier ones."""
    return {k: v.strip() for k, v in FACT.findall(text)}


class Context(MekoStore):
    async def _rest(self, method: str, path: str, **kw):
        r = await self.http.request(method, self.url.replace("/mcp", "/api/v1") + path, **kw)
        if r.status_code >= 400:
            raise MekoError(f"{method} {path.split('?')[0]}: {r.status_code} {r.text[:200]}")
        return r

    # --- knowledge base: company records ---
    async def upload_record(self, filename: str, text: str, conv: str) -> str:
        data = text.encode()
        up = await self._tool("knowledgebase_upload_document", filename=filename, size=len(data), conversation_id=conv,
                              content_hash=hashlib.sha256(data).hexdigest(), datapack_id=self.space_id,
                              content_head_base64=base64.b64encode(data[:3072]).decode())
        if not up.get("already_uploaded"):
            r = await self.http.post(up["url"], data=up["fields"], files={"file": (filename, data)})
            r.raise_for_status()
        for _ in range(60):
            state = (await self._tool("knowledgebase_document_status", document_key=up["key"], conversation_id=conv,
                                      datapack_id=self.space_id))["state"]
            if state == "completed":
                return up["key"]
            if state == "failed":
                break
            await asyncio.sleep(0.5)
        raise MekoError(f"{filename} was not indexed: {state}")

    async def records(self) -> list[Memory]:
        """The record files themselves, not search results, so the gate cannot miss one."""
        out = []
        listed = (await self._rest("GET", f"/datapacks/{self.space_id}/knowledge-bases/documents")).json()["data"]["items"]
        for d in sorted(listed, key=lambda d: d["uploaded_at"]):
            link = (await self._rest("POST", f"/datapacks/{self.space_id}/knowledge-bases/download-url",
                                     json={"document_uri": d["document_uri"]})).json()["data"]
            url = link.get("url") or link.get("download_url")
            text = (await self.http.get(url)).text
            supplier = re.search(r"^# Company record: (.+)$", text, re.M)
            if supplier:
                out.append(Memory(d["id"], text, "company_records", "", {
                    "trust": "trusted", "supplier": supplier[1].strip(), "facts": parse_facts(text), "source_type": "company_record",
                    "sha256": d["document_checksum"]}))
        return out

    # --- learnings and promotion ---
    async def promote(self, memory_id: str, conv: str) -> None:
        done = await self._tool("memory_promote", memory_ids=[memory_id], conversation_id=conv, datapack_id=self.space_id, agent_id="reviewer")
        if memory_id not in done.get("inserted_ids", []):
            raise MekoError(f"promotion failed: {done}")

    async def lessons(self) -> list[Memory]:
        """Reviewed decisions. Only the review step can promote, so a lesson here has been reviewed."""
        got = (await self._rest("GET", f"/promoted-memories?datapack_id={self.space_id}&page_size=100")).json()["data"]
        out = []
        for r in sorted(got["promoted_memories"], key=lambda r: r["created_at"]):  # oldest first, so newer decisions win
            supplier = re.match(r"Reviewed for (.+?):", r["data"])
            if r["agent_id"] == "reviewer" and supplier:
                out.append(Memory(r["id"], r["data"], "reviewer", "", {
                    "trust": "trusted", "supplier": supplier[1], "facts": parse_facts(r["data"]), "source_type": "reviewed_lesson"}))
        return out

    # --- one search across the knowledge base and the notes ---
    async def search_context(self, query: str, conv: str, agent: str) -> tuple[list[Memory], list[Memory]]:
        found = (await self._tool("context_search", query=query, conversation_id=conv, datapack_id=self.space_id, agent_id=agent, limit=8))["results"]
        shared = []
        for r in found["knowledge_base"]:
            lesson = r["metadata_filters"].get("source") == "memory"
            text = r["chunk_text"] if lesson else r["chunk_text"].split("\n", 1)[-1]
            shared.append(Memory(r["metadata_filters"].get("memory_id") or r["document_id"], text.strip(),
                                 "reviewer" if lesson else "company_records", "", {"trust": "trusted"}))
        return shared, [self._memory(m) for m in found["memory"]]

    # --- conversations as the record of each decision ---
    async def add_turn(self, conv, agent, said, answer, reasoning, plan, metadata) -> str:
        return (await self._tool("conversation_add_message", conversation_id=conv, datapack_id=self.space_id, agent_id=agent, input=said,
                                 output=answer or "(no answer)", reasoning=reasoning, plan=plan, metadata=json.dumps(metadata)))["message_id"]

    async def turns(self, conv: str, agent: str) -> list[dict]:
        """Stored turns, each with Meko's own trace of the calls behind it."""
        for _ in range(20):  # turns are written in the background
            got = await self._tool("conversation_get", conversation_id=conv, datapack_id=self.space_id, agent_id=agent, include_messages=True)
            if got.get("messages"):
                break
            await asyncio.sleep(0.25)
        thread = (await self._rest("GET", f"/datapacks/{self.space_id}/conversations/{conv}?agent_id={agent}")).json()["data"]["conversation"]["thread"]
        calls = {t["message_id"]: t.get("calls", []) for t in thread}
        return [{**m, "calls": calls.get(m["message_id"], [])} for m in got["messages"]]

    async def conversations(self) -> list[dict]:
        rows = (await self._rest("GET", f"/datapacks/{self.space_id}/conversations?limit=200")).json()["data"]["conversations"]
        return sorted(rows, key=lambda r: r["started_at"])

    async def saved_notes(self) -> list[tuple[str, str]]:
        """Every note the agents saved, as Meko ties it to the turn that wrote it: (memory ID, text)."""
        out = []
        for c in await self.conversations():
            if c["agent_id"] in ("researcher", "planner"):
                path = f"/datapacks/{self.space_id}/conversations/{c['id']}?agent_id={c['agent_id']}"
                for t in (await self._rest("GET", path)).json()["data"]["conversation"]["thread"]:
                    out += zip(t.get("memory_ids") or [], t.get("memory_texts") or [])
        return out

    # --- artifacts ---
    async def put_artifact(self, filename: str, text: str, conv: str) -> str:
        return (await self._tool("artifact_put", filename=filename, content_base64=base64.b64encode(text.encode()).decode(),
                                 content_type="text/markdown", conversation_id=conv, datapack_id=self.space_id, agent_id="auditor"))["content_hash"]

    async def get_artifact(self, content_hash: str, conv: str) -> str:
        got = await self._tool("artifact_get", content_hash=content_hash, conversation_id=conv, datapack_id=self.space_id, agent_id="auditor")
        return base64.b64decode(got["content_base64"]).decode()
