import json
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from models import Question, QuestionStatus, Folder
from schemas import QuestionCreate, QuestionUpdate, QuestionOut, QuestionBrief

router = APIRouter(prefix="/api/questions", tags=["questions"])


def _question_to_out(q: Question) -> QuestionOut:
    st = q.status
    return QuestionOut(
        id=q.id, folder_id=q.folder_id, question_type=q.question_type,
        question_text=q.question_text, options=q.options,
        answer=q.answer, explanation=q.explanation,
        created_at=q.created_at, updated_at=q.updated_at,
        collection_level=st.collection_level if st else 0,
        mastered=st.mastered if st else False,
        times_correct=st.times_correct if st else 0,
        times_wrong=st.times_wrong if st else 0,
    )


def _ensure_status(q: Question, db: Session) -> QuestionStatus:
    if not q.status:
        st = QuestionStatus(question_id=q.id)
        db.add(st)
        db.flush()
        return st
    return q.status


@router.get("/folder/{folder_id}", response_model=List[QuestionOut])
def list_questions(folder_id: int, db: Session = Depends(get_db)):
    folder = db.query(Folder).filter(Folder.id == folder_id).first()
    if not folder:
        raise HTTPException(404, "Folder not found")
    questions = db.query(Question).filter(Question.folder_id == folder_id).order_by(Question.order_index, Question.id).all()
    return [_question_to_out(q) for q in questions]


@router.get("/brief/{folder_id}", response_model=List[QuestionBrief])
def list_question_briefs(folder_id: int, db: Session = Depends(get_db)):
    questions = db.query(Question).filter(Question.folder_id == folder_id).order_by(Question.order_index, Question.id).all()
    result = []
    for i, q in enumerate(questions):
        st = q.status
        result.append(QuestionBrief(
            id=q.id, folder_id=q.folder_id, index=i + 1,
            collection_level=st.collection_level if st else 0,
            mastered=st.mastered if st else False,
        ))
    return result


@router.get("/{question_id}", response_model=QuestionOut)
def get_question(question_id: int, db: Session = Depends(get_db)):
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(404, "Question not found")
    return _question_to_out(q)


@router.post("", response_model=QuestionOut)
def create_question(data: QuestionCreate, db: Session = Depends(get_db)):
    folder = db.query(Folder).filter(Folder.id == data.folder_id).first()
    if not folder:
        raise HTTPException(404, "Folder not found")
    if data.options:
        try:
            json.loads(data.options)
        except json.JSONDecodeError:
            raise HTTPException(400, "Options must be valid JSON")
    q = Question(
        folder_id=data.folder_id, question_type=data.question_type,
        question_text=data.question_text, options=data.options,
        answer=data.answer, explanation=data.explanation,
    )
    db.add(q)
    db.commit()
    db.refresh(q)
    _ensure_status(q, db)
    db.commit()
    db.refresh(q)
    return _question_to_out(q)


@router.put("/{question_id}", response_model=QuestionOut)
def update_question(question_id: int, data: QuestionUpdate, db: Session = Depends(get_db)):
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(404, "Question not found")
    if data.question_text is not None:
        q.question_text = data.question_text
    if data.question_type is not None:
        q.question_type = data.question_type
    if data.options is not None:
        try:
            json.loads(data.options)
        except (json.JSONDecodeError, TypeError):
            raise HTTPException(400, "Options must be valid JSON")
        q.options = data.options
    if data.answer is not None:
        q.answer = data.answer
    if data.explanation is not None:
        q.explanation = data.explanation
    db.commit()
    db.refresh(q)
    return _question_to_out(q)


@router.delete("/{question_id}")
def delete_question(question_id: int, db: Session = Depends(get_db)):
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(404, "Question not found")
    db.delete(q)
    db.commit()
    return {"ok": True}


@router.post("/batch-import", response_model=List[QuestionOut])
def batch_import(data: List[QuestionCreate], db: Session = Depends(get_db)):
    created = []
    for item in data:
        folder = db.query(Folder).filter(Folder.id == item.folder_id).first()
        if not folder:
            raise HTTPException(404, f"Folder {item.folder_id} not found")
        if item.options:
            try:
                json.loads(item.options)
            except json.JSONDecodeError:
                raise HTTPException(400, "Options must be valid JSON")
        q = Question(
            folder_id=item.folder_id, question_type=item.question_type,
            question_text=item.question_text, options=item.options,
            answer=item.answer, explanation=item.explanation,
        )
        db.add(q)
        db.flush()
        _ensure_status(q, db)
        created.append(q)
    db.commit()
    for q in created:
        db.refresh(q)
    return [_question_to_out(q) for q in created]


@router.post("/shuffle/{folder_id}", response_model=List[QuestionBrief])
def shuffle_questions(folder_id: int, db: Session = Depends(get_db)):
    questions = db.query(Question).filter(Question.folder_id == folder_id).order_by(Question.order_index, Question.id).all()
    import random
    random.shuffle(questions)
    result = []
    for i, q in enumerate(questions):
        q.order_index = i + 1  # persist shuffled order
        st = q.status
        result.append(QuestionBrief(
            id=q.id, folder_id=q.folder_id, index=i + 1,
            collection_level=st.collection_level if st else 0,
            mastered=st.mastered if st else False,
        ))
    db.commit()
    return result


@router.get("/search/bm25")
def bm25_search(q: str = Query(..., min_length=1), top_k: int = 10, db: Session = Depends(get_db)):
    all_q = db.query(Question).all()
    if not all_q:
        return []
    texts = [(qq.id, qq.question_text) for qq in all_q]

    import jieba
    tokenized = []
    for tid, txt in texts:
        if txt:
            tokens = list(jieba.cut(txt))
            tokenized.append((tid, tokens))
        else:
            tokenized.append((tid, []))

    from rank_bm25 import BM25Okapi
    corpus = [t[1] for t in tokenized]
    bm25 = BM25Okapi(corpus)
    query_tokens = list(jieba.cut(q))
    scores = bm25.get_scores(query_tokens)
    scored = [(tokenized[i][0], scores[i]) for i in range(len(scores))]
    scored.sort(key=lambda x: -x[1])
    top_ids = [sid for sid, sc in scored[:top_k] if sc > 0]
    result_questions = db.query(Question).filter(Question.id.in_(top_ids)).all()
    id_map = {qq.id: qq for qq in result_questions}
    ordered = [id_map[sid] for sid in top_ids if sid in id_map]
    return [_question_to_out(qq) for qq in ordered]