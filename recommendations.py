def generate_recommendations(topic_results):
    recommendations = []

    for topic, result in topic_results.items():
        score = result["score"]

        if score < 50:
            action = "Review this topic and complete additional exercises."

        elif score < 80:
            action = "Practice more questions to improve understanding."

        else:
            action = "Good understanding. Move to the next topic."

        recommendations.append({
            "topic": topic,
            "score": score,
            "mastery": result["mastery"],
            "recommendation": action
        })

    return recommendations