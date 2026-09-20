from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

# --- Reviewer Models ---
class ReviewRequest(BaseModel):
    code: Optional[str] = None
    file_path: Optional[str] = None  # Local file on disk (e.g. workspace/reviewer/solution.c)
    language: str = "c"  # c, python, javascript, html, etc.
    filename: Optional[str] = "solution.c"
    focus_areas: Optional[List[str]] = Field(default_factory=lambda: ["norm", "leaks", "segfault", "complexity"])

class ChecklistItem(BaseModel):
    name: str
    passed: bool
    details: str

class SuggestionItem(BaseModel):
    category: str
    line: Optional[int] = None
    message: str
    diff_before: Optional[str] = None
    diff_after: Optional[str] = None

class ReviewResponse(BaseModel):
    score: int
    passed_all: bool
    summary: str
    language: str
    complexity_time: str
    complexity_space: str
    checklist: List[ChecklistItem]
    suggestions: List[SuggestionItem]
    raw_ai_feedback: Optional[str] = None
    detected_weaknesses: List[str] = Field(default_factory=list)

# --- Exam / Challenge Models ---
class ExamGenerateRequest(BaseModel):
    language: str = "c"
    difficulty: str = "Medium"
    track: Optional[str] = None
    topic: Optional[str] = None
    open_in_editor: bool = False

class ExamStartRequest(BaseModel):
    exam_rank: Optional[str] = "general"
    subject_slug: Optional[str] = None
    language: Optional[str] = "c"
    difficulty: Optional[str] = "Medium"
    track: Optional[str] = None
    topic: Optional[str] = None
    open_in_editor: bool = False

class ExamSubmitRequest(BaseModel):
    session_id: str
    code: Optional[str] = None  # If empty, will read directly from physical file on disk!
    language: str = "c"

class SubjectInfo(BaseModel):
    slug: str
    title: str
    rank: str = "general"
    language: str
    difficulty: str
    time_limit_minutes: int = 90
    allowed_functions: List[str] = Field(default_factory=list)
    subject_text: str = ""
    starter_code: Optional[str] = ""
    requirements: List[str] = Field(default_factory=list)
    constraints: List[str] = Field(default_factory=list)
    hints: List[str] = Field(default_factory=list)

class ExamSessionResponse(BaseModel):
    session_id: str
    subject: SubjectInfo
    remaining_seconds: int
    started_at: str
    folder_path: Optional[str] = None
    code_file_path: Optional[str] = None
    relative_code_path: Optional[str] = None

class TestCaseResult(BaseModel):
    test_id: int
    description: str
    passed: bool
    output: Optional[str] = None
    expected: Optional[str] = None
    error: Optional[str] = None

class ExamResultResponse(BaseModel):
    session_id: str
    grade: int
    status: str
    moulinette_output: str
    test_results: List[TestCaseResult]
    passed_count: int
    total_count: int

# --- AI Socratic Mentor Models ---
class CoachMessage(BaseModel):
    role: str
    content: str
    code_context: Optional[str] = None

class CoachChatRequest(BaseModel):
    message: str
    code_context: Optional[str] = None
    language: str = "c"
    topic: Optional[str] = "general"
    history: List[CoachMessage] = Field(default_factory=list)

class CoachChatResponse(BaseModel):
    reply: str
    evaluation_stage: str
    coach_mood: str
    suggested_questions: List[str] = Field(default_factory=list)

# --- Smart Learning Models ---
class MistakeEntry(BaseModel):
    id: Optional[int] = None
    category: str
    details: str
    source: str
    language: str
    timestamp: Optional[str] = None

class WeaknessProfile(BaseModel):
    total_reviews: int
    total_exams: int
    exam_success_rate: float
    frequent_mistakes: List[Dict[str, Any]]
    strengths: List[str]
    weaknesses: List[str]
    readiness_score: int

class DrillExercise(BaseModel):
    id: str
    title: str
    weakness_target: str
    description: str
    starter_code: str
    expected_output_hint: str
    language: str
    file_path: Optional[str] = None

# --- Workspace Integration Models ---
class WorkspaceOpenRequest(BaseModel):
    target_path: Optional[str] = None

class WorkspaceReadRequest(BaseModel):
    file_path: str
