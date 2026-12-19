
/* =================================
   SIDEBAR AND MOBILE NAVIGATION
================================= */

const sidebar = document.getElementById("sidebar");
const menuToggle = document.getElementById("menuToggle");

if (menuToggle && sidebar) {
    menuToggle.addEventListener("click", () => {
        sidebar.classList.toggle("mobile-open");
    });
}

document.addEventListener("click", (event) => {
    if (
        window.innerWidth <= 768 &&
        sidebar &&
        menuToggle &&
        !sidebar.contains(event.target) &&
        !menuToggle.contains(event.target)
    ) {
        sidebar.classList.remove("mobile-open");
    }
});


/* =================================
   MATERIAL SEARCH AND FILTER
================================= */

const materialSearch = document.getElementById("materialSearch");
const subjectFilter = document.getElementById("subjectFilter");
const materialCards = document.querySelectorAll(".material-card");
const noMaterials = document.getElementById("noMaterials");

function filterMaterials() {
    if (!materialSearch || !subjectFilter) return;

    const searchValue = materialSearch.value.toLowerCase();
    const subjectValue = subjectFilter.value;

    let visibleCount = 0;

    materialCards.forEach(card => {
        const text = card.textContent.toLowerCase();
        const subject = card.dataset.subject;

        const matchesSearch = text.includes(searchValue);

        const matchesSubject =
            subjectValue === "all" || subject === subjectValue;

        const visible = matchesSearch && matchesSubject;

        card.hidden = !visible;

        if (visible) {
            visibleCount++;
        }
    });

    if (noMaterials) {
        noMaterials.hidden = visibleCount !== 0;
    }
}

if (materialSearch) {
    materialSearch.addEventListener("input", filterMaterials);
}

if (subjectFilter) {
    subjectFilter.addEventListener("change", filterMaterials);
}


/* =================================
   PDF UPLOAD SYSTEM
================================= */

const pdfInput = document.getElementById("pdfInput");
const dropZone = document.getElementById("dropZone");
const selectedFile = document.getElementById("selectedFile");
const fileName = document.getElementById("fileName");
const fileSize = document.getElementById("fileSize");
const removeFile = document.getElementById("removeFile");
const uploadButton = document.getElementById("uploadButton");
const uploadMessage = document.getElementById("uploadMessage");

let currentFile = null;

const MAX_PDF_SIZE = 20 * 1024 * 1024;

function showUploadMessage(message, type = "info") {
    if (!uploadMessage) return;

    uploadMessage.textContent = message;
    uploadMessage.dataset.type = type;
}

function displayFile(file) {
    if (!file) return;

    const isPDF = file.name.toLowerCase().endsWith(".pdf");

    if (!isPDF) {
        showUploadMessage("Please select a PDF file.", "error");
        return;
    }

    if (file.size === 0) {
        showUploadMessage("This file is empty.", "error");
        return;
    }

    if (file.size > MAX_PDF_SIZE) {
        showUploadMessage("Maximum file size is 20 MB.", "error");
        return;
    }

    currentFile = file;

    if (fileName) {
        fileName.textContent = file.name;
    }

    if (fileSize) {
        fileSize.textContent =
            (file.size / (1024 * 1024)).toFixed(2) + " MB";
    }

    if (dropZone) {
        dropZone.hidden = true;
    }

    if (selectedFile) {
        selectedFile.hidden = false;
    }

    if (uploadButton) {
        uploadButton.disabled = false;
        uploadButton.textContent = "Continue";
    }

    showUploadMessage("Your PDF is ready to upload.", "success");
}


/* File selection */

if (pdfInput) {
    pdfInput.addEventListener("change", () => {
        displayFile(pdfInput.files[0]);
    });
}


/* Drag and drop */

if (dropZone) {
    dropZone.addEventListener("dragover", event => {
        event.preventDefault();
        dropZone.classList.add("drag-over");
    });

    dropZone.addEventListener("dragleave", event => {
        event.preventDefault();
        dropZone.classList.remove("drag-over");
    });

    dropZone.addEventListener("drop", event => {
        event.preventDefault();

        dropZone.classList.remove("drag-over");

        const file = event.dataTransfer.files[0];

        displayFile(file);
    });
}


/* Remove selected file */

if (removeFile) {
    removeFile.addEventListener("click", () => {
        currentFile = null;

        if (pdfInput) {
            pdfInput.value = "";
        }

        if (selectedFile) {
            selectedFile.hidden = true;
        }

        if (dropZone) {
            dropZone.hidden = false;
        }

        if (uploadButton) {
            uploadButton.disabled = true;
            uploadButton.textContent = "Continue";
        }

        showUploadMessage("Select a PDF to continue.", "info");
    });
}


/* Upload PDF to Flask */

if (uploadButton) {
    uploadButton.addEventListener("click", async () => {
        if (!currentFile) {
            showUploadMessage("Please select a PDF first.", "error");
            return;
        }

        const formData = new FormData();
        formData.append("file", currentFile);

        uploadButton.disabled = true;
        uploadButton.textContent = "Processing PDF...";

        showUploadMessage(
            "Uploading and extracting your PDF. Please wait...",
            "info"
        );

        try {
            const response = await fetch("/upload-pdf", {
                method: "POST",
                body: formData
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.error || data.message || "PDF upload failed."
                );
            }

            showUploadMessage(
                `Success! ${data.filename} processed. ` +
                `${data.page_count} pages extracted.`,
                "success"
            );

            // Redirect to the materials page after upload.
            window.location.href = data.redirect || "/materials";

        } catch (error) {
            console.error("PDF upload error:", error);

            showUploadMessage(error.message, "error");

            uploadButton.disabled = false;
            uploadButton.textContent = "Continue";
        }
    });
}


/* =================================
   QUIZ FUNCTIONALITY
================================= */

const quizQuestions = [
    {
        topic: "VECTORS",
        question: "What is a vector quantity?",
        options: [
            "A quantity with magnitude only",
            "A quantity with magnitude and direction",
            "A quantity with direction only",
            "A quantity without measurement"
        ],
        correct: 1
    },
    {
        topic: "VECTORS",
        question: "Which of the following is a scalar quantity?",
        options: [
            "Velocity",
            "Force",
            "Mass",
            "Displacement"
        ],
        correct: 2
    },
    {
        topic: "MOTION",
        question: "What is the SI unit of velocity?",
        options: [
            "Metre",
            "Metre per second",
            "Second",
            "Kilogram"
        ],
        correct: 1
    },
    {
        topic: "MOTION",
        question: "Which formula represents average velocity?",
        options: [
            "Distance × Time",
            "Displacement ÷ Time",
            "Time ÷ Displacement",
            "Mass × Acceleration"
        ],
        correct: 1
    },
    {
        topic: "MOTION",
        question: "What does acceleration measure?",
        options: [
            "Change in velocity per unit time",
            "Total distance travelled",
            "The direction of an object",
            "The time taken to travel"
        ],
        correct: 0
    }
];

const questionText = document.getElementById("questionText");

if (questionText) {
    let currentQuestion = 0;
    const answers = {};

    const questionNumber = document.getElementById("questionNumber");
    const questionTopic = document.getElementById("questionTopic");
    const answerOptions = document.getElementById("answerOptions");
    const questionGrid = document.getElementById("questionGrid");
    const questionProgress = document.getElementById("questionProgress");
    const questionProgressText = document.getElementById("questionProgressText");
    const previousButton = document.getElementById("previousQuestion");
    const nextButton = document.getElementById("nextQuestion");
    const submitButton = document.getElementById("submitQuiz");
    const quizMessage = document.getElementById("quizMessage");

    function renderQuestion() {
        const question = quizQuestions[currentQuestion];

        questionNumber.textContent =
            `QUESTION ${String(currentQuestion + 1).padStart(2, "0")} / ${quizQuestions.length}`;

        questionTopic.textContent = question.topic;
        questionText.textContent = question.question;

        answerOptions.innerHTML = "";

        question.options.forEach((option, index) => {
            const label = document.createElement("label");
            label.className = "answer-option";

            if (answers[currentQuestion] === index) {
                label.classList.add("selected");
            }

            const letter = document.createElement("span");
            letter.className = "option-letter";
            letter.textContent = String.fromCharCode(65 + index);

            const text = document.createElement("span");
            text.textContent = option;

            label.appendChild(letter);
            label.appendChild(text);

            label.addEventListener("click", () => {
                answers[currentQuestion] = index;
                quizMessage.textContent = "";
                renderQuestion();
            });

            answerOptions.appendChild(label);
        });

        const answeredCount = Object.keys(answers).length;

        questionProgress.style.width =
            `${(answeredCount / quizQuestions.length) * 100}%`;

        questionProgressText.textContent =
            `${answeredCount} of ${quizQuestions.length} answered`;

        previousButton.disabled = currentQuestion === 0;

        nextButton.hidden =
            currentQuestion === quizQuestions.length - 1;

        submitButton.hidden =
            currentQuestion !== quizQuestions.length - 1;

        renderQuestionGrid();
    }

    function renderQuestionGrid() {
        questionGrid.innerHTML = "";

        quizQuestions.forEach((question, index) => {
            const button = document.createElement("button");

            button.type = "button";
            button.className = "question-number";
            button.textContent = index + 1;

            if (index === currentQuestion) {
                button.classList.add("current");
            }

            if (answers[index] !== undefined) {
                button.classList.add("answered");
            }

            button.addEventListener("click", () => {
                currentQuestion = index;
                renderQuestion();
            });

            questionGrid.appendChild(button);
        });
    }

    previousButton.addEventListener("click", () => {
        if (currentQuestion > 0) {
            currentQuestion--;
            renderQuestion();
        }
    });

    nextButton.addEventListener("click", () => {
        if (currentQuestion < quizQuestions.length - 1) {
            currentQuestion++;
            renderQuestion();
        }
    });

    submitButton.addEventListener("click", () => {
        const unanswered =
            quizQuestions.length - Object.keys(answers).length;

        if (unanswered > 0) {
            quizMessage.textContent =
                `You still have ${unanswered} unanswered question(s). Please complete them first.`;
            return;
        }

        let correct = 0;

        quizQuestions.forEach((question, index) => {
            if (answers[index] === question.correct) {
                correct++;
            }
        });

        const score = Math.round(
            (correct / quizQuestions.length) * 100
        );

        quizMessage.textContent =
            `Quiz completed! You scored ${score}% (${correct}/${quizQuestions.length}).`;

        submitButton.disabled = true;
        submitButton.textContent = "Quiz completed";
        nextButton.hidden = true;
    });

    renderQuestion();
}


/* =================================
   LEARNLOOP PROFILE & CUSTOMIZATION
================================= */

(function () {

    const defaultSettings = {
        theme: "light",
        accent: "green",
        compact: false
    };

    const accentColors = {
        green: "#315D49",
        blue: "#356A9A",
        purple: "#7655A6",
        orange: "#B66A36",
        rose: "#B65D79"
    };


    /* Load settings */

    function getSettings() {
        try {
            return {
                ...defaultSettings,
                ...JSON.parse(
                    localStorage.getItem("learnloopAppearance") || "{}"
                )
            };
        } catch {
            return { ...defaultSettings };
        }
    }


    /* Save settings */

    function saveSettings(settings) {
        localStorage.setItem(
            "learnloopAppearance",
            JSON.stringify(settings)
        );
    }


    /* Apply settings */

    function applySettings(settings) {

        document.body.dataset.theme = settings.theme;
        document.body.dataset.accent = settings.accent;

        document.body.classList.toggle(
            "compact-layout",
            settings.compact
        );

        document.documentElement.style.setProperty(
            "--accent-color",
            accentColors[settings.accent] || accentColors.green
        );

        document.querySelectorAll("[data-theme-choice]").forEach(button => {
            button.classList.toggle(
                "active",
                button.dataset.themeChoice === settings.theme
            );
        });

        document.querySelectorAll("[data-accent]").forEach(button => {
            button.classList.toggle(
                "active",
                button.dataset.accent === settings.accent
            );
        });

        const compactToggle =
            document.getElementById("compactToggle");

        if (compactToggle) {
            compactToggle.checked = settings.compact;
        }
    }


    let settings = getSettings();

    // Apply saved appearance on every page.
    applySettings(settings);


    /* Theme selection */

    document.querySelectorAll("[data-theme-choice]").forEach(button => {
        button.addEventListener("click", () => {
            settings.theme = button.dataset.themeChoice;

            saveSettings(settings);
            applySettings(settings);
        });
    });


    /* Accent color selection */

    document.querySelectorAll("[data-accent]").forEach(button => {
        button.addEventListener("click", () => {
            settings.accent = button.dataset.accent;

            saveSettings(settings);
            applySettings(settings);
        });
    });


    /* Compact layout */

    const compactToggle =
        document.getElementById("compactToggle");

    if (compactToggle) {
        compactToggle.addEventListener("change", () => {
            settings.compact = compactToggle.checked;

            saveSettings(settings);
            applySettings(settings);
        });
    }


    /* Reset appearance */

    const resetButton =
        document.getElementById("resetAppearance");

    if (resetButton) {
        resetButton.addEventListener("click", () => {
            settings = { ...defaultSettings };

            saveSettings(settings);
            applySettings(settings);
        });
    }


    /* =================================
       PROFILE INFORMATION
    ================================= */

    const profileForm =
        document.getElementById("profileForm");

    if (profileForm) {

        const profileFields = {
            fullName: document.getElementById("fullName"),
            username: document.getElementById("username"),
            email: document.getElementById("email"),
            educationLevel: document.getElementById("educationLevel")
        };

        const savedProfile = JSON.parse(
            localStorage.getItem("learnloopProfile") || "{}"
        );

        Object.entries(profileFields).forEach(([key, field]) => {
            if (field && savedProfile[key]) {
                field.value = savedProfile[key];
            }
        });

        function updateProfileHeader() {

            const name = profileFields.fullName?.value.trim() || "";
            const email = profileFields.email?.value.trim() || "";

            const displayName =
                document.getElementById("profileDisplayName");

            const displayEmail =
                document.getElementById("profileDisplayEmail");

            const avatar =
                document.getElementById("profileAvatar");

            if (displayName) {
                displayName.textContent = name || "Student Name";
            }

            if (displayEmail) {
                displayEmail.textContent =
                    email || "student@example.com";
            }

            if (avatar) {
                avatar.textContent =
                    (name || "S").charAt(0).toUpperCase();
            }
        }

        updateProfileHeader();

        profileForm.addEventListener("submit", event => {
            event.preventDefault();

            const profile = {};

            Object.entries(profileFields).forEach(([key, field]) => {
                profile[key] = field ? field.value.trim() : "";
            });

            localStorage.setItem(
                "learnloopProfile",
                JSON.stringify(profile)
            );

            updateProfileHeader();

            const profileMessage =
                document.getElementById("profileMessage");

            if (profileMessage) {
                profileMessage.textContent =
                    "Profile details saved in this browser.";
            }
        });
    }


    /* =================================
       LEARNING PREFERENCES
    ================================= */

    const savePreferences =
        document.getElementById("savePreferences");

    if (savePreferences) {

        const learningGoal =
            document.getElementById("learningGoal");

        const difficulty =
            document.getElementById("difficultyPreference");

        const reminders =
            document.getElementById("reminderToggle");

        const savedPreferences = JSON.parse(
            localStorage.getItem("learnloopPreferences") || "{}"
        );

        if (learningGoal && savedPreferences.goal) {
            learningGoal.value = savedPreferences.goal;
        }

        if (difficulty && savedPreferences.difficulty) {
            difficulty.value = savedPreferences.difficulty;
        }

        if (
            reminders &&
            typeof savedPreferences.reminders === "boolean"
        ) {
            reminders.checked = savedPreferences.reminders;
        }

        savePreferences.addEventListener("click", () => {

            localStorage.setItem(
                "learnloopPreferences",
                JSON.stringify({
                    goal: learningGoal?.value || "",
                    difficulty: difficulty?.value || "",
                    reminders: reminders?.checked || false
                })
            );

            const preferencesMessage =
                document.getElementById("preferencesMessage");

            if (preferencesMessage) {
                preferencesMessage.textContent =
                    "Learning preferences saved!";
            }
        });
    }

})();
