#!/usr/bin/env python3
"""One-time backfill: add metric measurements and quantity_map to all recipes."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from loguru import logger
from sqlmodel import Session

from db.connection import engine, create_db_and_tables
from services.quantity_service import backfill_all_recipes


async def main():
    force = "--skip-existing" not in sys.argv
    create_db_and_tables()
    with Session(engine) as db:
        logger.info(
            f"Starting quantity backfill ({'all recipes' if force else 'missing only'})..."
        )
        stats = await backfill_all_recipes(db, force=force)
        logger.info(
            f"Backfill complete: {stats['processed']} processed, "
            f"{stats['skipped']} skipped, {stats['failed']} failed, "
            f"{stats['total']} total"
        )


if __name__ == "__main__":
    asyncio.run(main())
