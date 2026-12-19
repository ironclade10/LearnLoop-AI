
import json
import urllib.request
import urllib.error

from database import get_connection

# Find an existing user and material in the database
connection = get_connection()
cursor = connection.cursor()

cursor.execute("""
    SELECT Users.user_id, Materials.material_id
    FROM Users
    JOIN Materials ON Users.user_id = Materials.user_id
    ORDER BY Materials.material_id DESC
    LIMIT 1
""")

record = cursor.fetchone()
connection.close()

if not record:
    print("No test user or material found.")
    print("Run python -m tests.save_test first.")
    raise SystemExit

user_id, material_id = record

# Sample quiz
payload = {
    "user_id": user_id,
    "material_id": material_id,
    "questions": [
        {
            "topic": "Vectors",
            "correct_answer": "A",
            "student_answer": "A"
        },
        {
            "topic": "Vectors",
            "correct_answer": "B",
            "student_answer": "A"
        },
        {
            "topic": "Motion",
            "correct_answer": "C",
            "student_answer": "C"
        },
        {
            "topic": "Motion",
            "correct_answer": "D",
            "student_answer": "D"
        }
    ]
}

url = "http://127.0.0.1:5000/submit-quiz"

request = urllib.request.Request(
    url,
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST"
)

try:
    with urllib.request.urlopen(request) as response:
        print("HTTP Status:", response.status)
        print(json.dumps(
            json.loads(response.read().decode("utf-8")),
            indent=4
        ))

except urllib.error.HTTPError as error:
    print("HTTP Error:", error.code)
    print(error.read().decode("utf-8"))

except urllib.error.URLError as error:
    print("Connection Error:", error.reason)
