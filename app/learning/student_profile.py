"""
DevGym AI — Persistent Student Profile & AI Learning Memory
Tracks student progression per language: Level (00-99), XP, attempts, weaknesses,
and history. All state persists across sessions in workspace/<lang>/.profile.json.
"""

import os
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

LEVEL_TITLES = {
    0: "Trainee Novice",
    5: "Junior Apprentice",
    15: "Junior Developer",
    30: "Autonomous Engineer",
    50: "Advanced Craftsman",
    70: "Senior Systems Architect",
    85: "Staff / Principal Engineer",
    99: "Legendary Dojo Master"
}

def get_level_title(level: int) -> str:
    current_title = "Trainee Novice"
    for threshold, title in sorted(LEVEL_TITLES.items()):
        if level >= threshold:
            current_title = title
    return current_title


class ExerciseAttempt(BaseModel):
    slug: str
    title: str
    level_assigned: int
    attempts: int = 1
    grade: int = 0
    passed: bool = False
    status: str = "IN_PROGRESS"  # PASS, FAIL, SKIPPED, IN_PROGRESS
    started_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    completed_at: Optional[str] = None
    time_limit_minutes: int = 30
    mode: str = "TRAINING"
    weaknesses_spotted: List[str] = Field(default_factory=list)


class ExamRecord(BaseModel):
    exam_id: str
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    total_exercises: int = 10
    passed_count: int = 0
    failed_count: int = 0
    xp_earned: int = 0
    validated: bool = False
    abandoned: bool = False
    exercises: List[Dict[str, Any]] = Field(default_factory=list)


class StudentProfile(BaseModel):
    language: str
    level: int = 0          # 0 to 99 (earned ONLY via validated Exams)
    xp: int = 0             # XP earned ONLY in Exams
    exercises_completed: int = 0
    exercises_passed: int = 0
    exercises_failed: int = 0
    weaknesses: List[str] = Field(default_factory=list)
    strengths: List[str] = Field(default_factory=list)
    current_exercise: Optional[ExerciseAttempt] = None
    history: List[ExerciseAttempt] = Field(default_factory=list)      # All training attempts
    exam_history: List[ExamRecord] = Field(default_factory=list)      # All exam sessions
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

    @property
    def level_title(self) -> str:
        return get_level_title(self.level)

    def level_up(self, points: int = 1):
        old_level = self.level
        self.level = min(99, self.level + points)
        self.xp += points * 10
        self.updated_at = datetime.utcnow().isoformat()
        return self.level > old_level

    def start_exercise(self, slug: str, title: str, time_limit_minutes: int = 30, mode: str = "TRAINING") -> ExerciseAttempt:
        attempt = ExerciseAttempt(
            slug=slug,
            title=title,
            level_assigned=self.level,
            attempts=0,
            time_limit_minutes=time_limit_minutes,
            mode=mode,
            started_at=datetime.utcnow().isoformat()
        )
        self.current_exercise = attempt
        self.updated_at = datetime.utcnow().isoformat()
        return attempt

    def record_attempt(self, grade: int, passed: bool, feedback_weaknesses: Optional[List[str]] = None) -> bool:
        """
        Records a training attempt.
        XP is NOT awarded during training (XP is only earned in validated Exams).
        """
        if not self.current_exercise:
            return False

        self.current_exercise.attempts += 1
        self.current_exercise.grade = grade
        self.current_exercise.passed = passed

        if feedback_weaknesses:
            for w in feedback_weaknesses:
                clean_w = w.strip().lower()
                if clean_w and clean_w not in self.weaknesses:
                    self.weaknesses.append(clean_w)
                if clean_w not in self.current_exercise.weaknesses_spotted:
                    self.current_exercise.weaknesses_spotted.append(clean_w)

        if passed:
            self.current_exercise.status = "PASS"
            self.current_exercise.completed_at = datetime.utcnow().isoformat()
            self.exercises_completed += 1
            self.exercises_passed += 1
            # Add to history (No XP or level_up in training mode)
            self.history.append(self.current_exercise)
            self.current_exercise = None
        else:
            self.current_exercise.status = "FAIL"

        self.updated_at = datetime.utcnow().isoformat()
        return passed

    def skip_exercise(self, reason: str = "Student skipped") -> Optional[ExerciseAttempt]:
        if not self.current_exercise:
            return None

        self.current_exercise.status = "SKIPPED"
        self.current_exercise.completed_at = datetime.utcnow().isoformat()
        self.current_exercise.passed = False
        self.exercises_completed += 1
        self.exercises_failed += 1

        weakness_tag = f"difficulty at level {self.level} ({self.current_exercise.slug})"
        if weakness_tag not in self.weaknesses:
            self.weaknesses.append(weakness_tag)

        self.history.append(self.current_exercise)
        skipped = self.current_exercise
        self.current_exercise = None
        self.updated_at = datetime.utcnow().isoformat()
        return skipped

    def record_exam_session(
        self,
        exam_id: str,
        xp_earned: int,
        validated: bool,
        passed_count: int,
        failed_count: int,
        exercises: List[Dict[str, Any]],
        abandoned: bool = False
    ) -> ExamRecord:
        """
        Records an Exam session. XP and official Level Up occur ONLY here upon Validation.
        """
        rec = ExamRecord(
            exam_id=exam_id,
            total_exercises=len(exercises),
            passed_count=passed_count,
            failed_count=failed_count,
            xp_earned=xp_earned if validated and not abandoned else 0,
            validated=validated and not abandoned,
            abandoned=abandoned,
            exercises=exercises
        )
        self.exam_history.append(rec)

        if validated and not abandoned:
            self.xp += xp_earned
            levels_gained = xp_earned // 10
            self.level = min(99, self.level + levels_gained)

        self.updated_at = datetime.utcnow().isoformat()
        return rec

    def get_ai_context(self) -> str:
        """
        Constructs an adaptive briefing for the AI Challenge Architect.
        Includes where student trained, passed, failed, retried, and exam results.
        """
        # Training summary
        training_details = []
        if self.history:
            recent_training = self.history[-6:]
            for h in recent_training:
                st = "PASSED" if h.passed else (h.status or "FAILED")
                training_details.append(f"  • Trained '{h.title}' (Lv {h.level_assigned}): {st} in {h.attempts} attempt(s)")

        training_summary = "\n".join(training_details) if training_details else "  • No training exercises completed yet."

        # Exam summary
        exam_details = []
        if self.exam_history:
            for ex in self.exam_history[-3:]:
                v_str = "VALIDATED" if ex.validated else "NOT VALIDATED"
                exam_details.append(f"  • Exam ({ex.timestamp[:10]}): {ex.passed_count}/{ex.total_exercises} passed, {ex.xp_earned} XP ({v_str})")
        exam_summary = "\n".join(exam_details) if exam_details else "  • No official exams taken yet."

        # Retry struggles
        struggles = [h for h in self.history[-5:] if h.attempts > 1]
        retry_note = f"{len(struggles)} recent training exercises required multiple retries." if struggles else "Clean training execution."

        weak_str = ", ".join(self.weaknesses[-5:]) if self.weaknesses else "None recorded yet"

        return (
            f"=== STUDENT PROFILE (MEMORY DB) ===\n"
            f"Language: {self.language.upper()}\n"
            f"Official Level: {self.level}/99 ({self.level_title}) | Total Exam XP: {self.xp}\n"
            f"Training Stats: {self.exercises_passed} passed, {self.exercises_failed} failed/skipped.\n"
            f"Exams Taken: {len(self.exam_history)} (Validated: {sum(1 for e in self.exam_history if e.validated)})\n"
            f"Identified Weaknesses: {weak_str}\n"
            f"Retry Pattern: {retry_note}\n\n"
            f"Recent Training Log (Where Student Trained & Succeeded/Failed):\n{training_summary}\n\n"
            f"Recent Exam Log (Where Student Was Tested):\n{exam_summary}\n"
            f"===================================="
        )


class ProfileManager:
    """Manages student profiles on disk in workspace/<lang>/.profile.json."""

    def __init__(self, workspace_root: Optional[str] = None):
        if not workspace_root:
            from ..workspace_manager import workspace_manager
            self.workspace_root = workspace_manager.workspace_dir
        else:
            self.workspace_root = workspace_root

    def _get_profile_path(self, language: str) -> str:
        from ..workspace_manager import workspace_manager
        norm_lang = workspace_manager.normalize_language(language)
        lang_dir = os.path.join(self.workspace_root, norm_lang)
        os.makedirs(lang_dir, exist_ok=True)
        return os.path.join(lang_dir, ".profile.json")

    def load_profile(self, language: str) -> StudentProfile:
        from ..workspace_manager import workspace_manager
        norm_lang = workspace_manager.normalize_language(language)
        path = self._get_profile_path(norm_lang)

        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                return StudentProfile(**data)
            except Exception:
                pass

        # If not found or corrupt, start at Level 0
        new_profile = StudentProfile(language=norm_lang, level=0)
        self.save_profile(new_profile)
        return new_profile

    def save_profile(self, profile: StudentProfile) -> str:
        path = self._get_profile_path(profile.language)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(profile.model_dump(), f, indent=2, ensure_ascii=False)
        return path


profile_manager = ProfileManager()
