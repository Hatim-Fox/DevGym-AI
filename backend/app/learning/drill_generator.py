import uuid
from typing import List, Optional
from ..models import DrillExercise
from ..database import get_frequent_mistakes
from ..ai_client import ai_client
from ..workspace_manager import workspace_manager

BUILTIN_DRILLS = [
    {
        "id": "drill_null_guard",
        "title": "NULL-Pointer Defensive Guarding",
        "weakness_target": "Unchecked Pointers & Segfault Vulnerabilities",
        "language": "c",
        "description": "Defensively guard against NULL pointers before dereferencing. Return -1 on invalid pointers.",
        "starter_code": "int\tsafe_first_char(char *str, char *out)\n{\n\t/* Protect against NULL before accessing */\n\t*out = *str;\n\treturn (0);\n}\n",
        "expected_output_hint": "Check: if (!str || !out) return (-1);"
    },
    {
        "id": "drill_malloc_rollback",
        "title": "Safe Malloc & Rollback on Failure",
        "weakness_target": "Memory Leaks & Heap Management",
        "language": "c",
        "description": "Allocate two dynamic string buffers. If the second malloc fails, free the first buffer to prevent a memory leak, and return NULL.",
        "starter_code": "char\t**safe_pair_alloc(size_t len1, size_t len2)\n{\n\tchar **pair = malloc(sizeof(char*) * 2);\n\tif (!pair) return (NULL);\n\tpair[0] = malloc(len1);\n\tpair[1] = malloc(len2);\n\t/* If pair[1] is NULL, pair[0] and pair will leak! Fix this. */\n\treturn (pair);\n}\n",
        "expected_output_hint": "if (!pair[1]) { free(pair[0]); free(pair); return (NULL); }"
    },
    {
        "id": "drill_guard_clauses",
        "title": "Clean Code: Flattening Deep Nesting with Guard Clauses",
        "weakness_target": "Code Readability & Modularity",
        "language": "c",
        "description": "Refactor this deeply nested function using early returns (guard clauses) to eliminate arrow-shaped nesting.",
        "starter_code": "int\tprocess_order(int *user_id, int *item_id, int amount)\n{\n\tif (user_id != NULL) {\n\t\tif (item_id != NULL) {\n\t\t\tif (amount > 0) {\n\t\t\t\treturn (1);\n\t\t\t}\n\t\t}\n\t}\n\treturn (0);\n}\n",
        "expected_output_hint": "if (!user_id || !item_id || amount <= 0) return (0); return (1);"
    },
    {
        "id": "drill_python_hashmap",
        "title": "Python: Optimize O(n^2) Loop to O(n) Hash Map",
        "weakness_target": "Suboptimal Complexity (O(n²))",
        "language": "python",
        "description": "Convert this O(n^2) duplicate finder into an optimal O(n) lookup using a Python set.",
        "starter_code": "def has_duplicates(items: list) -> bool:\n    # Currently O(n^2) due to nested scan\n    for i in range(len(items)):\n        for j in range(i + 1, len(items)):\n            if items[i] == items[j]:\n                return True\n    return False\n",
        "expected_output_hint": "return len(items) != len(set(items))"
    }
]

class DrillGenerator:
    """
    Generates targeted exercises addressing the student's top logged weaknesses,
    automatically saving files to the local disk workspace.
    """

    async def generate_drills_for_student(self, specific_weakness: Optional[str] = None) -> List[DrillExercise]:
        target = specific_weakness
        if not target:
            frequent = get_frequent_mistakes(1)
            if frequent:
                target = frequent[0]["category"]
            else:
                target = "Unchecked Pointers & Segfault Vulnerabilities"

        # Check if AI-API can generate a fresh dynamic drill
        ai_status = await ai_client.check_status()
        if ai_status.get("online"):
            try:
                prompt = f"""You are the DevGym Master Coach.
Generate a targeted micro-challenge in C or Python to fix this developer's weakness:
Target Weakness: "{target}"

Return a JSON object with:
{{
  "title": "Short title",
  "description": "Instructions for student",
  "starter_code": "code snippet with bug or incomplete logic",
  "expected_output_hint": "key fix hint",
  "language": "c"
}}
Return ONLY valid JSON.
"""
                res = await ai_client.send_chat(prompt)
                import re, json
                m = re.search(r'\{.*\}', res, re.DOTALL)
                if m:
                    d = json.loads(m.group(0))
                    drill_id = f"ai_drill_{uuid.uuid4().hex[:6]}"
                    lang = d.get("language", "c")
                    ws = workspace_manager.prepare_drill_workspace(
                        drill_id=drill_id,
                        title=d.get("title", f"Fix: {target}"),
                        description=d.get("description", "Solve this exercise safely."),
                        starter_code=d.get("starter_code", ""),
                        language=lang
                    )
                    return [DrillExercise(
                        id=drill_id,
                        title=d.get("title", f"Fix: {target}"),
                        weakness_target=target,
                        description=d.get("description", "Solve this exercise safely."),
                        starter_code=d.get("starter_code", ""),
                        expected_output_hint=d.get("expected_output_hint", "Handle edge cases."),
                        language=lang,
                        file_path=ws["code_file_path"]
                    )]
            except Exception:
                pass

        # Return matching or all built-in drills and ensure workspace files exist
        results = []
        for b in BUILTIN_DRILLS:
            ws = workspace_manager.prepare_drill_workspace(
                drill_id=b["id"],
                title=b["title"],
                description=b["description"],
                starter_code=b["starter_code"],
                language=b["language"]
            )
            results.append(DrillExercise(
                id=b["id"],
                title=b["title"],
                weakness_target=b["weakness_target"],
                description=b["description"],
                starter_code=b["starter_code"],
                expected_output_hint=b["expected_output_hint"],
                language=b["language"],
                file_path=ws["code_file_path"]
            ))
        return results

drill_generator = DrillGenerator()
