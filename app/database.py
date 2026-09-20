import sqlite3
import os
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from .config import settings

def get_db_connection():
    db_dir = os.path.dirname(settings.db_path)
    os.makedirs(db_dir, exist_ok=True)
    conn = sqlite3.connect(settings.db_path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Mistakes table (Phase 4 Smart Learning tracker)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS mistakes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL,
        details TEXT NOT NULL,
        source TEXT NOT NULL,
        language TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Reviews table (Phase 1 AI Review history)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS reviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        language TEXT NOT NULL,
        filename TEXT,
        score INTEGER NOT NULL,
        summary TEXT,
        weaknesses_json TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Exam history (Phase 2 Simulator)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS exam_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL,
        subject_slug TEXT NOT NULL,
        rank TEXT NOT NULL,
        grade INTEGER NOT NULL,
        status TEXT NOT NULL,
        passed_tests INTEGER,
        total_tests INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Drills table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS drills (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        drill_id TEXT UNIQUE,
        title TEXT NOT NULL,
        weakness_target TEXT NOT NULL,
        language TEXT NOT NULL,
        completed INTEGER DEFAULT 0,
        score INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    conn.commit()
    conn.close()

# Operations for Mistakes / Weakness Tracking
def record_mistake(category: str, details: str, source: str, language: str = "c"):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO mistakes (category, details, source, language)
        VALUES (?, ?, ?, ?)
    """, (category, details, source, language))
    conn.commit()
    conn.close()

def get_frequent_mistakes(limit: int = 10) -> List[Dict[str, Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT category, COUNT(*) as count, MAX(created_at) as last_seen
        FROM mistakes
        GROUP BY category
        ORDER BY count DESC
        LIMIT ?
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [{"category": row["category"], "count": row["count"], "last_seen": row["last_seen"]} for row in rows]

def record_review(language: str, filename: str, score: int, summary: str, weaknesses: List[str]):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO reviews (language, filename, score, summary, weaknesses_json)
        VALUES (?, ?, ?, ?, ?)
    """, (language, filename, score, summary, json.dumps(weaknesses)))
    conn.commit()
    conn.close()
    
    # Automatically log identified weaknesses to mistakes table
    for w in weaknesses:
        record_mistake(category=w, details=f"Flagged during review of {filename}", source="reviewer", language=language)

def record_exam_result(session_id: str, subject_slug: str, rank: str, grade: int, status: str, passed_tests: int, total_tests: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO exam_history (session_id, subject_slug, rank, grade, status, passed_tests, total_tests)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (session_id, subject_slug, rank, grade, status, passed_tests, total_tests))
    conn.commit()
    conn.close()
    
    if grade < 100:
        record_mistake(category="Exam Test Failure", details=f"Failed {total_tests - passed_tests} test cases on {subject_slug}", source="exam", language="c")

def get_learning_profile() -> Dict[str, Any]:
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM reviews")
    total_reviews = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*), AVG(CASE WHEN grade = 100 THEN 1.0 ELSE 0.0 END) FROM exam_history")
    exam_row = cursor.fetchone()
    total_exams = exam_row[0] or 0
    exam_success_rate = (exam_row[1] or 0.0) * 100.0
    
    frequent_mistakes = get_frequent_mistakes(8)
    
    # Readiness score formula based on reviews and exams
    base_readiness = 50
    if total_reviews > 0:
        cursor.execute("SELECT AVG(score) FROM reviews")
        avg_score = cursor.fetchone()[0] or 50
        base_readiness = int(avg_score * 0.6 + exam_success_rate * 0.4)
    readiness_score = min(100, max(10, base_readiness))
    
    conn.close()
    
    # Strengths and weaknesses inference
    weaknesses = [m["category"] for m in frequent_mistakes[:4]]
    strengths = []
    if total_reviews > 3 and "Norminette Violation" not in weaknesses:
        strengths.append("Strict Norminette Discipline")
    if total_reviews > 2 and "Memory Leak (malloc/free)" not in weaknesses:
        strengths.append("Safe Memory Management")
    if total_exams > 0 and exam_success_rate >= 75:
        strengths.append("Exam Readiness & Speed")
    if not strengths:
        strengths = ["Eager to learn", "Fast iteration cycle"]

    return {
        "total_reviews": total_reviews,
        "total_exams": total_exams,
        "exam_success_rate": round(exam_success_rate, 1),
        "frequent_mistakes": frequent_mistakes,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "readiness_score": readiness_score
    }
