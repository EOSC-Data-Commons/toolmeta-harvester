from __future__ import annotations

import argparse
import logging

from dotenv import load_dotenv

load_dotenv()

from sqlalchemy import select, func
from sqlalchemy.orm import Session, load_only
from sqlalchemy.orm.attributes import flag_modified

from toolmeta_harvester.db.engine import engine
from toolmeta_harvester.db.models import ToolMetadata


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BATCH_SIZE = 1000


def tools_with_null_name_inputs_stmt():
    return select(ToolMetadata).where(
        ToolMetadata.inputs.path_exists("$[*] ? (@.name == null)")
    )


def list_tools_with_null_name_inputs():
    """List tool IDs with at least one input with a null name."""

    with Session(engine, expire_on_commit=False) as session:
        stmt = tools_with_null_name_inputs_stmt().with_only_columns(
            ToolMetadata.id, ToolMetadata.title, ToolMetadata.source_url
        )

        tools = session.execute(stmt).all()

        for tool_id, title, source_url in tools:
            logger.info("%s: %s %s", tool_id, title, source_url)

        logger.info("Found %d tools with null input names", len(tools))

        return [tool_id for tool_id, _, _ in tools]


def fix_tools_with_null_name_inputs(dry_run: bool = False):
    """Set input name to id where name is null."""

    updated_tools = 0
    updated_inputs = 0

    with Session(engine, expire_on_commit=False) as session:
        # stmt = tools_with_null_name_inputs_stmt().execution_options(
        #     yield_per=BATCH_SIZE,
        # )
        stmt = (
            tools_with_null_name_inputs_stmt()
            .options(
                load_only(
                    ToolMetadata.id,
                    ToolMetadata.title,
                    ToolMetadata.inputs,
                )
            )
            .execution_options(yield_per=BATCH_SIZE)
        )

        for tool in session.scalars(stmt):
            changed = False

            for item in tool.inputs or []:
                if (
                    isinstance(item, dict)
                    and item.get("name") is None
                    and item.get("id")
                ):
                    logger.debug(
                        "Tool %s: setting input name to %s",
                        tool.id,
                        item["id"],
                    )

                    item["name"] = item["id"]

                    changed = True
                    updated_inputs += 1

            if changed:
                updated_tools += 1

                # Notify SQLAlchemy of changes inside the JSONB field.
                flag_modified(tool, "inputs")

                if updated_tools % BATCH_SIZE == 0:
                    if not dry_run:
                        session.flush()

                    logger.info(
                        "Processed %d tools and %d inputs",
                        updated_tools,
                        updated_inputs,
                    )

        if dry_run:
            session.rollback()
        else:
            session.commit()

    logger.info(
        "%s: %d tools, %d inputs",
        "Would update" if dry_run else "Updated",
        updated_tools,
        updated_inputs,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Find and fix null tool input names")

    parser.add_argument("--list", action="store_true")
    parser.add_argument("--fix", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--verbose", action="store_true")

    args = parser.parse_args()

    if args.verbose:
        logger.setLevel(logging.DEBUG)

    if args.list:
        list_tools_with_null_name_inputs()

    if args.fix:
        fix_tools_with_null_name_inputs(dry_run=args.dry_run)

    if not args.list and not args.fix:
        parser.print_help()


if __name__ == "__main__":
    main()
