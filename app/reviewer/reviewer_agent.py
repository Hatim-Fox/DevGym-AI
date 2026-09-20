import json
import re
import os
from typing import Dict, Any, List
from .norminette_engine import CodeStandardsEngine
from .security_analyzer import SecurityAnalyzer
from ..models import ReviewRequest, ReviewResponse, ChecklistItem, SuggestionItem
from ..ai_client import ai_client
from ..database import record_review
from ..workspace_manager import workspace_manager

class ReviewerAgent:
    """
    Elite Developer Gym Code Reviewer. Focuses on real-world engineering excellence:
    Clean Architecture, Memory Safety, Big-O Algorithmic Optimization, and Defensive Edge-Case Handling.
    Seamlessly integrates with the user's local disk workspace.
    """

    async def review_code(self, req: ReviewRequest) -> ReviewResponse:
        lang = req.language.lower()
        code = req.code

        # If code was not supplied directly in request, read from disk workspace
        if not code or not code.strip():
            if req.file_path:
                code = workspace_manager.read_file(req.file_path)
            else:
                default_filename = req.filename or f"solution.{'c' if lang in ['c', 'cpp'] else 'py' if lang == 'python' else 'js' if lang in ['javascript', 'js'] else 'html'}"
                default_path = os.path.join("reviewer", default_filename)
                try:
                    code = workspace_manager.read_file(default_path)
                except Exception:
                    code = "// No code provided and could not load from workspace."

        filename = req.filename or (os.path.basename(req.file_path) if req.file_path else f"solution.{lang}")
        
        # 1. Clean Code & Architecture Analysis
        if lang in ["c", "cpp"]:
            standards_res = CodeStandardsEngine.check_c(code, filename)
            sec_res = SecurityAnalyzer.analyze_c(code)
        elif lang in ["python", "py"]:
            standards_res = CodeStandardsEngine.check_python(code, filename)
            sec_res = SecurityAnalyzer.analyze_python(code)
        elif lang in ["javascript", "js", "typescript", "ts"]:
            standards_res = CodeStandardsEngine.check_javascript(code, filename)
            sec_res = SecurityAnalyzer.analyze_python(code)  # Reuses loop complexity logic
        elif lang in ["html", "css"]:
            standards_res = CodeStandardsEngine.check_web(code, lang)
            sec_res = {
                "segfault_risks": [], "memory_leaks": [],
                "complexity_time": "O(DOM)", "complexity_space": "O(1)",
                "safe_pointers": True, "safe_memory": True
            }
        else:
            standards_res = CodeStandardsEngine.check_generic(code, lang)
            sec_res = SecurityAnalyzer.analyze_python(code)

        # 2. Build Checklist Items
        checklist: List[ChecklistItem] = []
        detected_weaknesses: List[str] = []

        # 1. Clean Code & Architecture
        style_passed = standards_res["passed"]
        warn_count = len(standards_res.get("warnings", []))
        checklist.append(ChecklistItem(
            name="Clean Architecture & Readability",
            passed=style_passed and warn_count <= 2,
            details=f"{'✓ Modular, clean, and well-structured' if (style_passed and warn_count == 0) else f'⚠️ {warn_count} structural suggestions (e.g. function size, naming)'}"
        ))
        if warn_count > 2:
            detected_weaknesses.append("Code Readability & Modularity")

        # 2. Pointer & Memory Safety (Segfaults)
        segfault_count = len(sec_res["segfault_risks"])
        segfault_passed = segfault_count == 0
        segfault_msg = "✓ Safe pointer dereferences & defensive guards in place" if segfault_passed else f"✗ {segfault_count} potential Segfault / Unchecked Pointer risks"
        checklist.append(ChecklistItem(
            name="Defensive Pointer & Memory Safety",
            passed=segfault_passed,
            details=segfault_msg
        ))
        if not segfault_passed:
            detected_weaknesses.append("Unchecked Pointers & Segfault Vulnerabilities")

        # 3. Heap Allocations & Leaks
        leak_count = len(sec_res["memory_leaks"])
        leaks_passed = leak_count == 0
        leak_msg = "✓ Clean heap memory lifecycle, no leaks detected" if leaks_passed else f"✗ {leak_count} potential Memory Leaks flagged"
        checklist.append(ChecklistItem(
            name="Heap Management & Zero Leaks",
            passed=leaks_passed,
            details=leak_msg
        ))
        if not leaks_passed:
            detected_weaknesses.append("Memory Leaks & Heap Management")

        # 4. Algorithmic Complexity
        complexity_time = sec_res["complexity_time"]
        complexity_space = sec_res["complexity_space"]
        is_suboptimal = "n²" in complexity_time or "n³" in complexity_time or "^" in complexity_time
        checklist.append(ChecklistItem(
            name="Algorithmic Complexity & Performance",
            passed=not is_suboptimal,
            details=f"Time: {complexity_time} | Space: {complexity_space}" + (" (High polynomial complexity - optimize loop logic)" if is_suboptimal else " (Optimal scaling)")
        ))
        if is_suboptimal:
            detected_weaknesses.append(f"Suboptimal Complexity ({complexity_time})")

        # 3. Base Score Calculation
        score = 100
        if not segfault_passed:
            score -= min(40, segfault_count * 20)
        if not leaks_passed:
            score -= min(35, leak_count * 25)
        if is_suboptimal:
            score -= 15
        if warn_count > 0:
            score -= min(15, warn_count * 4)
        score = max(10, min(100, score))

        # 4. Synthesize Suggestions
        suggestions: List[SuggestionItem] = []

        for warn in standards_res.get("warnings", [])[:3]:
            suggestions.append(SuggestionItem(
                category="Clean Code",
                line=warn.get("line"),
                message=warn.get("message")
            ))

        for risk in sec_res.get("segfault_risks", []):
            suggestions.append(SuggestionItem(
                category="Safety Risk",
                line=risk.get("line"),
                message=risk.get("message")
            ))

        for leak in sec_res.get("memory_leaks", []):
            suggestions.append(SuggestionItem(
                category="Memory Leak",
                line=leak.get("line"),
                message=leak.get("message")
            ))

        # 5. AI Engineering Deep Reasoning (via local AI-API bridge)
        raw_ai_text = None
        ai_status = await ai_client.check_status()
        if ai_status.get("online"):
            try:
                ai_prompt = f"""You are a Principal Software Architect and Elite Engineering Mentor.
Review this {lang} code to help the developer achieve world-class mastery:
File: {filename}
Code:
```{lang}
{code}
```

Current Score: {score}/100.
Time Complexity: {complexity_time}, Space: {complexity_space}.

Provide an inspiring, rigorous senior engineer code review:
1. Architectural & Algorithmic Assessment (2-3 sentences).
2. Key Performance & Memory Optimizations.
3. 2-3 concrete, high-leverage refactoring suggestions (e.g. edge cases, pointers, caching, modern idioms).
Keep it direct, technical, and under 250 words.
"""
                raw_ai_text = await ai_client.send_chat(ai_prompt)
                
                ai_lines = [l.strip() for l in raw_ai_text.split("\n") if l.strip().startswith("-") or l.strip().startswith("•")]
                for line in ai_lines[:3]:
                    clean_msg = line.lstrip("-• ").strip()
                    if clean_msg and len(clean_msg) > 8:
                        suggestions.append(SuggestionItem(
                            category="Staff Architect Advice",
                            line=None,
                            message=clean_msg
                        ))
            except Exception as e:
                raw_ai_text = f"Mentor note: {str(e)}"
        else:
            raw_ai_text = (
                "Static Analysis completed. (AI-API Bridge on port 5050 available for deep LLM synthesis)."
            )

        if not suggestions:
            suggestions.append(SuggestionItem(
                category="Mastery",
                line=None,
                message="Clean, high-performance, and safe code. Ready for production systems."
            ))

        summary = (
            f"Evaluated {filename} with score {score}/100. "
            f"{'Safe heap handling, ' if leaks_passed else 'Memory leak risks flagged, '} "
            f"{'Defensive pointer checks passed, ' if segfault_passed else 'Segfault risks detected, '} "
            f"Complexity {complexity_time}."
        )

        record_review(
            language=lang,
            filename=filename,
            score=score,
            summary=summary,
            weaknesses=detected_weaknesses
        )

        return ReviewResponse(
            score=score,
            passed_all=(score >= 80 and segfault_passed and leaks_passed),
            summary=summary,
            language=lang,
            complexity_time=complexity_time,
            complexity_space=complexity_space,
            checklist=checklist,
            suggestions=suggestions,
            raw_ai_feedback=raw_ai_text,
            detected_weaknesses=detected_weaknesses
        )

reviewer_agent = ReviewerAgent()
