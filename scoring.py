
def calculate_score(correct, total):
    """Calculate the overall quiz percentage."""
    if total == 0:
        return 0

    return round((correct / total) * 100, 2)


def classify_topic(score):
    """Determine the student's understanding level."""
    if score >= 80:
        return "Strong"
    elif score >= 50:
        return "Needs Practice"
    else:
        return "Weak"


def evaluate_quiz(questions):
    """
    Evaluate student answers.

    Each question must contain:
    topic, correct_answer, student_answer
    """

    total = len(questions)
    correct = 0
    topic_results = {}

    for question in questions:
        topic = question["topic"]

        expected = str(question["correct_answer"]).strip().lower()
        actual = str(question.get("student_answer") or "").strip().lower()

        is_correct = actual == expected

        if is_correct:
            correct += 1

        if topic not in topic_results:
            topic_results[topic] = {
                "correct": 0,
                "total": 0
            }

        topic_results[topic]["total"] += 1

        if is_correct:
            topic_results[topic]["correct"] += 1

    # Calculate individual topic scores
    for topic, result in topic_results.items():
        score = calculate_score(
            result["correct"],
            result["total"]
        )

        result["score"] = score
        result["mastery"] = classify_topic(score)

    return {
        "total_questions": total,
        "correct_answers": correct,
        "overall_score": calculate_score(correct, total),
        "topics": topic_results
    }
