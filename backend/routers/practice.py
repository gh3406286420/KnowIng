from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from models import Question, QuestionStatus, PracticeRecord, DailyStats, Folder
from schemas import PracticeRecordCreate, PracticeMark, DailyStatsOut, StatsSummary

router = APIRouter(prefix="/api/practice", tags=["practice"])


def _update_daily_stats(db: Session, d: date):
    stat = db.query(DailyStats).filter(DailyStats.date == d).first()
    if stat:
        stat.count += 1
    else:
        stat = DailyStats(date=d, count=1)
        db.add(stat)
    db.flush()


@router.post("/record")
def record_practice(data: PracticeRecordCreate, db: Session = Depends(get_db)):
    q = db.query(Question).filter(Question.id == data.question_id).first()
    if not q:
        raise HTTPException(404, "Question not found")
    st = q.status
    if not st:
        st = QuestionStatus(question_id=q.id)
        db.add(st)
        db.flush()

    d = data.date or date.today()
    rec = PracticeRecord(
        question_id=data.question_id, date=d,
        result=data.result, is_test_mode=data.is_test_mode,
    )
    db.add(rec)

    if data.result == "correct":
        st.times_correct += 1
    else:
        st.times_wrong += 1
    st.last_practiced_at = __import__("datetime").datetime.utcnow()

    _update_daily_stats(db, d)
    db.commit()
    return {"ok": True}


@router.post("/questions/{question_id}/mark")
def mark_question(question_id: int, data: PracticeMark, db: Session = Depends(get_db)):
    """Mark question as know (move up) or don't know (move down) in collection."""
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(404, "Question not found")
    st = _ensure_status(q, db)

    if data.knows:
        # Move up: 2->1, 1->1(mastered, stay in collection), 0->mastered, 3->mastered
        if st.collection_level == 3:
            st.mastered = True
        elif st.collection_level == 2:
            st.collection_level = 1
        elif st.collection_level == 1:
            st.mastered = True  # stay at level 1, don't remove from collection
        else:  # collection_level == 0
            st.mastered = True
    else:
        # Move down: 0->1, 1->2, 2 stays, 3 stays (zero-level favorites don't escalate when wrong)
        if st.collection_level == 0:
            st.collection_level = 1
        elif st.collection_level == 1:
            st.collection_level = 2

    db.commit()
    return {
        "ok": True,
        "collection_level": st.collection_level,
        "mastered": st.mastered,
    }


@router.get("/stats/daily", response_model=List[DailyStatsOut])
def get_daily_stats(days: int = 365, db: Session = Depends(get_db)):
    from datetime import timedelta
    start = date.today() - timedelta(days=days)
    stats = db.query(DailyStats).filter(DailyStats.date >= start).order_by(DailyStats.date).all()
    return stats


@router.get("/stats/summary", response_model=StatsSummary)
def get_stats_summary(db: Session = Depends(get_db)):
    from datetime import date
    total_q = db.query(Question).count()
    total_practiced = db.query(PracticeRecord).count()
    today_count = db.query(PracticeRecord).filter(PracticeRecord.date == date.today()).count()
    mastered = db.query(QuestionStatus).filter(QuestionStatus.mastered == True).count()
    collection = db.query(QuestionStatus).filter(
        QuestionStatus.collection_level > 0
    ).count()
    return StatsSummary(
        total_questions=total_q,
        total_practiced=total_practiced,
        today_count=today_count,
        mastered_count=mastered,
        collection_count=collection,
    )


@router.get("/stats/heatmap")
def get_heatmap(days: int = 365, year: int = None, db: Session = Depends(get_db)):
    from datetime import timedelta
    if year is not None:
        start = date(year, 1, 1)
        end = date(year, 12, 31)
        stats = db.query(DailyStats).filter(
            DailyStats.date >= start,
            DailyStats.date <= end
        ).order_by(DailyStats.date).all()
    else:
        start = date.today() - timedelta(days=days)
        stats = db.query(DailyStats).filter(DailyStats.date >= start).order_by(DailyStats.date).all()
    result = {}
    for s in stats:
        result[s.date.isoformat()] = s.count
    return result


@router.post("/collect/{question_id}")
def collect_question(question_id: int, db: Session = Depends(get_db)):
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(404, "Question not found")
    st = _ensure_status(q, db)
    st.collection_level = 1
    db.commit()
    return {"ok": True, "collection_level": 1}


@router.post("/uncollect/{question_id}")
def uncollect_question(question_id: int, db: Session = Depends(get_db)):
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(404, "Question not found")
    st = _ensure_status(q, db)
    st.collection_level = 0
    db.commit()
    return {"ok": True, "collection_level": 0}


@router.post("/favorite/{question_id}")
def favorite_question(question_id: int, db: Session = Depends(get_db)):
    """Zero-level favorite: manually saved, never auto-removed by 'know'."""
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(404, "Question not found")
    st = _ensure_status(q, db)
    st.collection_level = 3
    db.commit()
    return {"ok": True, "collection_level": 3}


@router.post("/unfavorite/{question_id}")
def unfavorite_question(question_id: int, db: Session = Depends(get_db)):
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(404, "Question not found")
    st = _ensure_status(q, db)
    st.collection_level = 0
    db.commit()
    return {"ok": True, "collection_level": 0}


@router.post("/reset/{folder_id}")
def reset_folder_status(folder_id: int, db: Session = Depends(get_db)):
    """Reset mastered status for all questions in a folder."""
    from models import Question
    questions = db.query(Question).filter(Question.folder_id == folder_id).all()
    for q in questions:
        st = _ensure_status(q, db)
        st.mastered = False
    db.commit()
    return {"ok": True, "count": len(questions)}


@router.post("/reset-question/{question_id}")
def reset_question_status(question_id: int, db: Session = Depends(get_db)):
    """Toggle or set mastered status for a single question."""
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(404, "Question not found")
    st = _ensure_status(q, db)
    st.mastered = not st.mastered
    db.commit()
    return {"ok": True, "mastered": st.mastered}


def _ensure_status(q: Question, db: Session):
    if not q.status:
        st = QuestionStatus(question_id=q.id)
        db.add(st)
        db.flush()
        return st
    return q.status