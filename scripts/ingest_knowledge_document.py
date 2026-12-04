
import argparse
import json
from uuid import UUID

from app.database.session import SessionLocal
from app.services.knowledge.knowledge_service import (
    ingest_and_store_document,
)


def main():
    parser = argparse.ArgumentParser(
        description="Ingest a client knowledge document into SQL Server"
    )

    parser.add_argument("--file", required=True)
    parser.add_argument("--client-id", required=True)

    args = parser.parse_args()

    try:
        client_id = str(UUID(args.client_id))
    except ValueError:
        parser.error("--client-id must be a valid UUID")

    db = SessionLocal()

    try:
        result = ingest_and_store_document(
            db=db,
            file_path=args.file,
            client_id=client_id,
        )

        print(json.dumps(result, indent=4))

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
