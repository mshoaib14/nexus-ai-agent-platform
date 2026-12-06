from collections.abc import Sequence

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.schemas.common import PageParams


def paginate[RowT](db: Session, statement: Select[RowT], page: PageParams) -> tuple[Sequence[RowT], int]:
    """Run `statement` for one page and count all matching rows."""
    total = db.scalar(select(func.count()).select_from(statement.order_by(None).subquery())) or 0
    rows = db.scalars(statement.limit(page.limit).offset(page.offset)).all()
    return rows, total
