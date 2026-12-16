"""Loads the knowledge base into the vector store. Idempotent: unchanged chunks are skipped,
chunks that no longer exist in the documents are removed.

    python -m app.ingest
"""
import asyncio
import logging
import sys

from .chunking import load_knowledge
from .config import Settings
from .model_client import ModelClient
from .store import Store

log = logging.getLogger("ingest")


async def run(settings: Settings) -> int:
    chunks = load_knowledge(settings.knowledge_dir)
    if not chunks:
        log.error("no markdown documents found in %s", settings.knowledge_dir)
        return 1

    store = Store(settings.database_url, settings.embed_dim)
    model = ModelClient(settings.model_api_url, settings.chat_model, settings.embed_model, settings.request_timeout_s)
    await store.open()
    try:
        await store.init_schema()
        existing = await store.existing_hashes()
        new = [c for c in chunks if c.content_hash not in existing]
        for i in range(0, len(new), 16):
            batch = new[i : i + 16]
            embeddings = await model.embed([f"{c.doc_title} - {c.section}\n\n{c.content}" for c in batch])
            await store.add_chunks(batch, embeddings)
        removed = await store.remove_except({c.content_hash for c in chunks})
        total = await store.count_chunks()
        log.info("documents=%d chunks=%d added=%d removed=%d total=%d",
                 len({c.doc_path for c in chunks}), len(chunks), len(new), removed, total)
    finally:
        await model.close()
        await store.close()
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    sys.exit(asyncio.run(run(Settings())))
