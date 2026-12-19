
import sqlite3
import os


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

DATABASE_PATH = os.path.join(
    os.path.dirname(__file__),
    "database",
    "learnloop.db"
)


def get_connection():
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.row_factory = sqlite3.Row

    return connection


# ==========================================
# CREATE DATABASE TABLES + SAFE MIGRATIONS
# ==========================================

def create_tables():
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.executescript("""
        CREATE TABLE IF NOT EXISTS Users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS Materials (
            material_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES Users(user_id)
        );

        CREATE TABLE IF NOT EXISTS Questions (
            question_id INTEGER PRIMARY KEY AUTOINCREMENT,
            material_id INTEGER NOT NULL,
            topic TEXT NOT NULL,
            question_text TEXT NOT NULL,
            correct_answer TEXT NOT NULL,
            difficulty TEXT,
            FOREIGN KEY (material_id) REFERENCES Materials(material_id)
        );

        CREATE TABLE IF NOT EXISTS QuizAttempts (
            attempt_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            material_id INTEGER NOT NULL,
            total_questions INTEGER NOT NULL,
            correct_answers INTEGER NOT NULL,
            score REAL NOT NULL,
            attempted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES Users(user_id),
            FOREIGN KEY (material_id) REFERENCES Materials(material_id)
        );

        CREATE TABLE IF NOT EXISTS Answers (
            answer_id INTEGER PRIMARY KEY AUTOINCREMENT,
            attempt_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            student_answer TEXT,
            is_correct INTEGER NOT NULL,
            FOREIGN KEY (attempt_id) REFERENCES QuizAttempts(attempt_id),
            FOREIGN KEY (question_id) REFERENCES Questions(question_id)
        );

        CREATE TABLE IF NOT EXISTS TopicProgress (
            progress_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            material_id INTEGER NOT NULL,
            topic TEXT NOT NULL,
            average_score REAL DEFAULT 0,
            mastery_level TEXT DEFAULT 'Not Assessed',
            FOREIGN KEY (user_id) REFERENCES Users(user_id),
            FOREIGN KEY (material_id) REFERENCES Materials(material_id),
            UNIQUE(user_id, material_id, topic)
        );

        CREATE TABLE IF NOT EXISTS TopicAttempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            attempt_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            material_id INTEGER NOT NULL,
            topic TEXT NOT NULL,
            score REAL NOT NULL,
            FOREIGN KEY (attempt_id) REFERENCES QuizAttempts(attempt_id),
            FOREIGN KEY (user_id) REFERENCES Users(user_id),
            FOREIGN KEY (material_id) REFERENCES Materials(material_id)
        );
        """)

        # Add password_hash to existing Users tables
        cursor.execute("PRAGMA table_info(Users)")
        user_columns = [row["name"] for row in cursor.fetchall()]

        if "password_hash" not in user_columns:
            cursor.execute("""
                ALTER TABLE Users
                ADD COLUMN password_hash TEXT
            """)

        # Add PDF processing fields to existing Materials tables
        cursor.execute("PRAGMA table_info(Materials)")
        material_columns = [row["name"] for row in cursor.fetchall()]

        if "extracted_text" not in material_columns:
            cursor.execute("""
                ALTER TABLE Materials
                ADD COLUMN extracted_text TEXT
            """)

        if "page_count" not in material_columns:
            cursor.execute("""
                ALTER TABLE Materials
                ADD COLUMN page_count INTEGER DEFAULT 0
            """)

        connection.commit()
        print("LearnLoop database initialized successfully!")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ==========================================
# SAVE UPLOADED MATERIAL
# ==========================================

def save_material(user_id, filename, extracted_text, page_count):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO Materials
            (user_id, filename, extracted_text, page_count)
            VALUES (?, ?, ?, ?)
        """, (
            user_id,
            filename,
            extracted_text,
            page_count
        ))

        material_id = cursor.lastrowid
        connection.commit()

        return material_id

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ==========================================
# GET USER MATERIALS
# ==========================================

def get_user_materials(user_id):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                material_id,
                filename,
                page_count,
                uploaded_at
            FROM Materials
            WHERE user_id = ?
            ORDER BY material_id DESC
        """, (user_id,))

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


# ==========================================
# GET ONE MATERIAL'S EXTRACTED TEXT
# ==========================================

def get_material_text(material_id, user_id):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT material_id, filename, extracted_text, page_count
            FROM Materials
            WHERE material_id = ? AND user_id = ?
        """, (material_id, user_id))

        row = cursor.fetchone()

        return dict(row) if row else None

    finally:
        connection.close()


# ==========================================
# DELETE USER MATERIAL
# ==========================================

def delete_material(material_id, user_id):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            DELETE FROM Materials
            WHERE material_id = ? AND user_id = ?
        """, (material_id, user_id))

        deleted = cursor.rowcount > 0
        connection.commit()

        return deleted

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ==========================================
# SAVE QUIZ RESULTS
# ==========================================

def save_quiz_result(user_id, material_id, result):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO QuizAttempts
            (user_id, material_id, total_questions,
             correct_answers, score)
            VALUES (?, ?, ?, ?, ?)
        """, (
            user_id,
            material_id,
            result["total_questions"],
            result["correct_answers"],
            result["overall_score"]
        ))

        attempt_id = cursor.lastrowid

        for topic, data in result["topics"].items():

            cursor.execute("""
                INSERT INTO TopicAttempts
                (attempt_id, user_id, material_id, topic, score)
                VALUES (?, ?, ?, ?, ?)
            """, (
                attempt_id,
                user_id,
                material_id,
                topic,
                data["score"]
            ))

            cursor.execute("""
                INSERT INTO TopicProgress
                (user_id, material_id, topic,
                 average_score, mastery_level)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_id, material_id, topic)
                DO UPDATE SET
                    average_score = (
                        SELECT AVG(score)
                        FROM TopicAttempts
                        WHERE user_id = excluded.user_id
                          AND material_id = excluded.material_id
                          AND topic = excluded.topic
                    ),
                    mastery_level = excluded.mastery_level
            """, (
                user_id,
                material_id,
                topic,
                data["score"],
                data["mastery"]
            ))

        connection.commit()
        print("Quiz results saved successfully!")

        return attempt_id

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ==========================================
# GET TOPIC IMPROVEMENT
# ==========================================

def get_topic_improvement(user_id, material_id, topic):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT score
            FROM TopicAttempts
            WHERE user_id = ?
              AND material_id = ?
              AND topic = ?
            ORDER BY id ASC
        """, (user_id, material_id, topic))

        scores = [row["score"] for row in cursor.fetchall()]

    finally:
        connection.close()

    if len(scores) < 2:
        return {
            "message": "Not enough attempts to calculate improvement",
            "scores": scores
        }

    first_score = scores[0]
    latest_score = scores[-1]

    return {
        "topic": topic,
        "first_score": first_score,
        "latest_score": latest_score,
        "improvement": round(latest_score - first_score, 2)
    }


# ==========================================
# GET PROGRESS DASHBOARD STATISTICS
# ==========================================

def get_progress_data(user_id):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT
                COUNT(*) AS total_quizzes,
                COALESCE(ROUND(AVG(score), 2), 0) AS average_score,
                COALESCE(SUM(total_questions), 0) AS total_questions,
                COALESCE(SUM(correct_answers), 0) AS correct_answers
            FROM QuizAttempts
            WHERE user_id = ?
        """, (user_id,))

        overview = dict(cursor.fetchone())

        cursor.execute("""
            SELECT
                topic,
                ROUND(AVG(score), 2) AS average_score,
                COUNT(*) AS attempts
            FROM TopicAttempts
            WHERE user_id = ?
            GROUP BY topic
            ORDER BY average_score DESC
        """, (user_id,))

        topics = []

        for row in cursor.fetchall():
            topic = dict(row)
            score = topic["average_score"]

            if score >= 80:
                topic["mastery"] = "Strong"
            elif score >= 50:
                topic["mastery"] = "Needs Practice"
            else:
                topic["mastery"] = "Weak"

            topics.append(topic)

        strong_topics = sum(
            1 for topic in topics
            if topic["average_score"] >= 80
        )

        weak_topics = sum(
            1 for topic in topics
            if topic["average_score"] < 50
        )

        cursor.execute("""
            SELECT
                qa.attempt_id,
                m.filename,
                qa.score,
                qa.total_questions,
                qa.correct_answers,
                qa.attempted_at
            FROM QuizAttempts qa
            JOIN Materials m
                ON qa.material_id = m.material_id
            WHERE qa.user_id = ?
            ORDER BY qa.attempt_id DESC
            LIMIT 5
        """, (user_id,))

        recent_attempts = [
            dict(row) for row in cursor.fetchall()
        ]

        return {
            "overview": overview,
            "topics": topics,
            "strong_topics": strong_topics,
            "weak_topics": weak_topics,
            "recent_attempts": recent_attempts
        }

    finally:
        connection.close()


# ==========================================
# GET DASHBOARD SUMMARY
# ==========================================

def get_dashboard_data(user_id):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT COUNT(*) AS total_materials
            FROM Materials
            WHERE user_id = ?
        """, (user_id,))

        total_materials = cursor.fetchone()["total_materials"]

        cursor.execute("""
            SELECT
                COUNT(*) AS total_quizzes,
                COALESCE(ROUND(AVG(score), 1), 0) AS average_score
            FROM QuizAttempts
            WHERE user_id = ?
        """, (user_id,))

        quiz_stats = dict(cursor.fetchone())

        cursor.execute("""
            SELECT
                filename,
                uploaded_at,
                page_count
            FROM Materials
            WHERE user_id = ?
            ORDER BY material_id DESC
            LIMIT 5
        """, (user_id,))

        recent_materials = [
            dict(row) for row in cursor.fetchall()
        ]

        return {
            "total_materials": total_materials,
            "total_quizzes": quiz_stats["total_quizzes"],
            "average_score": quiz_stats["average_score"],
            "recent_materials": recent_materials
        }

    finally:
        connection.close()


# ==========================================
# RUN DATABASE SETUP
# ==========================================

if __name__ == "__main__":
    create_tables()
