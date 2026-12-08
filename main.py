#!/usr/bin/env python3
"""
DEVGYM AI — Adaptive Terminal Dojo
2-mode trainer:
  [1] Start Training  — AI-adaptive infinite loop, level 0–99
  [2] Start Exam      — Timed strict exam session
Commands inside session: gradme · status · skip · finish · read · open
"""

import sys
import os
import re
import asyncio
import ctypes
import time
from datetime import datetime, timedelta
from typing import Optional, List

# ── Project root on sys.path ────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

# ── Force UTF-8 on Windows ─────────────────────────────────────
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

# ── Enable ANSI escape codes on Windows ────────────────────────
def _enable_ansi():
    if sys.platform == "win32":
        try:
            os.system("")
            k32 = ctypes.windll.kernel32
            h = k32.GetStdHandle(-11)
            m = ctypes.c_ulong()
            k32.GetConsoleMode(h, ctypes.byref(m))
            k32.SetConsoleMode(h, m.value | 0x0004)
        except Exception:
            pass

_enable_ansi()

# ── ANSI palette ────────────────────────────────────────────────
RST     = "\033[0m"
BOLD    = "\033[1m"
DIM     = "\033[2m"
GRAY    = "\033[90m"

RED     = "\033[31m"
GREEN   = "\033[32m"
YELLOW  = "\033[33m"
BLUE    = "\033[34m"
MAG     = "\033[35m"
CYAN    = "\033[36m"
WHITE   = "\033[37m"

BR      = "\033[1;31m"
BG_     = "\033[1;32m"
BY      = "\033[1;33m"
BB      = "\033[1;34m"
BM      = "\033[1;35m"
BC      = "\033[1;36m"
BW      = "\033[1;37m"

BG_GREEN = "\033[42;30m"
BG_RED   = "\033[41;37m"
BG_BLUE  = "\033[44;37m"
BG_YELLOW = "\033[43;30m"
BG_CYAN  = "\033[46;30m"
BG_MAGENTA = "\033[45;37m"

def cls():
    os.system('cls' if os.name == 'nt' else 'clear')

# ── Backend imports ─────────────────────────────────────────────
from app.config import settings
from app.workspace_manager import workspace_manager
from app.exam.subjects_catalog import SubjectStore, SubjectSchema
from app.exam.subject_generator import subject_generator, EXT_MAP
from app.exam.moulinette import moulinette
from app.ai_client import ai_client
from app.ai_config import AIConfig, PROVIDER_GEMINI, PROVIDER_LOCAL, PROVIDER_OPENAI
from app.database import init_db
from app.local_service import LocalServiceManager
from app.learning.student_profile import (
    ProfileManager, StudentProfile, get_level_title
)

profile_mgr = ProfileManager()
init_db()

# ═══════════════════════════════════════════════════════════════
#  Utility helpers
# ═══════════════════════════════════════════════════════════════

def _xp_bar(level: int, width: int = 20) -> str:
    """Render a compact XP progress bar for level 0–99."""
    filled = int(level / 99 * width)
    bar = f"{BG_}{'█' * filled}{RST}{GRAY}{'░' * (width - filled)}{RST}"
    return f"[{bar}] {BC}{level:02d}{RST}/99"


def _level_color(level: int) -> str:
    if level >= 70:
        return BM
    if level >= 30:
        return BC
    if level >= 15:
        return BY
    return BG_


async def _ai_badge() -> str:
    try:
        r = await ai_client.check_status()
        if r.get("online"):
            model = r.get("model", "ready")
            return f"{BG_}● ONLINE{RST} {GRAY}({model}){RST}"
    except Exception:
        pass
    return f"{BR}○ OFFLINE{RST}"


# ═══════════════════════════════════════════════════════════════
#  DevGym CLI
# ═══════════════════════════════════════════════════════════════

class DevGymCLI:
    def __init__(self):
        self.store = SubjectStore(workspace_manager.challenges_dir)
        self.lang: str = "c"
        self.profile: Optional[StudentProfile] = None
        self.current_exercise: Optional[SubjectSchema] = None
        self.unlocked_hints_count: int = 0

    # ── Banner ──────────────────────────────────────────────────
    def banner(self):
        print(f"""
{BC}  ██████╗ ███████╗██╗   ██╗ ██████╗ ██╗   ██╗███╗   ███╗     █████╗ ██╗
  ██╔══██╗██╔════╝██║   ██║██╔════╝ ╚██╗ ██╔╝████╗ ████║    ██╔══██╗██║
  ██║  ██║█████╗  ██║   ██║██║  ███╗ ╚████╔╝ ██╔████╔██║    ███████║██║
  ██║  ██║██╔══╝  ╚██╗ ██╔╝██║   ██║  ╚██╔╝  ██║╚██╔╝██║    ██╔══██║██║
  ██████╔╝███████╗ ╚████╔╝ ╚██████╔╝   ██║   ██║ ╚═╝ ██║    ██║  ██║██║
  ╚═════╝ ╚══════╝  ╚═══╝   ╚═════╝    ╚═╝   ╚═╝     ╚═╝    ╚═╝  ╚═╝╚═╝{RST}
{BW}             TERMINAL DOJO — AI-POWERED DEVGYM v{settings.app_version}{RST}
{GRAY}       Code in VS Code / Vim • Read subject.txt • Grade via AI{RST}
""")

    # ── Language picker ─────────────────────────────────────────
    def pick_language(self) -> str:
        cls()
        self.banner()
        print(f"{BY}╔══════════════════════════════════════════════════════════════════════╗{RST}")
        print(f"{BY}║  SELECT YOUR PROGRAMMING LANGUAGE                                   ║{RST}")
        print(f"{BY}╚══════════════════════════════════════════════════════════════════════╝{RST}\n")

        langs = [
            ("c",          "C",             "Systems Programming, Pointers, Memory"),
            ("cpp",        "C++",           "Modern C++17/20, Smart Pointers, STL, RAII"),
            ("java",       "Java",          "Object-Oriented, Classes, JVM, Enterprise"),
            ("python",     "Python",        "Algorithms, Problem Solving, Clean Code"),
            ("algo",       "Algorithmique", "Logic, Data Structures, Complexity, Math"),
            ("javascript", "JavaScript",    "Async, Closures, Event Loop, Modern ES6+"),
            ("typescript", "TypeScript",    "Static Types, Interfaces, Generics, OOP"),
            ("php",        "PHP",           "Modern PHP 8+, Arrays, OOP, Backend APIs"),
            ("laravel",    "Laravel",       "Eloquent ORM, MVC, Routing, Blade, Middleware"),
            ("react",      "React",         "Modern UI, Hooks, State, Props, Components"),
            ("jquery",     "jQuery",        "DOM Traversal, Events, Animations, AJAX"),
            ("mysql",      "MySQL / SQL",   "Queries, Joins, Aggregations, Schema Design"),
            ("web",        "Web (HTML/CSS)","Semantic HTML5, CSS Grid / Flexbox, Layouts"),
        ]

        for i, (code, name, desc) in enumerate(langs, 1):
            # Show existing level next to each language
            try:
                p = profile_mgr.load_profile(code)
                lvl_str = f" {GRAY}[Lv {p.level:02d}]{RST}"
            except Exception:
                lvl_str = ""
            print(f"  {BC}[{i}]{RST} {BW}{name:<16}{RST}{lvl_str} {GRAY}{desc}{RST}")

        print(f"  {BR}[0]{RST} {WHITE}Exit{RST}\n")

        while True:
            c = input(f"{BY}Choose [1-{len(langs)}]: {RST}").strip()
            if c == "0":
                print(f"\n{GREEN}Goodbye! Happy coding.{RST}")
                sys.exit(0)
            if c.isdigit() and 1 <= int(c) <= len(langs):
                chosen = langs[int(c) - 1][0]
                workspace_manager.ensure_language_workspace(chosen)
                self.lang = chosen
                self.profile = profile_mgr.load_profile(chosen)
                self._auto_load_exercise()
                return chosen
            print(f"{RED}Invalid.{RST}")

    def _auto_load_exercise(self):
        """If there's an in-progress exercise in the profile, reload it."""
        if self.profile and self.profile.current_exercise:
            # Reset started_at to now so the timer doesn't include offline time
            self.profile.current_exercise.started_at = datetime.utcnow().isoformat()
            profile_mgr.save_profile(self.profile)
            
            slug = self.profile.current_exercise.slug
            subj = self.store.load(slug, language=self.lang,
                                   workspace_dir=workspace_manager.workspace_dir)
            if subj:
                self.current_exercise = subj
                return
        # Otherwise try latest on disk
        subs = self.store.list_by_language(self.lang, workspace_manager.workspace_dir)
        self.current_exercise = subs[0] if subs else None

    # ── AI Configuration ────────────────────────────────────────
    async def configure_ai(self, first_run: bool = False):
        while True:
            cls()
            self.banner()
            cfg = AIConfig.load()
            print(f"{GRAY}──────────────────────────────────────────────────────────────────────{RST}")
            if first_run:
                print(f"  {BY}⚡ AI Setup Required{RST}")
                print(f"  {GRAY}No local AI service was detected. Choose how to connect DevGym AI:{RST}")
            else:
                print(f"  {BC}⚙️  AI Provider Settings{RST}  {GRAY}(Current: {cfg.display_name()}){RST}")
            print(f"{GRAY}──────────────────────────────────────────────────────────────────────{RST}\n")

            print(f"  {BC}[1]{RST} {BW}Local AI{RST}  {GRAY}(LM Studio / Ollama / Local API){RST}")
            print(f"  {BC}[2]{RST} {BW}OpenAI / Groq / Compatible API{RST}")
            print(f"  {BC}[3]{RST} {BW}Google Gemini API{RST}")
            cancel_lbl = "Skip for now" if first_run else "Back"
            print(f"  {BR}[0]{RST} {WHITE}{cancel_lbl}{RST}\n")

            choice = input(f"{BY}Select AI Provider [1-3 / 0]: {RST}").strip()
            if choice == "0":
                return

            new_cfg = AIConfig()
            if choice == "1":
                new_cfg.provider_type = PROVIDER_LOCAL
                default_url = cfg.base_url if cfg.provider_type == PROVIDER_LOCAL and cfg.base_url else "http://127.0.0.1:1234"
                url = input(f"  {BW}Base URL{RST} [{default_url}]: ").strip()
                new_cfg.base_url = url or default_url
                model = input(f"  {BW}Model (optional){RST} [{cfg.model or 'local-model'}]: ").strip()
                new_cfg.model = model or (cfg.model if cfg.provider_type == PROVIDER_LOCAL else "")
            elif choice == "2":
                new_cfg.provider_type = PROVIDER_OPENAI
                default_url = cfg.base_url if cfg.provider_type == PROVIDER_OPENAI and cfg.base_url else "https://api.openai.com"
                url = input(f"  {BW}Base URL{RST} [{default_url}]: ").strip()
                new_cfg.base_url = url or default_url
                key = input(f"  {BW}API Key{RST}: ").strip()
                if not key:
                    input(f"\n{RED}API Key is required. Press Enter...{RST}")
                    continue
                new_cfg.api_key = key
                default_model = cfg.model if cfg.provider_type == PROVIDER_OPENAI and cfg.model else "gpt-4o-mini"
                model = input(f"  {BW}Model{RST} [{default_model}]: ").strip()
                new_cfg.model = model or default_model
            elif choice == "3":
                new_cfg.provider_type = PROVIDER_GEMINI
                key = input(f"  {BW}Gemini API Key{RST}: ").strip()
                if not key:
                    input(f"\n{RED}API Key is required. Press Enter...{RST}")
                    continue
                new_cfg.api_key = key
                default_model = cfg.model if cfg.provider_type == PROVIDER_GEMINI and cfg.model else "gemini-1.5-flash"
                model = input(f"  {BW}Model{RST} [{default_model}]: ").strip()
                new_cfg.model = model or default_model
            else:
                input(f"\n{RED}Invalid option. Press Enter...{RST}")
                continue

            print(f"\n{GRAY}Testing connection...{RST}")
            ok, msg = await ai_client.test_connection(new_cfg)
            if ok:
                new_cfg.save()
                ai_client.reload_config()
                print(f"{BG_}✔ {msg}{RST}")
                input(f"\n{GRAY}Settings saved! Press Enter to continue...{RST}")
                return
            else:
                print(f"{BR}✘ {msg}{RST}")
                save_anyway = input(f"{BY}Save anyway? [y/N]: {RST}").strip().lower()
                if save_anyway == "y":
                    new_cfg.save()
                    ai_client.reload_config()
                    return

    # ── Main menu ───────────────────────────────────────────────
    async def run(self):
        has_bundled_sidecar = LocalServiceManager.find_executable() is not None
        port_already_up = LocalServiceManager._is_port_open(
            LocalServiceManager.DEFAULT_HOST, LocalServiceManager.DEFAULT_PORT
        )
        if not has_bundled_sidecar and not port_already_up and not AIConfig.exists():
            await self.configure_ai(first_run=True)

        self.pick_language()

        while True:
            cls()
            self.banner()
            ai_st = await _ai_badge()

            lc = _level_color(self.profile.level)

            print(f"{GRAY}──────────────────────────────────────────────────────────────────────{RST}")
            print(f"  {BW}Language :{RST} {BC}{self.lang.upper()}{RST}  |  {BW}AI :{RST} {ai_st}")
            print(f"  {BW}Level    :{RST} {lc}{self.profile.level:02d}/99{RST}  {GRAY}({self.profile.level_title}){RST}")
            print(f"  {BW}Progress :{RST} {_xp_bar(self.profile.level)}")
            print(f"  {BW}Stats    :{RST} {GREEN}Passed {self.profile.exercises_passed}{RST} | {RED}Failed {self.profile.exercises_failed}{RST} | {GRAY}Total {self.profile.exercises_completed}{RST}")
            if self.profile.weaknesses:
                recent_w = ", ".join(self.profile.weaknesses[-3:])
                print(f"  {BW}Weak pts :{RST} {YELLOW}{recent_w}{RST}")
            print(f"{GRAY}──────────────────────────────────────────────────────────────────────{RST}\n")

            print(f"  {BC}[1]{RST} {BW}🏋️  Start Training{RST}   {GRAY}(Adaptive AI loop — level up!){RST}")
            print(f"  {BC}[2]{RST} {BW}⏱️  Start Exam{RST}       {GRAY}(Timed strict test){RST}")
            print(f"  {BC}[3]{RST} {BW}🌐  Change Language{RST}")
            print(f"  {BC}[4]{RST} {BW}⚙️  AI Settings{RST}")
            print(f"  {BR}[0]{RST} {BW}❌  Exit{RST}\n")

            c = input(f"{BY}DevGym [{self.lang}] > {RST}").strip()
            if c == "1":
                await self.training_session()
            elif c == "2":
                await self.exam_session()
            elif c == "3":
                self.pick_language()
            elif c == "4":
                await self.configure_ai(first_run=False)
            elif c == "0":
                print(f"\n{BG_}Session saved. Keep coding!{RST}\n")
                break
            else:
                input(f"\n{RED}Invalid. Press Enter...{RST}")

    # ═══════════════════════════════════════════════════════════
    #  TRAINING SESSION
    # ═══════════════════════════════════════════════════════════

    async def training_session(self):
        cls()
        print(f"\n{BC}══════════════════════════════════════════════════════════════════════{RST}")
        print(f"  {BW}🏋️  TRAINING SESSION — {self.lang.upper()}{RST}")
        print(f"  {GRAY}Level {self.profile.level:02d}/99 • {self.profile.level_title}{RST}")
        print(f"{BC}══════════════════════════════════════════════════════════════════════{RST}\n")

        print(f"  {BW}Commands during training:{RST}")
        print(f"  {BC}gradme{RST}  — Submit your solution for AI grading")
        print(f"  {BC}status{RST}  — Show current exercise info, timer, attempts")
        print(f"  {BC}hint{RST}    — Reveal progressive educational hint")
        print(f"  {BC}read{RST}    — Display subject.txt in terminal")
        print(f"  {BC}open{RST}    — Open exercise folder in VS Code / Explorer")
        print(f"  {BC}skip{RST}    — Skip exercise (counts as failure)")
        print(f"  {BC}finish{RST}  — End session and return to menu")
        print(f"{GRAY}──────────────────────────────────────────────────────────────────────{RST}\n")

        # Check if there's an in-progress exercise
        if self.profile.current_exercise and self.current_exercise:
            print(f"{BY}⏳ Resuming in-progress exercise: {BW}{self.current_exercise.title}{RST}")
            print(f"   {GRAY}Attempts so far: {self.profile.current_exercise.attempts}{RST}\n")
            cont = input(f"{BY}Continue this exercise? [Y/n]: {RST}").strip().lower()
            if cont in ("n", "no"):
                # Skip it
                self.profile.skip_exercise("Student chose to skip on resume")
                profile_mgr.save_profile(self.profile)
                self.current_exercise = None
        else:
            self.current_exercise = None

        self.unlocked_hints_count = 0
        session_start = time.time()
        exercises_this_session = 0

        while True:
            # Generate new exercise if none active
            if not self.current_exercise:
                print(f"\n{BY}Ready for the next exercise?{RST}")
                print(f"{GRAY}Type a focus area (e.g., 'loops', 'arrays') or press Enter to let AI choose.{RST}")
                user_focus = input(f"{BY}Focus [or 'n' to exit]: {RST}").strip()
                
                if user_focus.lower() in ("n", "no", "exit", "quit"):
                    break
                
                focus_area = user_focus if user_focus else None

                print(f"\n{BC}⚡ AI is generating an exercise for Level {self.profile.level:02d}...{RST}")
                if focus_area:
                    print(f"{GRAY}Focusing on: {focus_area}...{RST}\n")
                else:
                    print(f"{GRAY}Analyzing your weaknesses and adapting difficulty...{RST}\n")
                try:
                    self.current_exercise = await self._generate_adaptive_exercise(focus_area)
                    self.unlocked_hints_count = 0
                    exercises_this_session += 1
                except Exception as e:
                    print(f"\n{BR}❌ Generation failed: {e}{RST}")
                    print(f"{YELLOW}Please check your internet connection or verify that your API is running and accessible.{RST}")
                    input(f"\n{GRAY}Press Enter...{RST}")
                    continue

            # Show exercise info
            self._print_exercise_header()

            # Interactive command loop
            should_continue = await self._training_command_loop()
            if not should_continue:
                break

        # Session summary
        elapsed = int(time.time() - session_start)
        self._print_session_summary(exercises_this_session, elapsed)

    async def _generate_adaptive_exercise(self, focus_area: Optional[str] = None) -> SubjectSchema:
        """Generate an exercise adapted to current student level and weaknesses."""
        # Build topic hint from weaknesses
        topic = focus_area
        if not topic and self.profile.weaknesses and self.profile.exercises_failed > 0:
            # Focus on recent weakness for reinforcement
            topic = self.profile.weaknesses[-1]
            # Strip "difficulty at level X" meta-tags — extract real concept if present
            if topic.startswith("difficulty at level"):
                topic = None

        # Map level to difficulty for the AI
        level = self.profile.level
        if level <= 10:
            diff = "Easy"
        elif level <= 30:
            diff = "Medium"
        elif level <= 60:
            diff = "Hard"
        else:
            diff = "Expert"

        # If last exercise was failed/skipped, ease off
        if self.profile.history:
            last = self.profile.history[-1]
            if last.status in ("FAIL", "SKIPPED"):
                # Drop one tier
                tier_down = {"Medium": "Easy", "Hard": "Medium", "Expert": "Hard"}
                diff = tier_down.get(diff, diff)

        # Build AI context about student
        ai_context = self.profile.get_ai_context()

        # Generate exercise with student context for adaptive difficulty in Training mode
        result = await subject_generator.generate(
            language=self.lang,
            difficulty=diff,
            topic=topic,
            student_context=ai_context,
            mode="training",
            student_level=self.profile.level
        )
        subj_data = result["subject"]
        subj = SubjectSchema(**subj_data)
        self.current_exercise = subj

        # Register in profile
        self.profile.start_exercise(
            slug=subj.slug,
            title=subj.title,
            time_limit_minutes=subj.time_limit_minutes,
            mode="TRAINING"
        )
        profile_mgr.save_profile(self.profile)

        return subj

    def _print_exercise_header(self):
        """Display the current exercise card in terminal."""
        ex = self.current_exercise
        if not ex:
            return

        req = ", ".join(ex.required_files) if ex.required_files else f"solution.{EXT_MAP.get(self.lang, self.lang)}"
        af = ", ".join(ex.allowed_functions) if getattr(ex, 'allowed_functions', None) else "All"
        folder_path = workspace_manager.get_exercise_dir(self.lang, ex.slug)
        rel_folder = os.path.relpath(folder_path, workspace_manager.workspace_dir).replace("\\", "/") + "/"

        is_exam = self.profile and self.profile.current_exercise and self.profile.current_exercise.mode.upper() == "EXAM"
        
        print(f"\n{BC}══════════════════════════════════════════════════════════════════════{RST}")
        print(f"  {BW}📝 {ex.title}{RST}")
        print(f"{BC}══════════════════════════════════════════════════════════════════════{RST}")
        print(f"  {BW}Difficulty      :{RST} {MAG}{ex.difficulty}{RST}")
        
        if is_exam:
            print(f"  {BW}Time Limit      :{RST} {YELLOW}{ex.time_limit_minutes} min (STRICT){RST}")
        else:
            print(f"  {BW}Est. Time       :{RST} {YELLOW}{ex.time_limit_minutes} min {GRAY}(No strict limit in Training){RST}")
        print(f"  {BW}Files to turn in:{RST} {BY}{req}{RST}")
        print(f"  {BW}Allowed Funcs   :{RST} {BC}{af}{RST}")
        print(f"  {BW}Folder          :{RST} {CYAN}workspace/{rel_folder}{RST}")
        print(f"  {BW}Subject File    :{RST} {CYAN}workspace/{rel_folder}subject/subject.txt{RST}")
        print(f"{GRAY}──────────────────────────────────────────────────────────────────────{RST}")
        print(f"  {GRAY}Open the folder, read subject/subject.txt, write your code in rendu/, then type {BC}gradme{RST}")
        print()

    async def _training_command_loop(self) -> bool:
        """
        Interactive prompt for training session.
        Returns True to continue generating next exercise, False to exit session.
        """
        while True:
            slug_label = self.current_exercise.slug if self.current_exercise else "..."
            attempts = self.profile.current_exercise.attempts if self.profile.current_exercise else 0
            prompt_str = f"{BY}[Training Lv{self.profile.level:02d}] {GRAY}({slug_label}) {GRAY}att:{attempts}{RST} > "

            try:
                cmd = input(prompt_str).strip().lower()
            except (KeyboardInterrupt, EOFError):
                return False

            if cmd in ("gradme", "submit", "grade"):
                result = await self._do_gradme()
                if result == "PASS":
                    # Exercise passed — ask to continue
                    cont = input(f"\n{BY}Proceed to next exercise? [Y/n]: {RST}").strip().lower()
                    if cont in ("n", "no"):
                        return False
                    self.current_exercise = None
                    return True
                # FAIL — loop continues, student tries again

            elif cmd == "status":
                self._do_status()

            elif cmd == "skip":
                confirm = input(f"{YELLOW}Skip this exercise? It counts as a failure. [y/N]: {RST}").strip().lower()
                if confirm in ("y", "yes"):
                    self.profile.skip_exercise("Student skipped")
                    profile_mgr.save_profile(self.profile)
                    print(f"{YELLOW}⏭️  Exercise skipped. AI will adapt next challenge.{RST}")
                    self.current_exercise = None
                    return True

            elif cmd in ("finish", "quit"):
                confirm = input(f"{YELLOW}End training session? [y/N]: {RST}").strip().lower()
                if confirm in ("y", "yes"):
                    return False

            elif cmd == "read":
                self._do_read_subject()

            elif cmd in ("open", "code"):
                self._do_open_folder()

            elif cmd in ("files", "paths", "links"):
                self._do_show_paths()

            elif cmd == "hint":
                self._do_show_hint()

            elif cmd == "help":
                print(f"\n  {BC}gradme{RST} — Submit for grading  |  {BC}status{RST} — Current info")
                print(f"  {BC}hint{RST}   — Reveal hint         |  {BC}read{RST}   — View subject.txt")
                print(f"  {BC}open{RST}   — Open folder         |  {BC}skip{RST}   — Skip exercise")
                print(f"  {BC}files{RST}  — Show file paths     |  {BC}finish{RST} — End session\n")

            elif cmd:
                print(f"{GRAY}Unknown command. Type {BC}help{GRAY} for available commands.{RST}")

    async def _do_gradme(self) -> str:
        """Submit current exercise for AI grading. Returns 'PASS' or 'FAIL'."""
        if not self.current_exercise:
            print(f"{RED}No active exercise.{RST}")
            return "FAIL"

        ex = self.current_exercise
        req_files = ex.required_files or [f"solution.{self.lang}"]
        file_check = workspace_manager.check_exercise_files(self.lang, ex.slug, req_files)

        if not file_check["all_present"]:
            missing = [f["filename"] for f in file_check["files"] if not f["exists"]]
            print(f"\n{BR}❌ MISSING FILES — Cannot grade{RST}")
            for m in missing:
                print(f"  {RED}• {m}{RST}")
            print(f"\n{YELLOW}Create them in: workspace/{self.lang}/Exam/{ex.slug}/{RST}")
            return "FAIL"

        print(f"\n{BC}⚡ Submitting to AI evaluator...{RST}")
        print(f"{GRAY}Reading files from disk & calling AI-API...{RST}\n")

        try:
            result = await moulinette.evaluate_submission(
                session_id="training_session",
                subject_slug=ex.slug,
                language=self.lang,
                subject=ex
            )

            self._print_grade_report(result)

            passed = result.grade >= 75

            # Extract weaknesses from feedback
            weaknesses = []
            if hasattr(result, "moulinette_output") and result.moulinette_output:
                # Try to extract from test failures
                for t in result.test_results:
                    if not t.passed and t.output:
                        weaknesses.append(t.output[:60])

            self.profile.record_attempt(
                grade=result.grade,
                passed=passed,
                feedback_weaknesses=weaknesses if not passed else None
            )
            profile_mgr.save_profile(self.profile)

            if passed:
                print(f"\n{BG_GREEN} ✔ TRAINING EXERCISE PASSED! {RST}")
                print(f"  {BW}Recorded  :{RST} {GREEN}Saved to Training History DB{RST}")
                print(f"  {BW}Completed :{RST} {self.profile.exercises_passed} training challenges passed")
                print(f"  {YELLOW}💡 Note: XP & Official Level Up are earned only in Exams!{RST}")
                return "PASS"
            else:
                att = self.profile.current_exercise.attempts if self.profile.current_exercise else "?"
                print(f"\n{BG_RED} ✗ NOT YET — Keep trying! {RST}")
                print(f"  {GRAY}Attempts so far: {att}{RST}")
                return "FAIL"

        except Exception as e:
            print(f"\n{BR}❌ Grading error: {e}{RST}")
            return "FAIL"

    def _print_grade_report(self, res):
        """Render colored grading report."""
        print(f"{BC}══════════════════════════════════════════════════════════════════════{RST}")
        print(f"  {BW}🏋️ DEVGYM AI — EVALUATION REPORT{RST}")
        print(f"{BC}══════════════════════════════════════════════════════════════════════{RST}")

        grade = res.grade
        if grade >= 75:
            badge = f"{BG_GREEN} {grade}/100 PASS {RST}"
        else:
            badge = f"{BG_RED} {grade}/100 FAIL {RST}"

        print(f"  Grade: {badge}  |  Tests: {res.passed_count}/{res.total_count}\n")

        print(f"{GRAY}  ── TEST MATRIX ─────────────────────────────────────────────────{RST}")
        for t in res.test_results:
            if t.passed:
                print(f"  {BG_}✓ PASS{RST}  {WHITE}{t.description}{RST}")
                if t.output and t.output not in ("PASS", "OK"):
                    print(f"         {GRAY}↳ {t.output}{RST}")
            else:
                print(f"  {BR}✗ FAIL{RST}  {WHITE}{t.description}{RST}")
                if t.output:
                    print(f"         {RED}↳ {t.output}{RST}")
                if t.error:
                    print(f"         {YELLOW}↳ {t.error}{RST}")
        print(f"{GRAY}  ────────────────────────────────────────────────────────────────{RST}")

        # Coach feedback
        if hasattr(res, "moulinette_output") and res.moulinette_output:
            if "AI COACH FEEDBACK" in res.moulinette_output:
                section = res.moulinette_output.split("AI COACH FEEDBACK & RECOMMENDATIONS")[-1].split("=" * 78)[0]
                print(f"\n{BM}💡 AI COACH:{RST}")
                for line in section.strip().splitlines():
                    if line.strip().startswith("•"):
                        print(f"  {BC}{line.strip()}{RST}")

        print(f"{BC}══════════════════════════════════════════════════════════════════════{RST}")

    def _do_status(self):
        """Show current exercise status."""
        print(f"\n{BC}── STATUS ────────────────────────────────────────────────────────{RST}")
        print(f"  {BW}Language  :{RST} {BC}{self.lang.upper()}{RST}")
        print(f"  {BW}Level     :{RST} {_level_color(self.profile.level)}{self.profile.level:02d}/99{RST} ({self.profile.level_title})")
        print(f"  {BW}Progress  :{RST} {_xp_bar(self.profile.level)}")

        if self.current_exercise:
            ex = self.current_exercise
            pe = self.profile.current_exercise
            att = pe.attempts if pe else 0
            print(f"  {BW}Exercise  :{RST} {BW}{ex.title}{RST} {GRAY}[{ex.slug}]{RST}")
            print(f"  {BW}Difficulty:{RST} {MAG}{ex.difficulty}{RST}")
            print(f"  {BW}Attempts  :{RST} {YELLOW}{att}{RST}")

            # Time elapsed
            if pe and pe.started_at:
                try:
                    started = datetime.fromisoformat(pe.started_at)
                    elapsed = datetime.utcnow() - started
                    mins = int(elapsed.total_seconds() / 60)
                    limit = ex.time_limit_minutes
                    remaining = max(0, limit - mins)
                    is_exam = pe.mode.upper() == "EXAM"
                    if is_exam:
                        if remaining > 0:
                            print(f"  {BW}Time      :{RST} {GREEN}{mins} min elapsed{RST} / {YELLOW}{remaining} min remaining{RST}")
                        else:
                            print(f"  {BW}Time      :{RST} {RED}{mins} min elapsed (over time limit!){RST}")
                    else:
                        print(f"  {BW}Time      :{RST} {GREEN}{mins} min elapsed{RST} {GRAY}(Take your time, this is Training){RST}")
                except Exception:
                    pass

            # File check
            req = ex.required_files or [f"solution.{self.lang}"]
            fc = workspace_manager.check_exercise_files(self.lang, ex.slug, req)
            for f in fc["files"]:
                if f["exists"]:
                    print(f"  {BG_}[FOUND]{RST}   {WHITE}{f['filename']}{RST} ({f['size_bytes']} bytes)")
                else:
                    print(f"  {BR}[MISSING]{RST} {WHITE}{f['filename']}{RST}")

        if self.profile.weaknesses:
            print(f"  {BW}Weaknesses:{RST} {YELLOW}{', '.join(self.profile.weaknesses[-4:])}{RST}")

        print(f"  {BW}Stats     :{RST} {GREEN}Passed {self.profile.exercises_passed}{RST} | {RED}Failed {self.profile.exercises_failed}{RST}")
        print(f"{GRAY}──────────────────────────────────────────────────────────────────{RST}\n")

    def _do_show_hint(self):
        """Reveal progressive educational hints one by one in Training Mode."""
        if not self.current_exercise:
            print(f"{RED}No active exercise.{RST}")
            return

        hints = self.current_exercise.hints or []
        if not hints:
            print(f"\n{YELLOW}💡 No guided hints available for this challenge.{RST}\n")
            return

        total_hints = len(hints)
        if self.unlocked_hints_count < total_hints:
            self.unlocked_hints_count += 1
            hint_text = hints[self.unlocked_hints_count - 1]
            print(f"\n{BC}══════════════════════════════════════════════════════════════════════{RST}")
            print(f"  {BG_CYAN} 💡 TRAINING HINT {self.unlocked_hints_count}/{total_hints} {RST}")
            print(f"{BC}══════════════════════════════════════════════════════════════════════{RST}")
            print(f"  {WHITE}{hint_text}{RST}\n")
            if self.unlocked_hints_count < total_hints:
                print(f"  {GRAY}Type {BC}hint{GRAY} again to unlock hint {self.unlocked_hints_count + 1}/{total_hints}.{RST}\n")
            else:
                print(f"  {GREEN}✔ All {total_hints} hints for this exercise are unlocked!{RST}\n")
        else:
            print(f"\n{BC}══════════════════════════════════════════════════════════════════════{RST}")
            print(f"  {BG_CYAN} 💡 ALL UNLOCKED HINTS ({total_hints}/{total_hints}) {RST}")
            print(f"{BC}══════════════════════════════════════════════════════════════════════{RST}")
            for i, h in enumerate(hints, 1):
                clean_h = re.sub(r'^(?:Hint\s*\d*[:\-.]?\s*|\d+[\.\)\-:]\s*)', '', h.strip(), flags=re.IGNORECASE).strip()
                print(f"  {BW}Hint {i}:{RST} {WHITE}{clean_h}{RST}")
            print()

    def _do_read_subject(self):
        """Display subject.txt in terminal with colors."""
        if not self.current_exercise:
            print(f"{RED}No active exercise.{RST}")
            return

        folder = workspace_manager.get_exercise_dir(self.lang, self.current_exercise.slug)
        txt_path = os.path.join(folder, "subject", "subject.txt")

        cls()
        print(f"{BC}══════════════════════════════════════════════════════════════════════{RST}")
        print(f"  {BW}SUBJECT: {self.current_exercise.title}{RST}")
        print(f"{BC}══════════════════════════════════════════════════════════════════════{RST}\n")

        if os.path.exists(txt_path):
            with open(txt_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()

            # Clean any stray zero-width chars or diaeresis
            content = re.sub(r'[\u200b\ufeff\xa0\u200e\u200f¨]', '', content)

            in_examples = False
            for line in content.splitlines():
                if line.startswith("="):
                    print(f"{BC}{line}{RST}")
                elif line.startswith("-"):
                    print(f"{GRAY}{line}{RST}")
                elif line.startswith("EXERCISE:"):
                    print(f"{BG_}{line}{RST}")
                elif line.startswith("Files to Turn In"):
                    print(f"{BW}Files to Turn In   :{RST} {BY}{line[20:]}{RST}")
                elif line.startswith("Allowed Functions"):
                    print(f"{BW}Allowed Functions :{RST} {BC}{line[20:]}{RST}")
                elif line == "EXAM NOTICE":
                    print(f"\n{BG_RED} ▶ EXAM NOTICE (STRICT RULES) {RST}")
                    in_examples = False
                elif line == "HINTS (TRAINING DOJO GUIDED ASSISTANCE)":
                    print(f"\n{BG_CYAN} ▶ HINTS (TRAINING DOJO GUIDED ASSISTANCE) {RST}")
                    in_examples = False
                elif line == "TEST SCENARIOS":
                    print(f"\n{BG_MAGENTA} ▶ TEST SCENARIOS (TRAINING MODE) {RST}")
                    in_examples = False
                elif line in ("DESCRIPTION", "EXAMPLES", "REQUIREMENTS", "CONSTRAINTS",
                              "HINTS", "WORKFLOW INSTRUCTIONS:"):
                    print(f"\n{BY}▶ {line}{RST}")
                    in_examples = (line == "EXAMPLES")
                elif in_examples:
                    trimmed = line.strip()
                    if trimmed.startswith("$>"):
                        print(f"  {BC}{trimmed}{RST}")
                    elif trimmed.startswith(">"):
                        print(f"  {BC}$> {trimmed.lstrip('> ').strip()}{RST}")
                    elif trimmed == "":
                        print()
                    else:
                        print(f"  {WHITE}{trimmed}{RST}")
                elif line.startswith("$>"):
                    print(f"  {BC}{line}{RST}")
                elif line.startswith("  [!]"):
                    print(f"  {BR}[!]{RST} {YELLOW}{line[5:]}{RST}")
                elif line.startswith("  [+]"):
                    print(f"  {GREEN}[+]{RST}{WHITE}{line[5:]}{RST}")
                elif line.startswith("  [*]"):
                    print(f"  {YELLOW}[*]{RST}{WHITE}{line[5:]}{RST}")
                elif "Test #" in line:
                    print(f"  {BM}{line}{RST}")
                elif line.strip().startswith("Hint "):
                    clean_line = re.sub(r'^Hint\s*(\d+)\s*:\s*(?:Hint\s*\1\s*:\s*)+', r'Hint \1: ', line.strip(), flags=re.IGNORECASE)
                    print(f"  {BC}💡 {clean_line}{RST}")
                else:
                    print(line)
        else:
            print(f"{RED}subject.txt not found at: {txt_path}{RST}")

        print(f"\n{BC}══════════════════════════════════════════════════════════════════════{RST}")
        input(f"{GRAY}Press Enter to continue...{RST}")

    def _do_open_folder(self):
        """Open exercise folder in VS Code or Explorer."""
        if self.current_exercise:
            target = workspace_manager.get_exercise_dir(self.lang, self.current_exercise.slug)
        else:
            target = workspace_manager.get_training_dir(self.lang)

        res = workspace_manager.open_editor(target)
        print(f"{BG_}✔ {res.get('message', 'Opened folder')}{RST}")

    def _do_show_paths(self):
        """Show absolute paths for all files required for submission."""
        if not self.current_exercise:
            print(f"{RED}No active exercise.{RST}")
            return

        folder = workspace_manager.get_exercise_dir(self.lang, self.current_exercise.slug)
        rendu_folder = os.path.join(folder, "rendu")
        req_files = self.current_exercise.required_files or [f"solution.{EXT_MAP.get(workspace_manager.normalize_language(self.lang), self.lang)}"]
        
        print(f"\n{BC}══════════════════════════════════════════════════════════════════════{RST}")
        print(f"  {BW}📁 REQUIRED FILES FOR SUBMISSION{RST}")
        print(f"{BC}══════════════════════════════════════════════════════════════════════{RST}")
        for req in req_files:
            abs_path = os.path.abspath(os.path.join(rendu_folder, req))
            print(f"  {GREEN}{abs_path}{RST}")
        print(f"{BC}══════════════════════════════════════════════════════════════════════{RST}\n")

    def _print_session_summary(self, count: int, elapsed_secs: int):
        """Print training session summary on finish."""
        mins = elapsed_secs // 60
        secs = elapsed_secs % 60

        print(f"\n{BC}══════════════════════════════════════════════════════════════════════{RST}")
        print(f"  {BW}🏋️  TRAINING SESSION COMPLETE{RST}")
        print(f"{BC}══════════════════════════════════════════════════════════════════════{RST}")
        print(f"  {BW}Language     :{RST} {BC}{self.lang.upper()}{RST}")
        print(f"  {BW}Duration     :{RST} {YELLOW}{mins}m {secs}s{RST}")
        print(f"  {BW}Exercises    :{RST} {WHITE}{count}{RST}")
        print(f"  {BW}Current Level:{RST} {_level_color(self.profile.level)}{self.profile.level:02d}/99{RST} ({self.profile.level_title})")
        print(f"  {BW}Progress     :{RST} {_xp_bar(self.profile.level)}")
        print(f"  {BW}Total Passed :{RST} {GREEN}{self.profile.exercises_passed}{RST}")
        print(f"  {BW}Total Failed :{RST} {RED}{self.profile.exercises_failed}{RST}")
        print(f"{BC}══════════════════════════════════════════════════════════════════════{RST}")
        input(f"\n{GRAY}Press Enter to return to menu...{RST}")

    # ═══════════════════════════════════════════════════════════
    #  EXAM SESSION — 10 exercises, Validation at 30/100 XP
    # ═══════════════════════════════════════════════════════════

    EXAM_TOTAL_EXERCISES = 10
    EXAM_XP_PER_EXERCISE = 10       # max 100 XP
    EXAM_VALIDATION_THRESHOLD = 30  # need 30 XP (3 passes) to validate

    async def exam_session(self):
        cls()
        print(f"\n{BR}══════════════════════════════════════════════════════════════════════{RST}")
        print(f"  {BW}⏱️  EXAM MODE — {self.lang.upper()}{RST}")
        print(f"{BR}══════════════════════════════════════════════════════════════════════{RST}")
        print(f"  {GRAY}10 exercises in sequence. Pass at least 3 to validate.{RST}")
        print(f"  {GRAY}Validation = 30/100 XP. Fail validation = all exam XP lost.{RST}")
        print(f"{BR}──────────────────────────────────────────────────────────────────────{RST}\n")

        # Determine exam difficulty & per-exercise time from student level
        level = self.profile.level
        if level <= 15:
            diff = "Easy"
            time_per_ex = 15       # minutes per exercise
        elif level <= 40:
            diff = "Medium"
            time_per_ex = 25
        elif level <= 70:
            diff = "Hard"
            time_per_ex = 35
        else:
            diff = "Expert"
            time_per_ex = 45

        total_time = time_per_ex * self.EXAM_TOTAL_EXERCISES

        print(f"  {BW}Your Level      :{RST} {_level_color(level)}{level:02d}/99{RST}")
        print(f"  {BW}Exam Difficulty  :{RST} {MAG}{diff}{RST}")
        print(f"  {BW}Exercises        :{RST} {BW}{self.EXAM_TOTAL_EXERCISES}{RST}")
        print(f"  {BW}Time / Exercise  :{RST} {BY}{time_per_ex} min{RST}")
        print(f"  {BW}XP / Exercise    :{RST} {BC}{self.EXAM_XP_PER_EXERCISE}{RST}")
        print(f"  {BW}Validation       :{RST} {BY}{self.EXAM_VALIDATION_THRESHOLD}/100 XP (pass {self.EXAM_VALIDATION_THRESHOLD // self.EXAM_XP_PER_EXERCISE} exercises){RST}\n")

        confirm = input(f"{BY}Start exam? This cannot be paused. [Y/n]: {RST}").strip().lower()
        if confirm in ("n", "no"):
            return

        # ── Exam state ──────────────────────────────────────────
        exam_start = time.time()
        exam_xp = 0
        exam_passed = 0
        exam_failed = 0
        exam_results = []  # list of {num, title, slug, status, grade, xp}
        exam_abandoned = False
        level_before_exam = self.profile.level

        # Clean up any previous temporary Exam environment
        workspace_manager.cleanup_exam_workspace(self.lang)

        for ex_num in range(1, self.EXAM_TOTAL_EXERCISES + 1):
            cls()
            # ── Scoreboard header ───────────────────────────────
            self._print_exam_scoreboard(ex_num, exam_xp, exam_passed, exam_failed, exam_results)

            print(f"\n{BC}⚡ Generating exercise {ex_num}/{self.EXAM_TOTAL_EXERCISES}...{RST}")
            print(f"{GRAY}Difficulty: {diff} | Time limit: {time_per_ex} min | Mode: EXAM (Temporary Sandbox){RST}\n")

            # Generate exercise
            try:
                ai_ctx = self.profile.get_ai_context()
                result = await subject_generator.generate(
                    language=self.lang,
                    difficulty=diff,
                    student_context=ai_ctx,
                    mode="exam",
                    student_level=self.profile.level
                )
                subj_data = result["subject"]
                subj = SubjectSchema(**subj_data)
                self.current_exercise = subj

                self.profile.start_exercise(
                    slug=subj.slug,
                    title=subj.title,
                    time_limit_minutes=time_per_ex,
                    mode="EXAM"
                )
                profile_mgr.save_profile(self.profile)

            except Exception as e:
                print(f"{BR}❌ Generation failed: {e}{RST}")
                exam_results.append({
                    "num": ex_num, "title": "ERROR", "slug": "error",
                    "status": "ERROR", "grade": 0, "xp": 0
                })
                exam_failed += 1
                input(f"{GRAY}Press Enter for next exercise...{RST}")
                continue

            # Show exercise card
            self._print_exercise_header()

            # ── Per-exercise timer loop ─────────────────────────
            ex_start = time.time()
            deadline = ex_start + (time_per_ex * 60)
            ex_status = "SKIPPED"
            ex_grade = 0
            ex_xp = 0
            ex_attempts = 0

            while True:
                remaining = int(deadline - time.time())
                if remaining <= 0:
                    print(f"\n{BG_RED} ⏰ TIME'S UP for exercise {ex_num}! {RST}")
                    print(f"{YELLOW}Auto-submitting...{RST}")
                    ex_attempts += 1
                    grade_result = await self._do_gradme_silent()
                    ex_grade = grade_result
                    if ex_grade >= 75:
                        ex_status = "PASS"
                        ex_xp = self.EXAM_XP_PER_EXERCISE
                    else:
                        ex_status = "FAIL"
                    break

                r_min = remaining // 60
                r_sec = remaining % 60
                time_color = BR if r_min < 3 else BY
                xp_str = f"{GREEN}{exam_xp}{RST}" if exam_xp >= self.EXAM_VALIDATION_THRESHOLD else f"{YELLOW}{exam_xp}{RST}"
                att_str = f" att:{ex_attempts}" if ex_attempts > 0 else ""
                prompt_str = (
                    f"{BR}[EXAM {ex_num}/{self.EXAM_TOTAL_EXERCISES}]"
                    f" {time_color}{r_min:02d}:{r_sec:02d}{RST}"
                    f" {GRAY}XP:{xp_str}{GRAY}{att_str}{RST} > "
                )

                try:
                    cmd = input(prompt_str).strip().lower()
                except (KeyboardInterrupt, EOFError):
                    exam_abandoned = True
                    break

                if cmd in ("gradme", "submit"):
                    ex_attempts += 1
                    grade_result = await self._do_gradme_silent()
                    ex_grade = grade_result
                    if ex_grade >= 75:
                        ex_status = "PASS"
                        ex_xp = self.EXAM_XP_PER_EXERCISE
                        print(f"\n{BG_GREEN} ✔ Exercise {ex_num} PASSED — +{self.EXAM_XP_PER_EXERCISE} XP {RST}")
                        if ex_attempts > 1:
                            print(f"  {GRAY}(took {ex_attempts} attempts){RST}")
                        break
                    else:
                        # FAIL — stay on same exercise, retry allowed
                        print(f"\n{BG_RED} ✗ Exercise {ex_num} FAILED (attempt {ex_attempts}) {RST}")
                        print(f"  {YELLOW}Fix your code and try again. Timer is still running!{RST}")
                        print(f"  {GRAY}Commands: gradme, skip (give up), finish (abandon exam){RST}\n")
                        # Do NOT break — student retries
                elif cmd == "status":
                    self._do_status()
                elif cmd == "read":
                    self._do_read_subject()
                elif cmd in ("open", "code"):
                    self._do_open_folder()
                elif cmd in ("files", "paths", "links"):
                    self._do_show_paths()
                elif cmd == "skip":
                    confirm = input(f"{YELLOW}Skip exercise {ex_num}? Counts as failure. [y/N]: {RST}").strip().lower()
                    if confirm in ("y", "yes"):
                        self.profile.skip_exercise("Skipped during exam")
                        profile_mgr.save_profile(self.profile)
                        ex_status = "SKIPPED"
                        print(f"{YELLOW}⏭️  Exercise {ex_num} skipped.{RST}")
                        break
                elif cmd == "hint":
                    print(f"\n{BG_RED} ⛔ [EXAM RULE] Hints are strictly forbidden during Exams! {RST}")
                    print(f"  {YELLOW}In official exams, solutions must be deduced directly from the problem specification and examples.{RST}")
                    print(f"  {GRAY}Moulinette evaluates your code blindly. Solve the challenge independently.{RST}\n")
                elif cmd in ("finish", "quit"):
                    if exam_xp >= self.EXAM_VALIDATION_THRESHOLD:
                        confirm = input(f"{YELLOW}You have already validated this exam. Finish early and keep your {exam_xp} XP? [y/N]: {RST}").strip().lower()
                        if confirm in ("y", "yes"):
                            exam_abandoned = False
                            break
                    else:
                        confirm = input(f"{BR}Abandon entire exam? All XP will be lost. [y/N]: {RST}").strip().lower()
                        if confirm in ("y", "yes"):
                            exam_abandoned = True
                            break
                else:
                    print(f"{GRAY}Commands: gradme, status, read, open, skip, finish{RST}")

            if exam_abandoned or (cmd in ("finish", "quit") and exam_xp >= self.EXAM_VALIDATION_THRESHOLD):
                break

            # Record exercise result
            exam_xp += ex_xp
            if ex_status == "PASS":
                exam_passed += 1
            else:
                exam_failed += 1

            exam_results.append({
                "num": ex_num,
                "title": subj.title if subj else "Unknown",
                "slug": subj.slug if subj else "unknown",
                "status": ex_status,
                "grade": ex_grade,
                "xp": ex_xp,
                "attempts": ex_attempts
            })

            self.current_exercise = None

            # Show quick result between exercises
            if ex_num < self.EXAM_TOTAL_EXERCISES and not exam_abandoned:
                remaining_ex = self.EXAM_TOTAL_EXERCISES - ex_num
                needed_for_val = max(0, self.EXAM_VALIDATION_THRESHOLD - exam_xp)
                needed_passes = max(0, (needed_for_val + self.EXAM_XP_PER_EXERCISE - 1) // self.EXAM_XP_PER_EXERCISE)

                print(f"\n{GRAY}──────────────────────────────────────────────────────────────────{RST}")
                print(f"  {BW}Score:{RST} {BC}{exam_xp}/100 XP{RST}  |  {GREEN}Passed: {exam_passed}{RST}  |  {RED}Failed: {exam_failed}{RST}")
                if exam_xp >= self.EXAM_VALIDATION_THRESHOLD:
                    print(f"  {BG_GREEN} ✔ VALIDATION SECURED {RST} {GRAY}(keep going for more XP!){RST}")
                else:
                    print(f"  {YELLOW}Need {needed_passes} more pass(es) to validate ({needed_for_val} XP remaining){RST}")
                print(f"  {GRAY}{remaining_ex} exercise(s) remaining{RST}")
                print(f"{GRAY}──────────────────────────────────────────────────────────────────{RST}")
                input(f"\n{BY}Press Enter for exercise {ex_num + 1}...{RST}")

        # ── EXAM FINAL REPORT ───────────────────────────────────
        exam_elapsed = int(time.time() - exam_start)
        self._print_exam_report(
            exam_results, exam_xp, exam_passed, exam_failed,
            exam_elapsed, exam_abandoned, level_before_exam
        )

    async def _do_gradme_silent(self) -> int:
        """
        Exam-mode grading: submits, prints report, returns numeric grade.
        Does NOT call record_attempt on profile (exam handles XP separately).
        """
        if not self.current_exercise:
            print(f"{RED}No active exercise.{RST}")
            return 0

        ex = self.current_exercise
        req_files = ex.required_files or [f"solution.{self.lang}"]
        file_check = workspace_manager.check_exercise_files(self.lang, ex.slug, req_files)

        if not file_check["all_present"]:
            missing = [f["filename"] for f in file_check["files"] if not f["exists"]]
            print(f"\n{BR}❌ MISSING FILES{RST}")
            for m in missing:
                print(f"  {RED}• {m}{RST}")
            print(f"\n{YELLOW}Create them in: workspace/{self.lang}/Exam/{ex.slug}/{RST}")
            return 0

        print(f"\n{BC}⚡ Evaluating...{RST}")
        print(f"{GRAY}Calling AI-API...{RST}\n")

        try:
            result = await moulinette.evaluate_submission(
                session_id="exam_session",
                subject_slug=ex.slug,
                language=self.lang,
                subject=ex
            )
            self._print_grade_report(result)
            return result.grade
        except Exception as e:
            print(f"\n{BR}❌ Grading error: {e}{RST}")
            return 0

    def _print_exam_scoreboard(self, current_num, xp, passed, failed, results):
        """Live scoreboard shown before each exercise in exam."""
        print(f"{BR}══════════════════════════════════════════════════════════════════════{RST}")
        print(f"  {BW}⏱️  EXAM — {self.lang.upper()}  |  Exercise {current_num}/{self.EXAM_TOTAL_EXERCISES}{RST}")
        print(f"{BR}══════════════════════════════════════════════════════════════════════{RST}")

        # XP bar
        xp_filled = int(xp / 100 * 30)
        xp_bar = f"{BG_}{'█' * xp_filled}{RST}{GRAY}{'░' * (30 - xp_filled)}{RST}"
        val_marker = self.EXAM_VALIDATION_THRESHOLD
        val_pos = int(val_marker / 100 * 30)

        xp_color = BG_ if xp >= self.EXAM_VALIDATION_THRESHOLD else BY
        print(f"  {BW}XP:{RST} [{xp_bar}] {xp_color}{xp}/100{RST}  {GRAY}(Validate at {self.EXAM_VALIDATION_THRESHOLD}){RST}")
        print(f"  {GREEN}Passed: {passed}{RST}  |  {RED}Failed: {failed}{RST}")

        # Show results of previous exercises
        if results:
            print(f"\n{GRAY}  ── Results so far ─────────────────────────────────────────────{RST}")
            for r in results:
                if r["status"] == "PASS":
                    mark = f"{BG_}✓ PASS{RST}"
                    xp_mark = f"{GREEN}+{r['xp']} XP{RST}"
                elif r["status"] == "FAIL":
                    mark = f"{BR}✗ FAIL{RST}"
                    xp_mark = f"{RED}+0 XP{RST}"
                elif r["status"] == "SKIPPED":
                    mark = f"{YELLOW}⏭ SKIP{RST}"
                    xp_mark = f"{RED}+0 XP{RST}"
                else:
                    mark = f"{RED}⚠ ERR{RST}"
                    xp_mark = f"{RED}+0 XP{RST}"
                title_short = r["title"][:35]
                print(f"    {GRAY}#{r['num']:02d}{RST} [{mark}] {WHITE}{title_short}{RST}  {xp_mark}")
            print(f"{GRAY}  ──────────────────────────────────────────────────────────────{RST}")

    def _print_exam_report(self, results, xp, passed, failed, elapsed_secs, abandoned, level_before):
        """Final exam report card."""
        mins = elapsed_secs // 60
        secs = elapsed_secs % 60
        validated = xp >= self.EXAM_VALIDATION_THRESHOLD and not abandoned

        cls()
        print(f"\n{BR}══════════════════════════════════════════════════════════════════════{RST}")
        print(f"  {BW}📋 EXAM REPORT CARD — {self.lang.upper()}{RST}")
        print(f"{BR}══════════════════════════════════════════════════════════════════════{RST}\n")

        # Results table
        for r in results:
            if r["status"] == "PASS":
                mark = f"{BG_}✓ PASS{RST}"
                xp_mark = f"{GREEN}+{r['xp']} XP{RST}"
            elif r["status"] == "FAIL":
                mark = f"{BR}✗ FAIL{RST}"
                xp_mark = f"{GRAY}+0 XP{RST}"
            elif r["status"] == "SKIPPED":
                mark = f"{YELLOW}⏭ SKIP{RST}"
                xp_mark = f"{GRAY}+0 XP{RST}"
            else:
                mark = f"{RED}⚠ ERR{RST}"
                xp_mark = f"{GRAY}+0 XP{RST}"
            title_short = r["title"][:38]
            grade_str = f"{r['grade']}/100" if r["grade"] > 0 else "---"
            att_cnt = r.get("attempts", 1)
            att_str = f"({att_cnt} att)" if att_cnt > 0 else ""
            print(f"  {GRAY}#{r['num']:02d}{RST}  [{mark}]  {WHITE}{title_short:<38}{RST} {GRAY}{grade_str:>7}{RST}  {xp_mark}  {GRAY}{att_str:>8}{RST}")

        print(f"\n{GRAY}──────────────────────────────────────────────────────────────────────{RST}")
        print(f"  {BW}Duration   :{RST} {YELLOW}{mins}m {secs}s{RST}")
        print(f"  {BW}Passed     :{RST} {GREEN}{passed}/{len(results)}{RST}")
        print(f"  {BW}Failed     :{RST} {RED}{failed}/{len(results)}{RST}")

        # Record exam session in persistent profile database
        self.profile.record_exam_session(
            exam_id=f"exam_{int(time.time())}",
            xp_earned=xp if validated else 0,
            validated=validated,
            passed_count=passed,
            failed_count=failed,
            exercises=results,
            abandoned=abandoned
        )
        profile_mgr.save_profile(self.profile)

        if abandoned:
            print(f"\n{BG_RED} ❌ EXAM ABANDONED — All XP lost {RST}")
            print(f"  {RED}You quit the exam. No XP was awarded.{RST}")

        elif validated:
            # ── VALIDATED — Report Card ─────────────────────────
            xp_bar_filled = int(xp / 100 * 30)
            bar = f"{BG_}{'█' * xp_bar_filled}{RST}{GRAY}{'░' * (30 - xp_bar_filled)}{RST}"
            print(f"  {BW}Exam XP    :{RST} [{bar}] {BG_}{xp}/100{RST}")
            print(f"\n{BG_GREEN} ✔ EXAM VALIDATED! {RST}  {BG_}+{xp} XP awarded{RST}\n")

            lc = _level_color(self.profile.level)
            print(f"  {BW}Level:{RST} {GRAY}{level_before:02d}{RST} → {lc}{self.profile.level:02d}/99{RST} ({self.profile.level_title})")
            print(f"  {BW}Progress:{RST} {_xp_bar(self.profile.level)}")

        else:
            # ── NOT VALIDATED — XP lost ─────────────────────────
            xp_bar_filled = int(xp / 100 * 30)
            bar = f"{RED}{'█' * xp_bar_filled}{RST}{GRAY}{'░' * (30 - xp_bar_filled)}{RST}"
            print(f"  {BW}Exam XP    :{RST} [{bar}] {RED}{xp}/100{RST}")
            needed = self.EXAM_VALIDATION_THRESHOLD - xp
            print(f"\n{BG_RED} ✗ VALIDATION FAILED — Needed {needed} more XP ({self.EXAM_VALIDATION_THRESHOLD} minimum) {RST}")
            print(f"  {RED}All exam XP has been discarded. Official level remains unchanged.{RST}")

        # ── Clean up temporary Exam folder on disk ───────────────
        workspace_manager.cleanup_exam_workspace(self.lang)
        print(f"\n  {GRAY}🧹 Cleaned up temporary Exam workspace (workspace/{self.lang}/Exam/ wiped){RST}")

        print(f"\n{BR}══════════════════════════════════════════════════════════════════════{RST}")
        input(f"\n{GRAY}Press Enter to return to menu...{RST}")
        self.current_exercise = None


# ═══════════════════════════════════════════════════════════════
#  Entry point
# ═══════════════════════════════════════════════════════════════

def main():
    local_service = LocalServiceManager()
    local_service.start()
    try:
        cli = DevGymCLI()
        asyncio.run(cli.run())
    except (KeyboardInterrupt, EOFError):
        print(f"\n\n{BG_}Session terminated. Happy coding!{RST}")
        sys.exit(0)
    except Exception as e:
        import traceback
        print(f"\n\n{BR}❌ Fatal Error: {e}{RST}\n")
        traceback.print_exc()
        try:
            input(f"\n{GRAY}Press Enter to exit...{RST}")
        except Exception:
            pass
        sys.exit(1)
    finally:
        local_service.stop()


if __name__ == "__main__":
    main()

