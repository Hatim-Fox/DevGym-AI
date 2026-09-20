import os
import sys
from typing import Optional, Dict, Any
from pydantic import BaseModel
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from .config import settings
from .database import init_db
from .models import (
    ReviewRequest, ReviewResponse,
    ExamStartRequest, ExamSessionResponse, ExamSubmitRequest, ExamResultResponse,
    ExamGenerateRequest,
    CoachChatRequest, CoachChatResponse,
    WeaknessProfile, DrillExercise,
    WorkspaceOpenRequest
)
from .ai_client import ai_client
from .reviewer.reviewer_agent import reviewer_agent
from .exam.subjects_catalog import SubjectStore, AVAILABLE_TRACKS, DIFFICULTY_LEVELS
from .exam.subject_generator import SubjectGenerator
from .exam.exam_session import exam_manager
from .coach.piscine_agent import piscine_coach
from .learning.tracker import learning_tracker
from .learning.drill_generator import drill_generator
from .workspace_manager import workspace_manager

# Initialize database
init_db()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="DevGym AI - Elite Polyglot Developer Dojo & Training Gym"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- System & Bridge Endpoints ---
@app.get("/api/status")
async def get_system_status():
    ai_status = await ai_client.check_status()
    return {
        "status": "online",
        "app_name": settings.app_name,
        "version": settings.app_version,
        "ai_bridge": ai_status,
        "workspace_root": workspace_manager.workspace_dir
    }

# --- Workspace Management Endpoints ---
@app.get("/api/workspace/files")
async def list_workspace_files():
    """Lists all active files on disk in reviewer, challenges, and drills."""
    try:
        files = workspace_manager.list_files()
        return {
            "workspace_dir": workspace_manager.workspace_dir,
            "total_files": len(files),
            "files": files
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/workspace/read")
async def read_workspace_file(path: str = Query(..., description="Relative or absolute path to workspace file")):
    """Reads the current content of any file from disk."""
    try:
        content = workspace_manager.read_file(path)
        return {
            "path": path,
            "content": content
        }
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"File not found: {path}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class WorkspaceWriteBody(BaseModel):
    path: str
    content: str

@app.post("/api/workspace/write")
async def write_workspace_file(body: WorkspaceWriteBody):
    """Writes or saves updated content to disk."""
    try:
        res = workspace_manager.write_file(body.path, body.content)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/workspace/open-editor")
async def open_editor(req: WorkspaceOpenRequest):
    """Launches VS Code or Windows Explorer at the target file or folder."""
    try:
        return workspace_manager.open_editor(req.target_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- Module 1: AI Reviewer Endpoints ---
@app.post("/api/review", response_model=ReviewResponse)
async def review_code(req: ReviewRequest):
    try:
        return await reviewer_agent.review_code(req)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- Module 2: Coding Arena / Exam Simulator Endpoints ---
subject_store = SubjectStore(workspace_manager.challenges_dir)
subject_gen = SubjectGenerator()

@app.get("/api/exam/tracks")
async def get_exam_tracks():
    """Returns available tracks, languages, topics, and difficulty levels."""
    return {
        "tracks": AVAILABLE_TRACKS,
        "difficulty_levels": DIFFICULTY_LEVELS
    }

@app.get("/api/languages")
async def get_supported_languages():
    """Returns the list of supported training languages for the simple Dojo flow."""
    return [
        {
            "id": "c",
            "name": "C Programming",
            "icon": "⚙️",
            "description": "Pointers, memory management (malloc/free), string parsing, and systems architecture.",
            "badge": "Systems & Core",
            "workspace_folder": "workspace/c/Exam/"
        },
        {
            "id": "python",
            "name": "Python",
            "icon": "🐍",
            "description": "Algorithmic thinking, data structures, recursion, efficiency, and clean code.",
            "badge": "Algorithms & Logic",
            "workspace_folder": "workspace/python/Exam/"
        },
        {
            "id": "javascript",
            "name": "JavaScript / TypeScript",
            "icon": "🟨",
            "description": "Async/await, closures, prototypes, DOM, and event loop programming.",
            "badge": "Full-Stack Core",
            "workspace_folder": "workspace/javascript/Exam/"
        },
        {
            "id": "web",
            "name": "Web (HTML5 & CSS3)",
            "icon": "🌐",
            "description": "Semantic HTML, responsive Flexbox and Grid layouts, animations, and CSS mastery.",
            "badge": "Frontend & UI",
            "workspace_folder": "workspace/web/Exam/"
        },
        {
            "id": "cpp",
            "name": "C++ Modern",
            "icon": "🔷",
            "description": "RAII, smart pointers, templates, STL containers, and object-oriented mastery.",
            "badge": "Modern C++",
            "workspace_folder": "workspace/cpp/Exam/"
        }
    ]

class LanguageInitBody(BaseModel):
    language: str

@app.post("/api/workspace/init-language")
async def init_language_workspace(body: LanguageInitBody):
    """Initializes workspace/<lang>/ and workspace/<lang>/Exam/ on disk."""
    try:
        return workspace_manager.ensure_language_workspace(body.language)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/exam/exercises")
async def list_language_exercises(language: str = Query("c")):
    """Lists all exercises created in workspace/<language>/Exam/"""
    try:
        subs = subject_store.list_by_language(language, workspace_dir=workspace_manager.workspace_dir)
        return [s.model_dump() for s in subs]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/exam/check-files")
async def check_exercise_files(language: str = Query("c"), slug: str = Query(...)):
    """Checks if the required files for this exercise exist on disk and returns their status."""
    try:
        norm_lang = workspace_manager.normalize_language(language)
        sub = subject_store.load(slug, language=norm_lang, workspace_dir=workspace_manager.workspace_dir)
        req_files = sub.required_files if sub and sub.required_files else [f"solution.{norm_lang}"]
        return workspace_manager.check_exercise_files(norm_lang, slug, req_files)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/exam/subjects")
async def get_subjects(track: Optional[str] = None, language: Optional[str] = None):
    """Lists all AI-generated challenges stored on disk."""
    if language:
        return [s.model_dump() for s in subject_store.list_by_language(language, workspace_dir=workspace_manager.workspace_dir)]
    if track:
        return [s.model_dump() for s in subject_store.list_by_track(track)]
    return [s.model_dump() for s in subject_store.list_all(workspace_dir=workspace_manager.workspace_dir)]

@app.get("/api/exam/subjects/{slug}")
async def get_subject_detail(slug: str, language: Optional[str] = None):
    """Loads a specific challenge from disk."""
    sub = subject_store.load(slug, language=language, workspace_dir=workspace_manager.workspace_dir)
    if not sub:
        raise HTTPException(status_code=404, detail=f"Challenge not found: {slug}")
    return sub.model_dump()

@app.post("/api/exam/generate")
async def generate_challenge(req: ExamGenerateRequest):
    """Asks AI to architect and generate a brand-new coding challenge saved to disk."""
    try:
        return await subject_gen.generate(
            language=req.language,
            difficulty=req.difficulty,
            track=req.track,
            topic=req.topic,
            open_in_editor=req.open_in_editor
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/exam/subjects/{slug}")
async def delete_subject(slug: str):
    """Deletes a challenge folder from disk."""
    success = subject_store.delete(slug)
    if not success:
        raise HTTPException(status_code=404, detail="Challenge folder not found")
    return {"deleted": True, "slug": slug}

@app.post("/api/exam/start", response_model=ExamSessionResponse)
async def start_exam(req: ExamStartRequest):
    try:
        return await exam_manager.start_session(req)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/exam/submit", response_model=ExamResultResponse)
async def submit_exam(req: ExamSubmitRequest):
    try:
        return await exam_manager.submit_exam(req)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- Module 3: Socratic Senior Mentor Endpoints ---
@app.post("/api/coach/chat", response_model=CoachChatResponse)
async def chat_with_coach(req: CoachChatRequest):
    try:
        return await piscine_coach.chat(req)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- Module 4: Smart Learning & Weakness Tracker Endpoints ---
@app.get("/api/learning/profile", response_model=WeaknessProfile)
async def get_profile():
    try:
        return learning_tracker.get_profile()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/learning/drills")
async def get_drills(weakness: str = None):
    try:
        return await drill_generator.generate_drills_for_student(weakness)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- Serve Frontend Static Assets ---
frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend"))

if os.path.exists(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

    @app.get("/")
    async def serve_index():
        index_file = os.path.join(frontend_dir, "index.html")
        if os.path.exists(index_file):
            return FileResponse(index_file)
        return {"message": "Frontend index.html not found"}

if __name__ == "__main__":
    import uvicorn
    print(f"Starting DevGym AI on http://{settings.host}:{settings.port}")
    uvicorn.run(app, host=settings.host, port=settings.port)
