"""
DevGym AI - Subject Catalog (Pure Schema & Disk Store)

No hardcoded exercises. The AI generates all challenges dynamically.
This module defines the Subject data structure and provides methods
to persist/load AI-generated subjects from the local workspace disk.
"""

import os
import re
import json
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field


# ─────────────────────────────────────────────────────────────────
# Escape sequence sanitization for prompt/prose/code display
# ─────────────────────────────────────────────────────────────────

def clean_escape_sequences_in_text(text: str) -> str:
    """
    Fix unescaped literal escape sequences like ('\n') or `\n` in prose
    without altering valid paragraph newlines or structure.
    """
    if not text or not isinstance(text, str):
        return text or ""
    # 1. Enclosed in single quotes: '\n', '\t', '\r'
    text = re.sub(r"(')\r?\n(')", r"\1\\n\2", text)
    text = re.sub(r"(')\t(')", r"\1\\t\2", text)
    text = re.sub(r"(')\r(')", r"\1\\r\2", text)
    
    # 2. Enclosed in double quotes: "\n", "\t", "\r"
    text = re.sub(r'(")\r?\n(")', r'\1\\n\2', text)
    text = re.sub(r'(")\t(")', r'\1\\t\2', text)
    text = re.sub(r'(")\r(")', r'\1\\r\2', text)
    
    # 3. Enclosed in backticks: `\n`, `\t`, `\r`
    text = re.sub(r'(`)\r?\n(`)', r'\1\\n\2', text)
    text = re.sub(r'(`)\t(`)', r'\1\\t\2', text)
    
    # 4. Enclosed in parentheses like (\n) or ('\n')
    text = re.sub(r'\(\s*\r?\n\s*\)', r"('\\n')", text)
    text = re.sub(r'\(\s*\t\s*\)', r"('\\t')", text)
    
    # 5. Preceded by words like "newline", "character", "symbol" followed by real newline
    text = re.sub(r"(\b(?:newline|line break|newline character|tab|null-terminator)\b[^\w\n\r]*)\r?\n([^\n\r\w]*[)\]\.,;]?)", r'\1\\n\2', text, flags=re.IGNORECASE)
    
    return text


def format_inline_escape(item: str) -> str:
    """
    Format single-line items (requirements, constraints, hints, test descriptions)
    ensuring \n, \t are rendered as literal escape codes, not line breaks.
    """
    if not item or not isinstance(item, str):
        return item or ""
    return (
        item.replace('\r\n', r'\n')
            .replace('\n', r'\n')
            .replace('\t', r'\t')
            .replace('\r', r'\r')
    )


def strip_hint_prefix(hint: str) -> str:
    """
    Strip redundant prefixes like 'Hint 1:', 'Hint 2 -', '1.', 'Hint:' from hint text.
    Prevents duplicate numbering when rendering hints.
    """
    if not hint or not isinstance(hint, str):
        return hint or ""
    return re.sub(r'^(?:Hint\s*\d*[:\-.]?\s*|\d+[\.\)\-:]\s*)', '', hint.strip(), flags=re.IGNORECASE).strip()




# ─────────────────────────────────────────────────────────────────
# Subject Schema — The contract for what every AI-generated subject looks like
# ─────────────────────────────────────────────────────────────────

class TestScenario(BaseModel):
    """A single test scenario the AI designed for grading."""
    id: int
    description: str
    input_description: str = ""
    expected_behavior: str = ""
    edge_case: bool = False

class SubjectSchema(BaseModel):
    """
    Complete data model for an AI-generated coding challenge.
    The AI fills every field; nothing is hardcoded.
    """
    id: str = Field(default_factory=lambda: f"challenge_{uuid.uuid4().hex[:8]}")
    title: str
    slug: str                          # filesystem-safe identifier
    language: str                      # c, python, javascript, html, cpp, typescript
    track: str                         # c_systems, python_algo, javascript_core, web_frontend, cpp_modern
    difficulty: str                    # Easy, Medium, Hard, Expert
    time_limit_minutes: int = 90
    description: str                   # Full human-readable subject / assignment text
    required_files: List[str] = Field(default_factory=list) # Exact file names the student MUST create
    allowed_functions: List[str] = Field(default_factory=lambda: ["All"]) # Allowed functions: e.g. ["write", "malloc", "free"], ["None"], or ["All"]
    examples: List[str] = Field(default_factory=list)       # Exam-style execution examples
    requirements: List[str] = Field(default_factory=list)   # Bullet-point requirements
    constraints: List[str] = Field(default_factory=list)     # Limitations (allowed functions, etc.)
    starter_code: str = ""             # Skeleton code the student starts with
    expected_behavior: str = ""        # Detailed description of correct behavior (for AI correction)
    schema_sql: str = ""               # SQL schema and setup data for database exercises
    test_scenarios: List[TestScenario] = Field(default_factory=list)  # Test cases (for AI correction)
    hints: List[str] = Field(default_factory=list)  # Optional progressive hints
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    ai_generated: bool = True


# ─────────────────────────────────────────────────────────────────
# Language / Track Metadata (just labels, no exercises)
# ─────────────────────────────────────────────────────────────────

AVAILABLE_TRACKS = {
    "c_systems": {
        "label": "C / Systems Programming",
        "icon": "⚙️",
        "languages": ["c"],
        "topics": [
            "String manipulation", "Pointer arithmetic", "Dynamic memory (malloc/free)",
            "Linked lists", "File I/O", "Bitwise operations", "Sorting algorithms",
            "Recursion", "Parsing", "Data structures in C"
        ]
    },
    "python_algo": {
        "label": "Python / Algorithms",
        "icon": "🐍",
        "languages": ["python"],
        "topics": [
            "Hash maps & sets", "Two pointers", "Sliding window", "Binary search",
            "Dynamic programming", "Graph traversal (BFS/DFS)", "Sorting",
            "Stacks & queues", "Trees", "String algorithms", "OOP design"
        ]
    },
    "javascript_core": {
        "label": "JavaScript / TypeScript Core",
        "icon": "🟨",
        "languages": ["javascript", "typescript"],
        "topics": [
            "Closures & scope", "Promises & async/await", "Event loop",
            "Prototypal inheritance", "ES6+ features", "Array methods",
            "DOM manipulation", "Design patterns", "Error handling",
            "Module system", "Functional programming"
        ]
    },
    "web_frontend": {
        "label": "Web & Frontend (HTML/CSS)",
        "icon": "🌐",
        "languages": ["html", "css"],
        "topics": [
            "Semantic HTML5", "Flexbox layouts", "CSS Grid",
            "Responsive design", "Accessibility (a11y)", "CSS animations",
            "Forms & validation", "Modern CSS (custom properties, clamp)",
            "Component architecture"
        ]
    },
    "cpp_modern": {
        "label": "C++ Modern",
        "icon": "🔷",
        "languages": ["cpp"],
        "topics": [
            "Smart pointers", "RAII", "Templates", "STL containers",
            "Move semantics", "Lambda expressions", "Iterators",
            "OOP & polymorphism", "Memory management", "Concurrency"
        ]
    },
    "typescript_dev": {
        "label": "TypeScript / Type Systems",
        "icon": "🔷",
        "languages": ["typescript"],
        "topics": [
            "Basic types & type inference", "Interfaces & type aliases",
            "Generics & type constraints", "Union & intersection types",
            "Type narrowing & guards", "Utility types (Partial, Pick, Omit)",
            "Classes & abstract members", "Mapped & conditional types",
            "Module declarations & namespaces"
        ]
    },
    "php_backend": {
        "label": "PHP / Modern Backend",
        "icon": "🐘",
        "languages": ["php"],
        "topics": [
            "Variables & scalar types", "Arrays (indexed & associative)",
            "Functions & closures", "OOP (classes, inheritance, interfaces)",
            "Namespaces & autoloading", "Exceptions & error handling",
            "PDO & prepared statements", "File operations & JSON",
            "Modern PHP 8+ features", "RESTful API architecture"
        ]
    },
    "laravel_fullstack": {
        "label": "Laravel Framework",
        "icon": "🔴",
        "languages": ["laravel"],
        "topics": [
            "Routing & controllers", "Blade templates & layouts",
            "Form requests & validation", "Eloquent ORM & models",
            "Database migrations & seeders", "Relationships (hasMany, belongsTo)",
            "Middleware & authentication", "API resources & JSON responses",
            "Service providers & dependency injection", "Events & queues"
        ]
    },
    "react_frontend": {
        "label": "React / Modern UI",
        "icon": "⚛️",
        "languages": ["react"],
        "topics": [
            "JSX syntax & element rendering", "Functional components",
            "Props & component composition", "State management with useState",
            "Lifecycle & side effects with useEffect", "Event handling & controlled forms",
            "Custom hooks design", "Context API & global state",
            "Performance (useMemo, useCallback)", "Component error boundaries"
        ]
    },
    "jquery_dom": {
        "label": "jQuery / DOM Manipulation",
        "icon": "🔹",
        "languages": ["jquery"],
        "topics": [
            "Selectors & DOM queries", "Text, HTML & attribute manipulation",
            "Event handling & delegation", "Class & CSS styling",
            "DOM traversal (parent, children, find)", "Effects & animations",
            "AJAX & JSON requests", "Form handling & serialization",
            "Custom jQuery plugins", "Dynamic UI widgets"
        ]
    },
    "mysql_databases": {
        "label": "MySQL / Relational Database",
        "icon": "🐬",
        "languages": ["mysql"],
        "topics": [
            "SELECT queries & filtering (WHERE)", "Sorting & pagination (ORDER BY, LIMIT)",
            "Aggregate functions (COUNT, SUM, AVG, GROUP BY, HAVING)",
            "Table JOINs (INNER, LEFT, RIGHT)", "Subqueries & nested queries",
            "Data manipulation (INSERT, UPDATE, DELETE)", "Schema design & constraints (PK, FK)",
            "Indexes & query performance", "Transactions & ACID guarantees",
            "Views & stored procedures"
        ]
    },
    "java_core": {
        "label": "Java / Object-Oriented",
        "icon": "☕",
        "languages": ["java"],
        "topics": [
            "OOP principles", "Classes & interfaces", "Exception handling",
            "Collections framework", "Streams API", "Multithreading",
            "Generics", "File I/O", "JDBC", "Design patterns"
        ]
    },
    "algorithmique": {
        "label": "Algorithmique / Logic",
        "icon": "🧠",
        "languages": ["algo"],
        "topics": [
            "Variables & types", "Conditions", "Loops",
            "Functions", "Arrays & matrices", "Sorting",
            "Searching", "Recursion", "Complexity (Big O)",
            "Data structures logic"
        ]
    }
}

DIFFICULTY_LEVELS = ["Easy", "Medium", "Hard", "Expert"]


# ─────────────────────────────────────────────────────────────────
# Disk-based Subject Store
# ─────────────────────────────────────────────────────────────────

class SubjectStore:
    """
    Persists AI-generated subjects as JSON files on the local workspace disk.
    Each subject lives in: workspace/challenges/<slug>/subject.json
    """

    def __init__(self, challenges_dir: str):
        self.challenges_dir = challenges_dir

    def save(self, subject: SubjectSchema, workspace_dir: Optional[str] = None, mode: str = "training") -> str:
        """Save a subject to disk under workspace/<lang>/<Training|Exam>/<slug>/ (or challenges_dir)."""
        mode_folder = "Exam" if mode.lower() == "exam" else "Training"
        if workspace_dir:
            from ..workspace_manager import workspace_manager
            lang = workspace_manager.normalize_language(subject.language)
            folder = os.path.join(workspace_dir, lang, mode_folder, subject.slug)
        else:
            folder = os.path.join(self.challenges_dir, subject.slug)
        os.makedirs(folder, exist_ok=True)
        
        subject_folder = os.path.join(folder, "subject")
        rendu_folder = os.path.join(folder, "rendu")
        os.makedirs(subject_folder, exist_ok=True)
        os.makedirs(rendu_folder, exist_ok=True)

        # Save machine-readable JSON (used by AI for grading later)
        json_path = os.path.join(subject_folder, "subject.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(subject.model_dump(), f, indent=2, ensure_ascii=False)

        # Save human-readable SUBJECT.md
        md_path = os.path.join(subject_folder, "SUBJECT.md")
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(self._render_subject_md(subject, mode=mode))

        # Save plain text subject.txt (for easy reading in editor/terminal)
        txt_path = os.path.join(subject_folder, "subject.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(self._render_subject_txt(subject, mode=mode))

        return folder

    def load(self, slug: str, language: Optional[str] = None, workspace_dir: Optional[str] = None) -> Optional[SubjectSchema]:
        """Load a subject from disk by slug, searching Exam, Training, and challenges directory."""
        candidates = []
        if language and workspace_dir:
            from ..workspace_manager import workspace_manager
            lang = workspace_manager.normalize_language(language)
            candidates.append(os.path.join(workspace_dir, lang, "Exam", slug, "subject", "subject.json"))
            candidates.append(os.path.join(workspace_dir, lang, "Training", slug, "subject", "subject.json"))

        candidates.append(os.path.join(self.challenges_dir, slug, "subject", "subject.json"))

        for json_path in candidates:
            if os.path.exists(json_path):
                try:
                    with open(json_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    return SubjectSchema(**data)
                except Exception:
                    pass
        return None

    def list_all(self, workspace_dir: Optional[str] = None) -> List[SubjectSchema]:
        """List all saved subjects from disk across all language Exam folders and challenges dir."""
        subjects = []
        seen_slugs = set()

        # 1. Search in language Exam folders: workspace/<lang>/Exam/
        if workspace_dir and os.path.exists(workspace_dir):
            for lang_entry in os.listdir(workspace_dir):
                exam_dir = os.path.join(workspace_dir, lang_entry, "Exam")
                if os.path.isdir(exam_dir):
                    for ex_slug in os.listdir(exam_dir):
                        json_path = os.path.join(exam_dir, ex_slug, "subject", "subject.json")
                        if os.path.exists(json_path) and ex_slug not in seen_slugs:
                            try:
                                with open(json_path, "r", encoding="utf-8") as f:
                                    sub = SubjectSchema(**json.load(f))
                                    subjects.append(sub)
                                    seen_slugs.add(ex_slug)
                            except Exception:
                                pass

        # 2. Search legacy challenges folder
        if os.path.exists(self.challenges_dir):
            for slug_dir in os.listdir(self.challenges_dir):
                if slug_dir not in seen_slugs:
                    sub = self.load(slug_dir)
                    if sub:
                        subjects.append(sub)
                        seen_slugs.add(slug_dir)

        # Sort newest first
        subjects.sort(key=lambda s: s.created_at, reverse=True)
        return subjects

    def list_by_language(self, language: str, workspace_dir: Optional[str] = None) -> List[SubjectSchema]:
        """List subjects filtered by language."""
        from ..workspace_manager import workspace_manager
        norm = workspace_manager.normalize_language(language)
        return [s for s in self.list_all(workspace_dir) if workspace_manager.normalize_language(s.language) == norm]

    def delete(self, slug: str, language: Optional[str] = None, workspace_dir: Optional[str] = None) -> bool:
        """Delete a subject from disk."""
        import shutil
        deleted = False
        if language and workspace_dir:
            from ..workspace_manager import workspace_manager
            lang = workspace_manager.normalize_language(language)
            folder = os.path.join(workspace_dir, lang, "Exam", slug)
            if os.path.exists(folder):
                shutil.rmtree(folder)
                deleted = True

        folder_leg = os.path.join(self.challenges_dir, slug)
        if os.path.exists(folder_leg):
            shutil.rmtree(folder_leg)
            deleted = True

        return deleted

    @staticmethod
    def _render_subject_md(subject: SubjectSchema, mode: str = "training") -> str:
        """Render a subject as a beautiful SUBJECT.md for the student with explicit files to turn in."""
        mode_folder = "Exam" if mode.lower() == "exam" else "Training"
        req_files_str = ", ".join(subject.required_files) if subject.required_files else f"solution.{subject.language}"
        allowed_funcs_str = ", ".join(subject.allowed_functions) if subject.allowed_functions else "None"
        lines = [
            f"# 🏋️ {subject.title}",
            "",
            f"> 📁 **Turn-in Directory (مجلد التمرين على جهازك):** `workspace/{subject.language}/{mode_folder}/{subject.slug}/rendu/`  ",
            f"> 📄 **Files to Turn In (الملفات المطلوب إنشاؤها فقط):** `{req_files_str}`  ",
            f"> ⚙️ **Allowed Functions (الدوال المسموح بها):** `{allowed_funcs_str}`  ",
            "",
            f"**Language:** `{subject.language.upper()}`  ",
            f"**Track:** {subject.track}  ",
            f"**Difficulty:** {subject.difficulty}  ",
            f"**Time Limit:** {subject.time_limit_minutes} minutes  ",
            f"**Mode:** {mode.upper()}  ",
            "",
            "---",
            "",
            "## 📋 Description",
            "",
            clean_escape_sequences_in_text(subject.description),
            "",
        ]

        if subject.examples:
            lines.extend([
                "## 💡 Examples",
                "",
                "```",
            ])
            for ex in subject.examples:
                lines.append(ex.strip())
                lines.append("")
            lines.extend([
                "```",
                "",
            ])

        if subject.schema_sql:
            lines.extend([
                "## 🛠️ Setup Environment / Schema",
                "",
                clean_escape_sequences_in_text(subject.schema_sql).strip(),
                ""
            ])

        if subject.requirements:
            lines.extend([
                "## ✅ Requirements",
                "",
            ])
            for req in subject.requirements:
                lines.append(f"- {format_inline_escape(req)}")
            lines.append("")

        if subject.constraints:
            lines.extend([
                "## 🔒 Constraints",
                "",
            ])
            for con in subject.constraints:
                lines.append(f"- {format_inline_escape(con)}")
            lines.append("")

        is_exam = mode.lower() == "exam"

        if is_exam:
            lines.extend([
                "## ⚠️ Exam Mode Instructions",
                "> **OFFICIAL EXAM CHALLENGE**: No hints or method clues are provided.",
                "> Test scenarios are confidential and evaluated blindly by Moulinette upon submission.",
                "> Analyze the specification and execution examples to develop your solution independently.",
                "",
                "---",
                "",
                "> ⏱️ Code in **VS Code** or **Vim**, save your files, then run `gradme` in the terminal.",
            ])
        else:
            if subject.test_scenarios:
                lines.extend([
                    "## 🧪 Test Scenarios",
                    "",
                ])
                for ts in subject.test_scenarios:
                    marker = "🔴 Edge Case" if ts.edge_case else "🟢 Standard"
                    lines.append(f"### Test {ts.id} ({marker})")
                    lines.append(f"- **{format_inline_escape(ts.description)}**")
                    if ts.input_description:
                        lines.append(f"- Input: `{format_inline_escape(ts.input_description)}`")
                    if ts.expected_behavior:
                        lines.append(f"- Expected: {format_inline_escape(ts.expected_behavior)}")
                    lines.append("")

            if subject.hints:
                lines.extend([
                    "## 💡 Guided Hints (Training Dojo)",
                    "",
                ])
                for i, hint in enumerate(subject.hints, 1):
                    clean_h = strip_hint_prefix(format_inline_escape(hint))
                    lines.append(f"{i}. ||{clean_h}||")
                lines.append("")

            lines.extend([
                "---",
                "",
                "> 🏋️ **Training Dojo**: Test your code with edge cases, consult hints if stuck, and run `gradme` when ready.",
            ])

        return "\n".join(lines)

    @staticmethod
    def _render_subject_txt(subject: SubjectSchema, mode: str = "training") -> str:
        """Render a subject as a clean, highly readable plain text file (subject.txt)."""
        is_exam = mode.lower() == "exam"
        mode_folder = "Exam" if is_exam else "Training"
        req_files_str = ", ".join(subject.required_files) if subject.required_files else f"solution.{subject.language}"
        allowed_funcs_str = ", ".join(subject.allowed_functions) if subject.allowed_functions else "None"
        sep = "=" * 78
        sub_sep = "-" * 78

        lines = [
            sep,
            f"EXERCISE: {subject.title}",
            sep,
            f"Language          : {subject.language.upper()}",
            f"Mode              : {mode.upper()}",
            f"Difficulty        : {subject.difficulty}",
            f"Time Limit        : {subject.time_limit_minutes} minutes",
            f"Turn-in Directory : workspace/{subject.language}/{mode_folder}/{subject.slug}/rendu/",
            f"Files to Turn In   : {req_files_str}",
            f"Allowed Functions : {allowed_funcs_str}",
            sep,
            "",
            "DESCRIPTION",
            sub_sep,
            clean_escape_sequences_in_text(subject.description),
            "",
        ]

        if subject.examples:
            lines.extend([
                "▶ EXAMPLES",
                sub_sep,
            ])
            for ex in subject.examples:
                lines.append(f"  {ex.strip()}")
                lines.append("")
            lines.append("")

        if subject.schema_sql:
            formatted_sql = clean_escape_sequences_in_text(subject.schema_sql).strip()
            indented_schema = "\n".join("  " + line for line in formatted_sql.split("\n"))
            lines.extend([
                "▶ SETUP ENVIRONMENT / SCHEMA",
                sub_sep,
                indented_schema,
                "",
                ""
            ])

        if subject.requirements:
            lines.extend([
                "REQUIREMENTS",
                sub_sep,
            ])
            for req in subject.requirements:
                lines.append(f"  [+] {format_inline_escape(req)}")
            lines.append("")

        if subject.constraints:
            lines.extend([
                "CONSTRAINTS",
                sub_sep,
            ])
            for con in subject.constraints:
                lines.append(f"  [*] {format_inline_escape(con)}")
            lines.append("")

        if is_exam:
            lines.extend([
                "EXAM NOTICE",
                sub_sep,
                "  [!] OFFICIAL EXAM MODE: Zero hints provided.",
                "  [!] Test cases are confidential and evaluated blindly by Moulinette.",
                "  [!] Solve the assignment directly from the specification and examples.",
                ""
            ])
        else:
            if subject.test_scenarios:
                lines.extend([
                    "TEST SCENARIOS",
                    sub_sep,
                ])
                for ts in subject.test_scenarios:
                    marker = "[EDGE CASE]" if ts.edge_case else "[STANDARD]"
                    lines.append(f"Test #{ts.id} {marker}: {format_inline_escape(ts.description)}")
                    if ts.input_description:
                        lines.append(f"  Input    : {format_inline_escape(ts.input_description)}")
                    if ts.expected_behavior:
                        lines.append(f"  Expected : {format_inline_escape(ts.expected_behavior)}")
                    lines.append("")

            if subject.hints:
                lines.extend([
                    "HINTS (TRAINING DOJO GUIDED ASSISTANCE)",
                    sub_sep,
                ])
                for i, hint in enumerate(subject.hints, 1):
                    clean_h = strip_hint_prefix(format_inline_escape(hint))
                    lines.append(f"  Hint {i}: {clean_h}")
                lines.append("")

        lines.extend([
            sep,
            "WORKFLOW INSTRUCTIONS:",
            "  1. Open this exercise folder in your editor (VS Code, Vim, etc.):",
            f"     workspace/{subject.language}/{mode_folder}/{subject.slug}/rendu/",
            f"  2. Create the required file(s): {req_files_str}",
            f"  3. Respect Allowed Functions: {allowed_funcs_str}",
            "  4. Write and save your solution code.",
            "  5. In the Terminal Trainer, choose 'Submit Solution' to get AI evaluation.",
            sep,
        ])
        return "\n".join(lines)

