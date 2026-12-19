from database import create_tables, get_connection, save_quiz_result, get_topic_improvement

create_tables()

# Get the existing test student and Physics material
connection = get_connection()
cursor = connection.cursor()

cursor.execute(
    "SELECT user_id FROM Users WHERE email = ?",
    ("test@example.com",)
)
user_id = cursor.fetchone()[0]

cursor.execute(
    "SELECT material_id FROM Materials WHERE user_id = ? AND filename = ?",
    (user_id, "Physics.pdf")
)
material_id = cursor.fetchone()[0]

connection.close()

# Save a second quiz attempt
second_result = {
    "total_questions": 2,
    "correct_answers": 1,
    "overall_score": 50.0,
    "topics": {
        "Vectors": {
            "correct": 1,
            "total": 2,
            "score": 50.0,
            "mastery": "Needs Practice"
        }
    }
}

save_quiz_result(user_id, material_id, second_result)

# Check improvement
print(get_topic_improvement(user_id, material_id, "Vectors"))