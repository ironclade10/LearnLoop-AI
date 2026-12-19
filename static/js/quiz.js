
document.addEventListener("DOMContentLoaded", () => {

    const quizConfig = document.getElementById("quizConfig");
const materialId = Number(quizConfig.dataset.materialId);

    const loading = document.getElementById("quizLoading");
    const errorBox = document.getElementById("quizError");
    const errorMessage = document.getElementById("errorMessage");
    const quizInterface = document.getElementById("quizInterface");
    const resultsBox = document.getElementById("quizResults");

    const questionNumber = document.getElementById("questionNumber");
    const progressText = document.getElementById("questionProgressText");
    const progressBar = document.getElementById("questionProgress");

    const questionTopic = document.getElementById("questionTopic");
    const questionText = document.getElementById("questionText");
    const answerOptions = document.getElementById("answerOptions");
    const questionGrid = document.getElementById("questionGrid");

    const previousButton = document.getElementById("previousQuestion");
    const nextButton = document.getElementById("nextQuestion");
    const submitButton = document.getElementById("submitQuiz");
    const retryButton = document.getElementById("retryQuiz");
    const quizMessage = document.getElementById("quizMessage");

    let questions = [];
    let answers = {};
    let currentQuestion = 0;
    let submitting = false;

    // =================================
    // GENERATE QUIZ
    // =================================

    async function generateQuiz() {

        loading.hidden = false;
        errorBox.hidden = true;
        quizInterface.hidden = true;
        resultsBox.hidden = true;

        try {

            const response = await fetch("/api/generate-quiz", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    material_id: materialId
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || "Quiz generation failed.");
            }

            questions = data.questions;
            answers = {};
            currentQuestion = 0;

            if (!questions || questions.length === 0) {
                throw new Error("No questions were generated.");
            }

            document.getElementById("totalQuestions").textContent =
                `${questions.length} Questions`;

            loading.hidden = true;
            quizInterface.hidden = false;

            renderQuestion();

        } catch (error) {

            loading.hidden = true;
            errorBox.hidden = false;

            errorMessage.textContent = error.message;
        }
    }

    // =================================
    // DISPLAY QUESTION
    // =================================

    function renderQuestion() {

        const question = questions[currentQuestion];

        questionNumber.textContent =
            `QUESTION ${String(currentQuestion + 1).padStart(2, "0")} / ${String(questions.length).padStart(2, "0")}`;

        questionTopic.textContent = question.topic.toUpperCase();
        questionText.textContent = question.question;

        answerOptions.innerHTML = "";

        question.options.forEach((option, index) => {

            const button = document.createElement("button");

            button.type = "button";
            button.className = "answer-option";

            if (answers[currentQuestion] === option) {
                button.classList.add("selected");
            }

            const letter = String.fromCharCode(65 + index);

            const label = document.createElement("span");
            label.className = "option-letter";
            label.textContent = letter;

            const text = document.createElement("span");
            text.className = "option-text";
            text.textContent = option;

            button.append(label, text);

            button.addEventListener("click", () => {

                answers[currentQuestion] = option;

                renderQuestion();
            });

            answerOptions.appendChild(button);
        });

        previousButton.disabled = currentQuestion === 0;

        nextButton.hidden = currentQuestion === questions.length - 1;
        submitButton.hidden = currentQuestion !== questions.length - 1;

        const answeredCount = Object.keys(answers).length;

        progressText.textContent =
            `${answeredCount} of ${questions.length} answered`;

        progressBar.style.width =
            `${(answeredCount / questions.length) * 100}%`;

        renderNavigator();

        quizMessage.textContent = "";
    }

    // =================================
    // QUESTION NAVIGATOR
    // =================================

    function renderNavigator() {

        questionGrid.innerHTML = "";

        questions.forEach((question, index) => {

            const button = document.createElement("button");

            button.type = "button";
            button.textContent = index + 1;

            if (index === currentQuestion) {
                button.classList.add("current");
            }

            if (answers[index]) {
                button.classList.add("answered");
            }

            button.addEventListener("click", () => {

                currentQuestion = index;
                renderQuestion();

            });

            questionGrid.appendChild(button);
        });
    }

    // =================================
    // PREVIOUS / NEXT
    // =================================

    previousButton.addEventListener("click", () => {

        if (currentQuestion > 0) {
            currentQuestion--;
            renderQuestion();
        }

    });

    nextButton.addEventListener("click", () => {

        if (currentQuestion < questions.length - 1) {
            currentQuestion++;
            renderQuestion();
        }

    });

    // =================================
    // SUBMIT QUIZ
    // =================================

    submitButton.addEventListener("click", submitQuiz);

    async function submitQuiz() {

        if (submitting) return;

        const unanswered = questions.length - Object.keys(answers).length;

        if (unanswered > 0) {

            quizMessage.textContent =
                `You still have ${unanswered} unanswered question(s).`;

            return;
        }

        submitting = true;
        submitButton.disabled = true;
        submitButton.textContent = "Submitting...";

        try {

            const submittedAnswers = questions.map((question, index) => ({
                question_id: index,
                answer: answers[index]
            }));

            const response = await fetch("/submit-quiz", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    answers: submittedAnswers
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || "Quiz submission failed.");
            }

            displayResults(data);

        } catch (error) {

            quizMessage.textContent = error.message;

            submitButton.disabled = false;
            submitButton.textContent = "Submit quiz →";

        } finally {

            submitting = false;
        }
    }

    // =================================
    // DISPLAY RESULTS
    // =================================

    function displayResults(data) {

        quizInterface.hidden = true;
        resultsBox.hidden = false;

        const result = data.results;

        document.getElementById("resultScore").textContent =
            `${Number(result.overall_score).toFixed(1)}%`;

        document.getElementById("resultCorrect").textContent =
            `${result.correct_answers} out of ${result.total_questions} correct`;

        // Topic performance

        const topicResults = document.getElementById("topicResults");

        topicResults.innerHTML = "";

        Object.entries(result.topics || {}).forEach(([topic, details]) => {

            const item = document.createElement("div");

            const heading = document.createElement("h4");
            heading.textContent = topic;

            const score = document.createElement("p");
            score.textContent =
                `${details.score}% — ${details.mastery}`;

            item.append(heading, score);
            topicResults.appendChild(item);
        });

        // Recommendations

        const recommendationResults =
            document.getElementById("recommendationResults");

        recommendationResults.innerHTML = "";

        (data.recommendations || []).forEach(recommendation => {

            const item = document.createElement("p");

            item.textContent =
                `${recommendation.topic}: ${recommendation.recommendation}`;

            recommendationResults.appendChild(item);
        });

        // Explanations

        const answerReview = document.getElementById("answerReview");

        answerReview.innerHTML = "";

        data.questions.forEach((question, index) => {

            const item = document.createElement("div");

            const heading = document.createElement("h4");
            heading.textContent = `${index + 1}. ${question.question}`;

            const answer = document.createElement("p");
            answer.textContent =
                `Correct answer: ${question.correct_answer}`;

            const explanation = document.createElement("p");
            explanation.textContent =
                `Explanation: ${question.explanation}`;

            const yourAnswer = document.createElement("p");
            yourAnswer.textContent =
                `Your answer: ${data.submitted_answers[index]}`;

            item.append(heading, yourAnswer, answer, explanation);

            answerReview.appendChild(item);
        });

        window.scrollTo({
            top: 0,
            behavior: "smooth"
        });
    }

    // =================================
    // RETRY
    // =================================

    retryButton.addEventListener("click", generateQuiz);

    // Start automatically
    generateQuiz();

});
