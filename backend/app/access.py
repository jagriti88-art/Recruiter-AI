from fastapi import HTTPException
from sqlalchemy import select


def scoped(db, model, user, id):
    item = db.scalar(select(model).where(model.id == id, model.org_id == user.org_id))
    if item is None:
        raise HTTPException(404, "Record not found")
    return item


def rows(db, model, user):
    return list(db.scalars(select(model).where(model.org_id == user.org_id)))
