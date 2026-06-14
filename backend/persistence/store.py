from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    insert,
)


class ReportStore:
    """Persists generated reports to a local Postgres database."""

    def __init__(self, database_url):
        self.__engine = create_engine(database_url, future=True)
        self.__metadata = MetaData()
        self.__table = Table(
            "reports",
            self.__metadata,
            Column("id", Integer, primary_key=True, autoincrement=True),
            Column("created_at", String(40)),
            Column("query", Text),
            Column("report", Text),
        )
        self.__metadata.create_all(self.__engine, checkfirst=True)

    def save(self, record):
        statement = insert(self.__table).values(
            created_at=datetime.now(timezone.utc).isoformat(),
            query=record["query"],
            report=record["report"],
        )
        with self.__engine.begin() as connection:
            connection.execute(statement)
        return True
