from database import (
    create_tables,
    get_connection,
    save_quiz_result
)

from scoring import evaluate_quiz

# Create database tables
create_tables()

connection = get_connection()
cursor = connection.cursor()

# Create test student
cursor.execute("""
INSERT OR IGNORE INTO Users (username, email)
VALUES ('TestStudent', 'test@example.com')
""")

cursor.execute("""
SELECT user_id FROM Users
WHERE email = 'test@example.com'
""")

user_id = cursor.fetchone()[0]

# Create test study material
cursor.execute("""
INSERT INTO Materials (user_id, filename)
VALUES (?, ?)
""", (user_id, "Physics.pdf"))

material_id = cursor.lastrowid

connection.commit()
connection.close()

# Sample quiz
questions = [
    {"topic": "Vectors", "correct_answer": "A", "student_answer": "A"},
    {"topic": "Vectors", "correct_answer": "B", "student_answer": "B"},
    {"topic": "Motion", "correct_answer": "C", "student_answer": "A"},
    {"topic": "Motion", "correct_answer": "D", "student_answer": "D"},
    {"topic": "Acceleration", "correct_answer": "B", "student_answer": "A"}
]

# Calculate results
result = evaluate_quiz(questions)

# Save results
save_quiz_result(user_id, material_id, result)
