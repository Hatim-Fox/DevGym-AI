import uuid
import random
import os
import logging
from datetime import datetime, timedelta
from typing import Dict, Optional, List
from .subjects_catalog import SubjectSchema, SubjectStore
from .subject_generator import SubjectGenerator, EXT_MAP
from .moulinette import moulinette
from ..models import ExamStartRequest, ExamSessionResponse, ExamSubmitRequest, ExamResultResponse, SubjectInfo
from ..database import record_exam_result
from ..workspace_manager import workspace_manager

logger = logging.getLogger(__name__)


class ExamSessionManager:
    """
    Manages dynamic AI-generated coding challenges, student sessions,
    countdown timers, and automatic local workspace file synchronization.
    """
    def __init__(self):
        self.active_sessions: Dict[str, Dict] = {}
        self.store = SubjectStore(workspace_manager.challenges_dir)
        self.generator = SubjectGenerator()

    async def start_session(self, req: ExamStartRequest) -> ExamSessionResponse:
        slug = req.subject_slug
        subject: Optional[SubjectSchema] = None

        if slug:
            subject = self.store.load(slug)

        # If no subject requested or not found, check existing or generate a new one via AI
        if not subject:
            lang = req.language or "c"
            existing = self.store.list_by_language(lang)
            if existing and not req.topic:
                subject = random.choice(existing)
            else:
                # Dynamically generate via AI
                gen_result = await self.generator.generate(
                    language=lang,
                    difficulty=req.difficulty or "Medium",
                    track=req.track,
                    topic=req.topic,
                    open_in_editor=req.open_in_editor
                )
                subject = self.store.load(gen_result["subject"]["slug"])

        if not subject:
            raise RuntimeError("Failed to obtain or generate challenge subject.")

        session_id = str(uuid.uuid4())[:8]
        started_at = datetime.utcnow()
        duration_mins = subject.time_limit_minutes or 90
        expires_at = started_at + timedelta(minutes=duration_mins)

        # Prepare workspace files
        ext = EXT_MAP.get(subject.language.lower(), "c")
        code_file_name = f"{subject.slug}.{ext}"
        code_file_path = os.path.join(workspace_manager.challenges_dir, subject.slug, code_file_name)
        folder_path = os.path.join(workspace_manager.challenges_dir, subject.slug)

        if not os.path.exists(code_file_path):
            workspace_manager.write_file(
                f"challenges/{subject.slug}/{code_file_name}",
                subject.starter_code or f"// Solution for {subject.title}\n"
            )

        if req.open_in_editor:
            workspace_manager.open_editor(code_file_path)

        relative_code_path = os.path.relpath(code_file_path, workspace_manager.workspace_dir).replace("\\", "/")

        self.active_sessions[session_id] = {
            "session_id": session_id,
            "subject_slug": subject.slug,
            "rank": req.exam_rank or subject.track or "general",
            "started_at": started_at,
            "expires_at": expires_at,
            "duration_seconds": duration_mins * 60,
            "language": subject.language,
            "code_file_path": code_file_path,
            "folder_path": folder_path
        }

        subject_info = SubjectInfo(
            slug=subject.slug,
            title=subject.title,
            rank=subject.track or "general",
            language=subject.language,
            difficulty=subject.difficulty,
            time_limit_minutes=duration_mins,
            allowed_functions=subject.constraints or [],
            subject_text=subject.description,
            starter_code=subject.starter_code or "",
            requirements=subject.requirements or [],
            constraints=subject.constraints or [],
            hints=subject.hints or []
        )

        return ExamSessionResponse(
            session_id=session_id,
            subject=subject_info,
            remaining_seconds=duration_mins * 60,
            started_at=started_at.isoformat(),
            folder_path=folder_path,
            code_file_path=code_file_path,
            relative_code_path=relative_code_path
        )

    def get_remaining_seconds(self, session_id: str) -> int:
        sess = self.active_sessions.get(session_id)
        if not sess:
            return 0
        now = datetime.utcnow()
        rem = int((sess["expires_at"] - now).total_seconds())
        return max(0, rem)

    async def submit_exam(self, req: ExamSubmitRequest) -> ExamResultResponse:
        sess = self.active_sessions.get(req.session_id)
        code = req.code
        lang = req.language or "c"

        if sess:
            subject_slug = sess["subject_slug"]
            rank = sess["rank"]
            lang = sess["language"] or lang

            # If student didn't send code via payload, read directly from disk!
            if not code or not code.strip():
                try:
                    code = workspace_manager.read_file(sess["code_file_path"])
                except Exception as e:
                    logger.warning(f"Could not read from disk {sess['code_file_path']}: {e}")
                    code = req.code or ""
        else:
            # No session found — try to parse session_id format: exam_<lang>_<slug>
            rank = "general"
            if req.session_id and req.session_id.startswith("exam_"):
                parts = req.session_id.split("_", 2)
                if len(parts) >= 3:
                    lang = parts[1]
                    subject_slug = parts[2]
                elif len(parts) == 2:
                    lang = parts[1]
                    subject_slug = f"challenge_{lang}"
                else:
                    subject_slug = "general_challenge"
            else:
                subject_slug = req.session_id or "general_challenge"

        # Run AI-powered evaluation against the dynamic SubjectSchema
        result = await moulinette.evaluate_submission(
            session_id=req.session_id,
            subject_slug=subject_slug,
            code=code or "",
            language=lang
        )

        # Record to SQLite
        record_exam_result(
            session_id=req.session_id,
            subject_slug=subject_slug,
            rank=rank,
            grade=result.grade,
            status=result.status,
            passed_tests=result.passed_count,
            total_tests=result.total_count
        )

        return result


exam_manager = ExamSessionManager()
