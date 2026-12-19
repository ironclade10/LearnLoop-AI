
from database import get_connection

connection = get_connection()
cursor = connection.cursor()

# Check the latest quiz attempt
cursor.execute("""
    SELECT attempt_id, total_questions, correct_answers, score
    FROM QuizAttempts
    ORDER BY attempt_id DESC
    LIMIT 1
""")

attempt = cursor.fetchone()

print("\nLATEST QUIZ ATTEMPT:")
print(attempt)

# Check the saved topic results
if attempt:
    cursor.execute("""
        SELECT topic, score
        FROM TopicAttempts
        WHERE attempt_id = ?
    """, (attempt[0],))

    topics = cursor.fetchall()

    print("\nSAVED TOPIC RESULTS:")
    for topic in topics:
        print(topic)

connection.close()
