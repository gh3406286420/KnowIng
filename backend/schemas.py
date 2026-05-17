from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, date


# ===== Folder =====
class FolderCreate(BaseModel):
    name: str
    parent_id: Optional[int] = None
    folder_type: str = "normal"


class FolderUpdate(BaseModel):
    name: Optional[str] = None


class FolderOut(BaseModel):
    id: int
    name: str
    parent_id: Optional[int]
    folder_type: str
    created_at: datetime
    question_count: int = 0
    children: List["FolderOut"] = []

    class Config:
        from_attributes = True


# ===== Question =====
class QuestionCreate(BaseModel):
    folder_id: int
    question_type: str = "text"  # choice, text
    question_text: str
    options: Optional[str] = None  # JSON string
    answer: Optional[str] = None
    explanation: Optional[str] = None


class QuestionUpdate(BaseModel):
    question_text: Optional[str] = None
    question_type: Optional[str] = None
    options: Optional[str] = None
    answer: Optional[str] = None
    explanation: Optional[str] = None


class QuestionOut(BaseModel):
    id: int
    folder_id: int
    question_type: str
    question_text: str
    options: Optional[str]
    answer: Optional[str]
    explanation: Optional[str]
    created_at: datetime
    updated_at: datetime
    collection_level: int = 0
    mastered: bool = False
    times_correct: int = 0
    times_wrong: int = 0

    class Config:
        from_attributes = True


class QuestionBrief(BaseModel):
    id: int
    folder_id: int
    index: int = 0
    collection_level: int = 0
    mastered: bool = False

    class Config:
        from_attributes = True


# ===== Practice =====
class PracticeRecordCreate(BaseModel):
    question_id: int
    result: str  # correct, wrong
    is_test_mode: bool = False
    date: Optional[date] = None


class PracticeMark(BaseModel):
    knows: bool  # true=know move up, false=dont know move down


# ===== Stats =====
class DailyStatsOut(BaseModel):
    date: date
    count: int


class StatsSummary(BaseModel):
    total_questions: int = 0
    total_practiced: int = 0
    today_count: int = 0
    mastered_count: int = 0
    collection_count: int = 0


# ===== AI =====
class AIAskRequest(BaseModel):
    question_text: str
    options: Optional[str] = None
    answer: Optional[str] = None


class AIExtractRequest(BaseModel):
    text: str
    mode: str = "questions_and_answers"  # questions_only, questions_and_answers
    custom_prompt: Optional[str] = None
    existing_questions: Optional[List[dict]] = None  # context for re-extraction


class AIExtractOut(BaseModel):
    questions: List[dict]


class AIQueryRequest(BaseModel):
    query: str
    enable_web_search: bool = False


class AIQueryOut(BaseModel):
    answer: str
    sources: List[dict] = []


# ===== Settings =====
class SettingsUpdate(BaseModel):
    api_key: Optional[str] = None
    model_name: Optional[str] = None
    api_url: Optional[str] = None
    web_search_enabled: Optional[bool] = None


class SettingsOut(BaseModel):
    api_key: str = ""
    model_name: str = "gpt-3.5-turbo"
    api_url: str = "https://api.openai.com/v1"
    web_search_enabled: bool = False


# ===== Test Mode =====
class TestResult(BaseModel):
    question_id: int
    question_text: str
    user_answer: str
    correct_answer: Optional[str]
    is_correct: bool