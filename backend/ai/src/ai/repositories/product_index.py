from collections.abc import Sequence

from ai.core.database import Database
from ai.schemas.products import Product
from ai.services.retrieval_mode import RetrievalMode


def vector_literal(values: Sequence[float]) -> str:
    return "[" + ",".join(str(float(value)) for value in values) + "]"


class ProductIndexRepository:
    def __init__(self, database: Database) -> None:
        self._database = database

    async def catalogue(self, max_products: int) -> list[Product]:
        async with self._database.transaction() as connection:
            cursor = await connection.execute(
                """SELECT p.id, p.name, p.price, p.description,
                          COALESCE(
                              array_agg(DISTINCT pc.category ORDER BY pc.category)
                                  FILTER (WHERE pc.category IS NOT NULL),
                              ARRAY[]::varchar[]
                          ) AS categories,
                          p.stock, p.image_url
                   FROM public.products AS p
                   LEFT JOIN public.product_categories AS pc ON pc.product_id = p.id
                   GROUP BY p.id
                   ORDER BY p.id
                   LIMIT %s""",
                (max_products + 1,),
            )
            rows = await cursor.fetchall()
        products = [
            Product(
                id=row[0],
                name=row[1],
                price=row[2],
                description=row[3],
                categories=list(row[4]),
                stock=row[5],
                image_url=row[6],
            )
            for row in rows
        ]
        if len(products) > max_products:
            raise ValueError("Core catalogue exceeds the configured sync limit")
        return products

    async def existing_hashes(self) -> dict[int, str]:
        async with self._database.transaction() as connection:
            cursor = await connection.execute(
                "SELECT product_id, content_hash FROM ai.product_index"
            )
            rows = await cursor.fetchall()
        return {row[0]: row[1] for row in rows}

    async def upsert(self, rows: list[tuple[int, str, str, str]]) -> None:
        if not rows:
            return
        async with self._database.transaction() as connection:
            cursor = connection.cursor()
            await cursor.executemany(
                """INSERT INTO ai.product_index
                       (product_id, source_text, embedding, content_hash, indexed_at)
                   VALUES (%s, %s, %s::vector, %s, now())
                   ON CONFLICT (product_id) DO UPDATE SET
                       source_text = EXCLUDED.source_text,
                       embedding = EXCLUDED.embedding,
                       content_hash = EXCLUDED.content_hash,
                       indexed_at = now()""",
                [
                    (product_id, source_text, vector, digest)
                    for product_id, source_text, vector, digest in rows
                ],
            )

    async def remove_missing(self, product_ids: list[int]) -> int:
        async with self._database.transaction() as connection:
            cursor = await connection.execute(
                "DELETE FROM ai.product_index WHERE NOT (product_id = ANY(%s::bigint[]))",
                (product_ids,),
            )
            return cursor.rowcount

    async def retrieve(
        self,
        query: str,
        embedding: Sequence[float],
        limit: int,
        mode: RetrievalMode,
        similarity_cutoff: float,
    ) -> list[Product]:
        vector = vector_literal(embedding)
        exact_ids: list[int] = []
        async with self._database.transaction() as connection:
            if mode is RetrievalMode.HYBRID:
                numeric_id = int(query) if query.isdecimal() else None
                cursor = await connection.execute(
                    """SELECT p.id
                       FROM ai.product_index AS pi
                       JOIN public.products AS p ON p.id = pi.product_id
                       WHERE lower(p.name) LIKE '%%' || lower(%s) || '%%'
                          OR lower(%s) LIKE '%%' || lower(p.name) || '%%'
                          OR p.id = %s::bigint
                       ORDER BY CASE
                                    WHEN p.id = %s::bigint
                                      OR lower(p.name) = lower(%s) THEN 0
                                    ELSE 1
                                END,
                                p.id
                       LIMIT %s""",
                    (query, query, numeric_id, numeric_id, query, limit),
                )
                exact_ids = [row[0] for row in await cursor.fetchall()]
            cursor = await connection.execute(
                """SELECT product_id
                   FROM ai.product_index
                   WHERE 1 - (embedding <=> %s::vector) >= %s
                   ORDER BY embedding <=> %s::vector
                   LIMIT %s""",
                (vector, similarity_cutoff, vector, limit),
            )
            semantic_ids = [row[0] for row in await cursor.fetchall()]

        product_ids = list(dict.fromkeys([*exact_ids, *semantic_ids]))[:limit]
        return await self._hydrate(product_ids)

    async def _hydrate(self, product_ids: list[int]) -> list[Product]:
        if not product_ids:
            return []
        async with self._database.transaction() as connection:
            cursor = await connection.execute(
                """WITH ranked AS (
                       SELECT product_id, position
                       FROM unnest(%s::bigint[]) WITH ORDINALITY AS ids(product_id, position)
                   )
                   SELECT p.id, p.name, p.price, p.description,
                          COALESCE(
                              array_agg(DISTINCT pc.category ORDER BY pc.category)
                                  FILTER (WHERE pc.category IS NOT NULL),
                              ARRAY[]::varchar[]
                          ) AS categories,
                          p.stock, p.image_url
                   FROM ranked AS r
                   JOIN ai.product_index AS pi ON pi.product_id = r.product_id
                   JOIN public.products AS p ON p.id = pi.product_id
                   LEFT JOIN public.product_categories AS pc ON pc.product_id = p.id
                   GROUP BY r.position, p.id
                   ORDER BY r.position""",
                (product_ids,),
            )
            rows = await cursor.fetchall()
        return [
            Product(
                id=row[0],
                name=row[1],
                price=row[2],
                description=row[3],
                categories=list(row[4]),
                stock=row[5],
                image_url=row[6],
            )
            for row in rows
        ]
