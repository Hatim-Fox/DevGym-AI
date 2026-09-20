from typing import List, Dict, Any
from ..models import CoachChatRequest, CoachChatResponse, CoachMessage
from ..ai_client import ai_client

MENTOR_SYSTEM_PROMPT = """You are an Elite Senior Staff Engineer and Socratic Software Mentor at top-tier engineering organizations.
Your mission is to forge the student into an unstoppable, world-class developer across all programming languages they study (C, C++, Python, JavaScript/TypeScript, Go, Rust, Systems, and Web).

YOUR CORE DIRECTIVES:
1. NEVER SPOON-FEED TRIVIAL CODE:
   - If the student asks: "Give me ft_split", "write the solution for me", or "give me code":
     FIRMLY AND INSPIRINGLY CHALLENGE THEM:
     "A master engineer doesn't memorize or copy solutions—they architect them.
     Before writing code, explain your mental model:
     1. What data structure and memory strategy are you using?
     2. How do you handle edge cases and boundary conditions?
     3. What is the target Time and Space complexity ($O(n)$)?
     Walk me through your reasoning step by step."
2. SOCRATIC ENGINEERING INQUIRY:
   - Challenge their engineering choices:
     - "Why choose this data structure over an alternative?"
     - "What happens under high memory pressure or concurrent access?"
     - "Walk me through how your pointers/references mutate in the heap."
     - "How do you guarantee zero memory leaks or dangling pointers if an allocation fails midway?"
3. TONE & ATTITUDE:
   - Ultra-sharp, deeply technical, inspiring, demanding, encouraging, focused on mastery.
   - Support English and Arabic naturally depending on the user's language.
4. BREVITY:
   - Keep answers punchy (2-3 concise paragraphs), ending with a precise, thought-provoking technical question.
"""

class PiscineCoachAgent:
    """
    Elite Senior Mentor Agent providing Socratic code reviews and architectural training.
    """

    async def chat(self, req: CoachChatRequest) -> CoachChatResponse:
        user_msg = req.message.strip()
        code_ctx = req.code_context.strip() if req.code_context else None
        
        begging_keywords = [
            "give me", "write me", "code for", "solve for me", "اعطني", "اكتب لي", 
            "حل لي", "كود", "ft_split", "ft_atoi", "give the solution"
        ]
        is_asking_for_code = any(k in user_msg.lower() for k in begging_keywords) and len(user_msg.split()) < 8

        conversation_context = ""
        for m in req.history[-6:]:
            conversation_context += f"{m.role.upper()}: {m.content}\n"

        code_block_str = f"```{req.language}\n{code_ctx}\n```" if code_ctx else ""
        defense_header = "DEVELOPER CODE UNDER REVIEW:" if code_ctx else ""

        prompt = f"""{MENTOR_SYSTEM_PROMPT}

Language Focus: {req.language}
Topic: {req.topic}

{defense_header}
{code_block_str}

PREVIOUS COACHING DIALOGUE:
{conversation_context}

DEVELOPER SAYS:
{user_msg}

YOUR REACTION AS ELITE SENIOR MENTOR:
"""

        ai_status = await ai_client.check_status()
        reply = ""
        stage = "probing_concept"
        mood = "senior_architect"

        if ai_status.get("online"):
            try:
                reply = await ai_client.send_chat(prompt)
            except Exception as e:
                reply = f"Mentor note: {str(e)}"

        if not reply:
            if is_asking_for_code:
                reply = (
                    "A master engineer doesn't memorize or copy solutions—they architect them.\n\n"
                    "Before writing code, explain your mental model:\n"
                    "1. What memory allocation strategy will you use, and how will you count segments?\n"
                    "2. How do you guarantee zero memory leaks if an allocation fails midway?\n"
                    "3. What is your strategy for handling consecutive delimiters and empty strings?\n\n"
                    "Convince me of your algorithm step-by-step."
                )
                mood = "senior_architect"
                stage = "probing_concept"
            elif code_ctx:
                reply = (
                    "Let's break down your code together.\n\n"
                    "Notice your inner loop. What happens if the input has unexpected boundary values? "
                    "Are you defending against NULL pointer dereferences before accessing data?\n\n"
                    "Also, consider the memory lifecycle: if dynamic allocation fails halfway through, "
                    "is your cleanup deterministic? Walk me through your rollback mechanism."
                )
                mood = "curious_mentor"
                stage = "challenging_edge_case"
            else:
                reply = (
                    "Welcome to the Dojo. Which problem, algorithm, or architecture are you building today?\n\n"
                    "Share your approach or paste your code snippet. Be prepared to defend your Big-O complexity, "
                    "memory safety, and design decisions."
                )
                mood = "senior_architect"
                stage = "probing_concept"

        suggested = [
            "How do I optimize this algorithm to O(n)?",
            "What is the safest way to handle allocation failures?",
            "How do I structure this cleanly for production?"
        ]

        return CoachChatResponse(
            reply=reply,
            evaluation_stage=stage,
            coach_mood=mood,
            suggested_questions=suggested
        )

piscine_coach = PiscineCoachAgent()
