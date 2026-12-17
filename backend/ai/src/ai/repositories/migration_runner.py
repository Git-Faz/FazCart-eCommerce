from importlib.resources import files

from ai.core.database import Database


async def apply_migrations(database: Database) -> None:
    migration_dir = files("ai.repositories").joinpath("migrations")
    async with database.transaction() as connection:
        await connection.execute("SET search_path TO public, extensions, ai")
        await connection.execute("CREATE SCHEMA IF NOT EXISTS ai")
        await connection.execute(
            """CREATE TABLE IF NOT EXISTS ai.schema_migrations (
                   version TEXT PRIMARY KEY,
                   applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
               )"""
        )
        for migration_path in sorted(migration_dir.glob("*.sql")):
            version = migration_path.name.removesuffix(".sql")
            cursor = await connection.execute(
                "SELECT 1 FROM ai.schema_migrations WHERE version = %s",
                (version,),
            )
            if await cursor.fetchone():
                continue
            await connection.execute(migration_path.read_text(), prepare=False)
            await connection.execute(
                "INSERT INTO ai.schema_migrations (version) VALUES (%s)",
                (version,),
            )
