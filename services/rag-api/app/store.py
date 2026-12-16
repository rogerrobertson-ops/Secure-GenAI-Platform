"""pgvector-backed storage for document chunks and per-team token usage."""
from dataclasses import dataclass
from datetime import date

from psycopg_pool import AsyncConnectionPool

from .chunking import Chunk


@dataclass
class Retrieved:
    doc_path: str
    doc_title: str
    section: str
    content: str
    score: float


def _vector(values: list[float]) -> str:
    return "[" + ",".join(f"{v:.7f}" for v in values) + "]"


class Store:
    def __init__(self, database_url: str, embed_dim: int):
        self.embed_dim = embed_dim
        self.pool = AsyncConnectionPool(database_url, min_size=1, max_size=10, open=False)

    async def open(self) -> None:
        await self.pool.open(wait=True, timeout=60)

    async def close(self) -> None:
        await self.pool.close()

    async def init_schema(self) -> None:
        async with self.pool.connection() as conn:
            await conn.execute(
                f"""
                CREATE TABLE IF NOT EXISTS chunks (
                    id           BIGSERIAL PRIMARY KEY,
                    doc_path     TEXT NOT NULL,
                    doc_title    TEXT NOT NULL,
                    section      TEXT NOT NULL,
                    content      TEXT NOT NULL,
                    content_hash TEXT NOT NULL UNIQUE,
                    embedding    vector({self.embed_dim}) NOT NULL,
                    ingested_at  TIMESTAMPTZ NOT NULL DEFAULT now()
                )"""
            )
            await conn.execute(
                "CREATE INDEX IF NOT EXISTS chunks_embedding_hnsw ON chunks USING hnsw (embedding vector_cosine_ops)"
            )
            await conn.execute(
                """
                CREATE TABLE IF NOT EXISTS token_usage (
                    team          TEXT NOT NULL,
                    day           DATE NOT NULL,
                    input_tokens  BIGINT NOT NULL DEFAULT 0,
                    output_tokens BIGINT NOT NULL DEFAULT 0,
                    PRIMARY KEY (team, day)
                )"""
            )

    async def existing_hashes(self) -> set[str]:
        async with self.pool.connection() as conn:
            rows = await (await conn.execute("SELECT content_hash FROM chunks")).fetchall()
        return {r[0] for r in rows}

    async def add_chunks(self, chunks: list[Chunk], embeddings: list[list[float]]) -> None:
        async with self.pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.executemany(
                    """INSERT INTO chunks (doc_path, doc_title, section, content, content_hash, embedding)
                       VALUES (%s, %s, %s, %s, %s, %s::vector) ON CONFLICT (content_hash) DO NOTHING""",
                    [
                        (c.doc_path, c.doc_title, c.section, c.content, c.content_hash, _vector(e))
                        for c, e in zip(chunks, embeddings, strict=True)
                    ],
                )

    async def remove_except(self, keep_hashes: set[str]) -> int:
        async with self.pool.connection() as conn:
            cur = await conn.execute("DELETE FROM chunks WHERE NOT (content_hash = ANY(%s))", (list(keep_hashes),))
            return cur.rowcount

    async def count_chunks(self) -> int:
        async with self.pool.connection() as conn:
            row = await (await conn.execute("SELECT count(*) FROM chunks")).fetchone()
        return int(row[0])

    async def search(self, embedding: list[float], top_k: int) -> list[Retrieved]:
        vec = _vector(embedding)
        async with self.pool.connection() as conn:
            rows = await (
                await conn.execute(
                    """SELECT doc_path, doc_title, section, content, 1 - (embedding <=> %s::vector) AS score
                       FROM chunks ORDER BY embedding <=> %s::vector LIMIT %s""",
                    (vec, vec, top_k),
                )
            ).fetchall()
        return [Retrieved(*row[:4], score=float(row[4])) for row in rows]

    async def tokens_used_today(self, team: str) -> int:
        async with self.pool.connection() as conn:
            row = await (
                await conn.execute(
                    "SELECT input_tokens + output_tokens FROM token_usage WHERE team = %s AND day = %s",
                    (team, date.today()),
                )
            ).fetchone()
        return int(row[0]) if row else 0

    async def record_usage(self, team: str, input_tokens: int, output_tokens: int) -> None:
        async with self.pool.connection() as conn:
            await conn.execute(
                """INSERT INTO token_usage (team, day, input_tokens, output_tokens) VALUES (%s, %s, %s, %s)
                   ON CONFLICT (team, day) DO UPDATE SET
                     input_tokens = token_usage.input_tokens + EXCLUDED.input_tokens,
                     output_tokens = token_usage.output_tokens + EXCLUDED.output_tokens""",
                (team, date.today(), input_tokens, output_tokens),
            )

    async def ping(self) -> None:
        async with self.pool.connection() as conn:
            await conn.execute("SELECT 1")
