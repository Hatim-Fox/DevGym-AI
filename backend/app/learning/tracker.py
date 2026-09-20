from typing import Dict, Any, List
from ..database import get_learning_profile, get_frequent_mistakes, record_mistake
from ..models import WeaknessProfile

class LearningTracker:
    """
    Analyzes historical student performance, tracks recurring pitfalls,
    and calculates 1337 readiness.
    """

    def get_profile(self) -> WeaknessProfile:
        data = get_learning_profile()
        return WeaknessProfile(
            total_reviews=data["total_reviews"],
            total_exams=data["total_exams"],
            exam_success_rate=data["exam_success_rate"],
            frequent_mistakes=data["frequent_mistakes"],
            strengths=data["strengths"],
            weaknesses=data["weaknesses"],
            readiness_score=data["readiness_score"]
        )

learning_tracker = LearningTracker()
