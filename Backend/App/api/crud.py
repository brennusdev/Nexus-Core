import json
from typing import Any, Type

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from App.api.auth import get_current_user
from App.core.database import get_db
from App.models.user import User


def create_crud_router(model: Type[Any], create_schema: Type[Any], update_schema: Type[Any], output_schema: Type[Any], prefix: str, name: str) -> APIRouter:
    router = APIRouter(prefix=prefix, tags=[name])

    @router.get("", response_model=list[output_schema])
    def list_items(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
        return db.query(model).filter(model.user_id == user.id).order_by(model.id.desc()).all()

    @router.post("", response_model=output_schema, status_code=status.HTTP_201_CREATED)
    def create_item(payload: create_schema, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
        data = payload.model_dump()
        for key in ("labels", "depends_on", "shared_with"):
            if key in data and isinstance(data[key], (list, dict)):
                data[key] = json.dumps(data[key])
        item = model(user_id=user.id, **data)
        db.add(item)
        db.commit()
        db.refresh(item)
        return item

    @router.get("/{item_id}", response_model=output_schema)
    def get_item(item_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
        item = db.query(model).filter(model.id == item_id, model.user_id == user.id).first()
        if not item:
            raise HTTPException(status_code=404, detail=f"{name} not found")
        return item

    @router.patch("/{item_id}", response_model=output_schema)
    def update_item(item_id: int, payload: update_schema, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
        item = db.query(model).filter(model.id == item_id, model.user_id == user.id).first()
        if not item:
            raise HTTPException(status_code=404, detail=f"{name} not found")
        for key, value in payload.model_dump(exclude_unset=True).items():
            if key in ("labels", "depends_on", "shared_with") and isinstance(value, (list, dict)):
                value = json.dumps(value)
            setattr(item, key, value)
        db.commit()
        db.refresh(item)
        return item

    @router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_item(item_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
        item = db.query(model).filter(model.id == item_id, model.user_id == user.id).first()
        if not item:
            raise HTTPException(status_code=404, detail=f"{name} not found")
        db.delete(item)
        db.commit()

    return router
