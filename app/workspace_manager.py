import os
import sys
import shutil
import subprocess
from datetime import datetime
from typing import Dict, Any, List, Optional
from .config import settings

class WorkspaceManager:
    """
    Manages physical files on disk in the developer's local workspace.
    Allows coding in VS Code, Vim, Neovim, or any IDE while DevGym AI handles testing and grading.
    """

    def __init__(self):
        if getattr(sys, 'frozen', False):
            base_dir = os.path.dirname(sys.executable)
        else:
            base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
            
        self.workspace_dir = os.path.join(base_dir, "workspace")
        self.challenges_dir = self.workspace_dir
        os.makedirs(self.workspace_dir, exist_ok=True)
        # README auto-generation disabled
        # self._ensure_workspace_readme()

    def _ensure_workspace_readme(self):
        pass

    # ─────────────────────────────────────────────────────────────

    # ─────────────────────────────────────────────────────────────
    # Language-Specific Workspace & Exam Architecture
    # ─────────────────────────────────────────────────────────────

    @staticmethod
    def normalize_language(lang: str) -> str:
        """Normalizes language keys to standard folder names: c, python, javascript, typescript, php, laravel, jquery, react, mysql, web, cpp."""
        l = (lang or "c").lower().strip()
        if l in ["c"]:
            return "c"
        elif l in ["python", "py"]:
            return "python"
        elif l in ["javascript", "js", "node"]:
            return "javascript"
        elif l in ["typescript", "ts"]:
            return "typescript"
        elif l in ["php"]:
            return "php"
        elif l in ["laravel"]:
            return "laravel"
        elif l in ["jquery"]:
            return "jquery"
        elif l in ["react"]:
            return "react"
        elif l in ["mysql", "sql"]:
            return "mysql"
        elif l in ["html", "css", "web", "frontend"]:
            return "web"
        elif l in ["cpp", "c++"]:
            return "cpp"
        elif l in ["java"]:
            return "java"
        elif l in ["algo", "algorithmique"]:
            return "algo"
        return l

    def get_language_dir(self, lang: str) -> str:
        """Returns the absolute directory for a language workspace: workspace/<lang>/"""
        norm = self.normalize_language(lang)
        return os.path.join(self.workspace_dir, norm)

    def get_exam_dir(self, lang: str) -> str:
        """Returns the absolute directory for language exams: workspace/<lang>/Exam/"""
        return os.path.join(self.get_language_dir(lang), "Exam")

    def get_training_dir(self, lang: str) -> str:
        """Returns the absolute directory for language training: workspace/<lang>/Training/"""
        return os.path.join(self.get_language_dir(lang), "Training")

    def cleanup_exam_workspace(self, lang: str) -> bool:
        """
        Deletes the temporary Exam environment folder workspace/<lang>/Exam/.
        Exams are purely ephemeral test environments.
        """
        exam_dir = self.get_exam_dir(lang)
        if os.path.exists(exam_dir):
            try:
                shutil.rmtree(exam_dir, ignore_errors=True)
                return True
            except Exception:
                return False
        return False

    def get_exercise_dir(self, lang: str, exercise_slug: str, mode: Optional[str] = None) -> str:
        """
        Resolves the physical directory for an exercise, checking Exam then Training
        unless an explicit mode ('training' or 'exam') is provided.
        """
        if mode and mode.lower() == "training":
            return os.path.join(self.get_training_dir(lang), exercise_slug)
        if mode and mode.lower() == "exam":
            return os.path.join(self.get_exam_dir(lang), exercise_slug)

        # Check Exam first, then Training
        exam_path = os.path.join(self.get_exam_dir(lang), exercise_slug)
        if os.path.exists(exam_path):
            return exam_path
        training_path = os.path.join(self.get_training_dir(lang), exercise_slug)
        if os.path.exists(training_path):
            return training_path
        return exam_path

    def ensure_language_workspace(self, lang: str) -> Dict[str, str]:
        """
        Creates the dedicated language directory and Training folder:
        workspace/<lang>/
        workspace/<lang>/Training/
        """
        lang_dir = self.get_language_dir(lang)
        training_dir = self.get_training_dir(lang)
        os.makedirs(lang_dir, exist_ok=True)
        os.makedirs(training_dir, exist_ok=True)

        norm = self.normalize_language(lang)
        exam_dir = self.get_exam_dir(lang)
        readme_path = os.path.join(lang_dir, "README.md")
        if not os.path.exists(readme_path):
            with open(readme_path, "w", encoding="utf-8") as f:
                f.write(
                    f"# DevGym AI - {norm.upper()} Training Dojo\n\n"
                    f"All coding challenges and exercises for **{norm.upper()}** live here.\n\n"
                    f"- `Training/`: Contains your persistent AI-generated training challenges.\n"
                    f"- `Exam/`: Ephemeral sandbox created during active timed exams.\n"
                    f"  Inside each challenge folder, read `subject.txt`, create the required files in VS Code / Vim, then submit for AI grading.\n"
                )

        return {
            "language": norm,
            "language_dir": lang_dir,
            "training_dir": training_dir,
            "exam_dir": exam_dir,
            "relative_language_dir": os.path.relpath(lang_dir, self.workspace_dir).replace("\\", "/"),
            "relative_training_dir": os.path.relpath(training_dir, self.workspace_dir).replace("\\", "/"),
            "relative_exam_dir": os.path.relpath(exam_dir, self.workspace_dir).replace("\\", "/")
        }

    def prepare_exam_exercise(
        self,
        lang: str,
        exercise_slug: str,
        subject_md: str,
        subject_json_data: dict,
        required_files: List[str]
    ) -> Dict[str, Any]:
        """
        Creates the physical challenge folder:
        workspace/<lang>/Exam/<exercise_slug>/
        Writes SUBJECT.md and subject.json without forcing dummy code files,
        letting the student create the required files in VS Code or Vim.
        """
        self.ensure_language_workspace(lang)
        exercise_folder = os.path.join(self.get_exam_dir(lang), exercise_slug)
        os.makedirs(exercise_folder, exist_ok=True)
        
        subject_folder = os.path.join(exercise_folder, "subject")
        rendu_folder = os.path.join(exercise_folder, "rendu")
        os.makedirs(subject_folder, exist_ok=True)
        os.makedirs(rendu_folder, exist_ok=True)

        # Write SUBJECT.md
        subject_file = os.path.join(subject_folder, "SUBJECT.md")
        with open(subject_file, "w", encoding="utf-8") as f:
            f.write(subject_md)

        # Write subject.json
        json_file = os.path.join(subject_folder, "subject.json")
        import json
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(subject_json_data, f, indent=2, ensure_ascii=False)

        # Write subject.txt
        txt_file = os.path.join(subject_folder, "subject.txt")
        try:
            from .exam.subjects_catalog import SubjectSchema, SubjectStore
            sub_obj = SubjectSchema(**subject_json_data)
            with open(txt_file, "w", encoding="utf-8") as f:
                f.write(SubjectStore._render_subject_txt(sub_obj))
        except Exception:
            # Fallback text representation
            with open(txt_file, "w", encoding="utf-8") as f:
                f.write(f"EXERCISE: {exercise_slug}\nRequired Files: {', '.join(required_files)}\n\n{subject_md}")

        relative_folder = os.path.relpath(exercise_folder, self.workspace_dir).replace("\\", "/")

        return {
            "exercise_folder": exercise_folder,
            "relative_folder": relative_folder,
            "subject_file": subject_file,
            "subject_txt_file": txt_file,
            "json_file": json_file,
            "required_files": required_files
        }

    def check_exercise_files(
        self,
        lang: str,
        exercise_slug: str,
        required_files: List[str]
    ) -> Dict[str, Any]:
        """
        Checks whether the student has created the required files in workspace/<lang>/<Training|Exam>/<exercise_slug>/
        Returns presence status and file previews.
        """
        exercise_folder = self.get_exercise_dir(lang, exercise_slug)
        files_status = []
        all_present = True

        rendu_folder = os.path.join(exercise_folder, "rendu")
        
        for fname in required_files:
            target = os.path.join(rendu_folder, fname)
            exists = os.path.exists(target)
            size = os.path.getsize(target) if exists else 0
            content = ""
            if exists:
                try:
                    with open(target, "r", encoding="utf-8", errors="replace") as f:
                        content = f.read()
                except Exception:
                    content = ""
            else:
                all_present = False

            relative_path = os.path.relpath(target, self.workspace_dir).replace("\\", "/")
            files_status.append({
                "filename": fname,
                "exists": exists,
                "size_bytes": size,
                "content": content,
                "path": target,
                "relative_path": relative_path
            })

        return {
            "exercise_slug": exercise_slug,
            "exercise_folder": exercise_folder,
            "relative_folder": os.path.relpath(exercise_folder, self.workspace_dir).replace("\\", "/"),
            "all_present": all_present,
            "files": files_status
        }

    def read_exercise_files(
        self,
        lang: str,
        exercise_slug: str,
        required_files: List[str]
    ) -> Dict[str, str]:
        """
        Reads all required files that exist on disk for this exercise.
        Returns a dict of {filename: file_content}.
        """
        exercise_folder = self.get_exercise_dir(lang, exercise_slug)
        result = {}
        rendu_folder = os.path.join(exercise_folder, "rendu")
        for fname in required_files:
            target = os.path.join(rendu_folder, fname)
            if os.path.exists(target):
                with open(target, "r", encoding="utf-8", errors="replace") as f:
                    result[fname] = f.read()
        return result

    def read_file(self, file_path_or_rel: str) -> str:
        """
        Reads content from disk safely (supports either relative to workspace or absolute path).
        """
        if os.path.isabs(file_path_or_rel):
            target = file_path_or_rel
        else:
            target = os.path.join(self.workspace_dir, file_path_or_rel)

        if not os.path.exists(target):
            raise FileNotFoundError(f"File not found on disk: {target}")

        with open(target, "r", encoding="utf-8", errors="replace") as f:
            return f.read()

    def write_file(self, file_path_or_rel: str, content: str) -> Dict[str, Any]:
        """
        Writes content to disk safely.
        """
        if os.path.isabs(file_path_or_rel):
            target = file_path_or_rel
        else:
            target = os.path.join(self.workspace_dir, file_path_or_rel)

        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            f.write(content)

        return {
            "success": True,
            "path": target,
            "relative_path": os.path.relpath(target, self.workspace_dir).replace("\\", "/")
        }

    def list_files(self) -> List[Dict[str, Any]]:
        """
        Lists files across reviewer, challenges, and drills folders.
        """
        files = []
        ext_lang_map = {
            ".c": "c", ".h": "c", ".cpp": "cpp", ".py": "python",
            ".js": "javascript", ".ts": "typescript", ".html": "html",
            ".css": "css", ".md": "markdown", ".java": "java",
            ".algo": "algo", ".txt": "algo"
        }

        for root, _, filenames in os.walk(self.workspace_dir):
            for fname in filenames:
                _, ext = os.path.splitext(fname)
                ext = ext.lower()
                if ext in ext_lang_map:
                    full_path = os.path.join(root, fname)
                    rel_path = os.path.relpath(full_path, self.workspace_dir)
                    mtime = os.path.getmtime(full_path)
                    mtime_dt = datetime.fromtimestamp(mtime)
                    files.append({
                        "filename": fname,
                        "relative_path": rel_path.replace("\\", "/"),
                        "absolute_path": full_path,
                        "size_bytes": os.path.getsize(full_path),
                        "category": rel_path.split(os.sep)[0],
                        "language": ext_lang_map.get(ext, "unknown"),
                        "last_modified": mtime_dt.strftime("%Y-%m-%d %H:%M:%S"),
                        "mtime_timestamp": mtime
                    })
        # Sort by last modified descending
        files.sort(key=lambda x: x["mtime_timestamp"], reverse=True)
        return files

    def open_editor(self, target_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Launches VS Code or opens file explorer at the target path.
        """
        path_to_open = target_path or self.workspace_dir
        if not os.path.isabs(path_to_open):
            path_to_open = os.path.join(self.workspace_dir, path_to_open)

        # Check if code / code.cmd exists
        has_code = shutil.which("code") or shutil.which("code.cmd")
        if has_code:
            cmd = "code" if shutil.which("code") else "code.cmd"
            try:
                subprocess.Popen([cmd, path_to_open], shell=True)
                return {
                    "success": True,
                    "editor": "vscode",
                    "message": f"Opened in VS Code: {path_to_open}",
                    "path": path_to_open
                }
            except Exception as e:
                pass

        # Fallback to opening folder in Windows Explorer
        try:
            folder_to_open = path_to_open if os.path.isdir(path_to_open) else os.path.dirname(path_to_open)
            os.startfile(folder_to_open)
            return {
                "success": True,
                "editor": "explorer",
                "message": f"Opened in File Explorer: {folder_to_open}",
                "path": folder_to_open
            }
        except Exception as e:
            return {
                "success": False,
                "editor": "none",
                "message": str(e),
                "path": path_to_open
            }

workspace_manager = WorkspaceManager()
