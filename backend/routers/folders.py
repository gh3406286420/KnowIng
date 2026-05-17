from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from models import Folder
from schemas import FolderCreate, FolderUpdate, FolderOut

router = APIRouter(prefix="/api/folders", tags=["folders"])


def _folder_to_out(f: Folder, db: Session) -> FolderOut:
    q_count = len(f.questions) if hasattr(f, 'questions') and f.questions else 0
    children = []
    if f.children is not None:
        for c in f.children:
            children.append(_folder_to_out(c, db))
    return FolderOut(
        id=f.id, name=f.name, parent_id=f.parent_id,
        folder_type=f.folder_type, created_at=f.created_at,
        question_count=q_count, children=children
    )


@router.get("", response_model=List[FolderOut])
def list_folders(parent_id: int = None, db: Session = Depends(get_db)):
    q = db.query(Folder)
    if parent_id is None:
        q = q.filter(Folder.parent_id.is_(None))
    else:
        q = q.filter(Folder.parent_id == parent_id)
    return [_folder_to_out(f, db) for f in q.all()]


@router.get("/all", response_model=List[FolderOut])
def list_all_folders(db: Session = Depends(get_db)):
    return [_folder_to_out(f, db) for f in db.query(Folder).filter(Folder.parent_id.is_(None)).all()]


@router.get("/{folder_id}", response_model=FolderOut)
def get_folder(folder_id: int, db: Session = Depends(get_db)):
    f = db.query(Folder).filter(Folder.id == folder_id).first()
    if not f:
        raise HTTPException(404, "Folder not found")
    return _folder_to_out(f, db)


@router.post("", response_model=FolderOut)
def create_folder(data: FolderCreate, db: Session = Depends(get_db)):
    if data.parent_id:
        parent = db.query(Folder).filter(Folder.id == data.parent_id).first()
        if not parent:
            raise HTTPException(404, "Parent folder not found")
    f = Folder(name=data.name, parent_id=data.parent_id, folder_type=data.folder_type)
    db.add(f)
    db.commit()
    db.refresh(f)
    return _folder_to_out(f, db)


@router.put("/{folder_id}", response_model=FolderOut)
def update_folder(folder_id: int, data: FolderUpdate, db: Session = Depends(get_db)):
    f = db.query(Folder).filter(Folder.id == folder_id).first()
    if not f:
        raise HTTPException(404, "Folder not found")
    if data.name is not None:
        f.name = data.name
    db.commit()
    db.refresh(f)
    return _folder_to_out(f, db)


@router.delete("/{folder_id}")
def delete_folder(folder_id: int, db: Session = Depends(get_db)):
    f = db.query(Folder).filter(Folder.id == folder_id).first()
    if not f:
        raise HTTPException(404, "Folder not found")
    db.delete(f)
    db.commit()
    return {"ok": True}