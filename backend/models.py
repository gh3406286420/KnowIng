from datetime import datetime, date
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, Date, ForeignKey
from sqlalchemy.orm import relationship
from database import Base


class Folder(Base):
    __tablename__ = "folders"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    parent_id = Column(Integer, ForeignKey("folders.id", ondelete="CASCADE"), nullable=True)
    folder_type = Column(String(20), default="normal")  # normal, main_bank, collection
    created_at = Column(DateTime, default=datetime.utcnow)

    children = relationship("Folder", backref="parent", remote_side=[id],
                            cascade="all", passive_deletes=True)
    questions = relationship("Question", back_populates="folder",
                             cascade="all, delete-orphan", passive_deletes=True)


class Question(Base):
    __tablename__ = "questions"
    id = Column(Integer, primary_key=True, index=True)
    folder_id = Column(Integer, ForeignKey("folders.id", ondelete="CASCADE"), nullable=False)
    question_type = Column(String(20), default="text")  # choice, text
    question_text = Column(Text, nullable=False)
    order_index = Column(Integer, default=0)  # sort order within folder, 0=natural order
    options = Column(Text, nullable=True)
    answer = Column(Text, nullable=True)
    explanation = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    folder = relationship("Folder", back_populates="questions")
    status = relationship("QuestionStatus", uselist=False, back_populates="question",
                          cascade="all, delete-orphan", passive_deletes=True)
    records = relationship("PracticeRecord", back_populates="question",
                           cascade="all, delete-orphan", passive_deletes=True)


class QuestionStatus(Base):
    __tablename__ = "question_status"
    id = Column(Integer, primary_key=True, index=True)
    question_id = Column(Integer, ForeignKey("questions.id", ondelete="CASCADE"),
                         unique=True, nullable=False)
    collection_level = Column(Integer, default=0)  # 0=none, 1=level1, 2=level2
    mastered = Column(Boolean, default=False)
    times_correct = Column(Integer, default=0)
    times_wrong = Column(Integer, default=0)
    last_practiced_at = Column(DateTime, nullable=True)

    question = relationship("Question", back_populates="status")


class PracticeRecord(Base):
    __tablename__ = "practice_records"
    id = Column(Integer, primary_key=True, index=True)
    question_id = Column(Integer, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False)
    date = Column(Date, nullable=False, default=date.today)
    result = Column(String(10), nullable=False)  # correct, wrong
    is_test_mode = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    question = relationship("Question", back_populates="records")


class DailyStats(Base):
    __tablename__ = "daily_stats"
    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, unique=True, nullable=False)
    count = Column(Integer, default=0)


class UserSettings(Base):
    __tablename__ = "user_settings"
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(Text, nullable=True)