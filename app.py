
import os
import tempfile
from functools import wraps
from ai_generator import generate_questions
from flask import (
    Flask,
    request,
    jsonify,
    render_template,
    session,
    redirect,
    url_for
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from werkzeug.utils import secure_filename

from dotenv import load_dotenv

from database import (
    create_tables,
    get_connection,
    save_material,
    get_user_materials,
    get_material_text,
    delete_material,
    get_dashboard_data,
    save_quiz_result,
    get_topic_improvement,
    get_progress_data
)

from pdf_processor import extract_pdf_text
from scoring import evaluate_quiz
from recommendations import generate_recommendations


# =====================================
# ENVIRONMENT CONFIGURATION
# =====================================

load_dotenv()

# =====================================
# INITIALIZE FLASK APPLICATION
# =====================================

app = Flask(__name__)

app.secret_key = os.getenv("FLASK_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError(
        "FLASK_SECRET_KEY is missing. Add it to your .env file."
    )

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE", "false").lower() == "true",
    MAX_CONTENT_LENGTH=20 * 1024 * 1024
)

create_tables()


# =====================================
# LOGIN REQUIRED DECORATOR
# =====================================

def login_required(route_function):

    @wraps(route_function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:

            if request.path.startswith("/api/") or request.is_json:
                return jsonify({
                    "error": "Please sign in to continue."
                }), 401

            return redirect(url_for("signin"))

        return route_function(*args, **kwargs)

    return wrapper


# =====================================
# HOME PAGE
# =====================================

@app.route("/")
def home():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return render_template("landing.html")


# =====================================
# SIGN IN PAGE
# =====================================

@app.route("/signin")
def signin():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return render_template("signin.html")


# =====================================
# USER REGISTRATION
# =====================================

@app.route("/register", methods=["POST"])
def register():

    data = request.get_json(silent=True) or {}

    username = data.get("username", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not username or not email or not password:
        return jsonify({
            "error": "Please complete all registration fields."
        }), 400

    if len(username) < 3:
        return jsonify({
            "error": "Username must contain at least 3 characters."
        }), 400

    if len(password) < 8:
        return jsonify({
            "error": "Password must contain at least 8 characters."
        }), 400

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT user_id
            FROM Users
            WHERE username = ? OR email = ?
        """, (username, email))

        if cursor.fetchone():
            return jsonify({
                "error": "Username or email already exists."
            }), 409

        password_hash = generate_password_hash(password)

        cursor.execute("""
            INSERT INTO Users
            (username, email, password_hash)
            VALUES (?, ?, ?)
        """, (username, email, password_hash))

        user_id = cursor.lastrowid
        connection.commit()

        session.clear()
        session["user_id"] = user_id
        session["username"] = username

        return jsonify({
            "message": "Account created successfully!",
            "redirect": url_for("dashboard")
        }), 201

    except Exception:
        connection.rollback()
        app.logger.exception("Registration failed")

        return jsonify({
            "error": "Registration failed. Please try again."
        }), 500

    finally:
        connection.close()


# =====================================
# USER LOGIN
# =====================================

@app.route("/login", methods=["POST"])
def login():

    data = request.get_json(silent=True) or {}

    identifier = data.get("username", "").strip()
    password = data.get("password", "")

    if not identifier or not password:
        return jsonify({
            "error": "Please enter your username/email and password."
        }), 400

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT user_id, username, password_hash
            FROM Users
            WHERE username = ? OR email = ?
        """, (identifier, identifier.lower()))

        user = cursor.fetchone()

        if (
            not user
            or not user["password_hash"]
            or not check_password_hash(user["password_hash"], password)
        ):
            return jsonify({
                "error": "Invalid username/email or password."
            }), 401

        session.clear()
        session["user_id"] = user["user_id"]
        session["username"] = user["username"]

        return jsonify({
            "message": "Login successful!",
            "redirect": url_for("dashboard")
        })

    finally:
        connection.close()


# =====================================
# USER LOGOUT
# =====================================

@app.route("/logout", methods=["POST"])
@login_required
def logout():

    session.clear()

    return jsonify({
        "message": "Logged out successfully.",
        "redirect": url_for("home")
    })


# =====================================
# DASHBOARD
# =====================================

@app.route("/dashboard")
@login_required
def dashboard():

    dashboard_data = get_dashboard_data(session["user_id"])

    return render_template(
        "dashboard.html",
        dashboard=dashboard_data,
        username=session.get("username")
    )


# =====================================
# MATERIALS PAGE
# =====================================

@app.route("/materials")
@login_required
def materials():

    materials_list = get_user_materials(session["user_id"])

    return render_template(
        "materials.html",
        materials=materials_list
    )


# =====================================
# UPLOAD PAGE
# =====================================

@app.route("/upload")
@login_required
def upload():

    return render_template("upload.html")


# =====================================
# PDF UPLOAD API
# =====================================

@app.route("/upload-pdf", methods=["POST"])
@login_required
def upload_pdf():

    uploaded_file = request.files.get("file")

    if not uploaded_file or not uploaded_file.filename:
        return jsonify({
            "error": "Please select a PDF file."
        }), 400

    filename = secure_filename(uploaded_file.filename)

    if not filename or not filename.lower().endswith(".pdf"):
        return jsonify({
            "error": "Only PDF files are allowed."
        }), 400

    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".pdf",
            delete=False
        ) as temporary_file:

            temporary_path = temporary_file.name

        uploaded_file.save(temporary_path)

        file_size = os.path.getsize(temporary_path)

        if file_size == 0:
            return jsonify({
                "error": "The uploaded file is empty."
            }), 400

        if file_size > 20 * 1024 * 1024:
            return jsonify({
                "error": "PDF size cannot exceed 20 MB."
            }), 413

        with open(temporary_path, "rb") as file:
            header = file.read(1024)

        if b"%PDF-" not in header:
            return jsonify({
                "error": "The uploaded file is not a valid PDF."
            }), 400

        extracted_data = extract_pdf_text(temporary_path)

        material_id = save_material(
            session["user_id"],
            filename,
            extracted_data["text"],
            extracted_data["page_count"]
        )

        return jsonify({
            "message": "PDF uploaded and processed successfully!",
            "material_id": material_id,
            "filename": filename,
            "page_count": extracted_data["page_count"],
            "character_count": extracted_data["character_count"],
            "redirect": url_for("materials")
        }), 201

    except ValueError as error:

        return jsonify({
            "error": str(error)
        }), 400

    except Exception:

        app.logger.exception("PDF upload failed")

        return jsonify({
            "error": "PDF processing failed. Please try again."
        }), 500

    finally:

        if temporary_path and os.path.exists(temporary_path):
            os.remove(temporary_path)


# =====================================
# GET MATERIAL TEXT API
# =====================================

@app.route("/api/materials/<int:material_id>", methods=["GET"])
@login_required
def material_details(material_id):

    material = get_material_text(
        material_id,
        session["user_id"]
    )

    if not material:
        return jsonify({
            "error": "Material not found."
        }), 404

    return jsonify({
        "material": material
    })


# =====================================
# DELETE MATERIAL API
# =====================================

@app.route("/api/materials/<int:material_id>", methods=["DELETE"])
@login_required
def remove_material(material_id):

    deleted = delete_material(
        material_id,
        session["user_id"]
    )

    if not deleted:
        return jsonify({
            "error": "Material not found."
        }), 404

    return jsonify({
        "message": "Material deleted successfully."
    })

# =====================================
# PROFILE PAGE
# =====================================

@app.route("/profile")
@login_required
def profile():

    return render_template("profile.html")


# =====================================
# RESULTS PAGE
# =====================================

@app.route("/result")
@login_required
def result():

    return render_template("result.html")


# =====================================
# PROGRESS PAGE
# =====================================

@app.route("/progress")
@login_required
def progress():

    progress_data = get_progress_data(session["user_id"])

    return render_template(
        "progress.html",
        overview=progress_data["overview"],
        topics=progress_data["topics"],
        strong_topics=progress_data["strong_topics"],
        weak_topics=progress_data["weak_topics"],
        recent_attempts=progress_data["recent_attempts"]
    )


# =====================================
# SUBMIT QUIZ API
# =====================================


# =====================================
# QUIZ PAGE
# =====================================

@app.route("/quiz")
@login_required
def quiz():

    material_id = request.args.get("material_id", type=int)

    if not material_id:
        return redirect(url_for("materials"))

    material = get_material_text(
        material_id,
        session["user_id"]
    )

    if not material:
        return redirect(url_for("materials"))

    return render_template(
        "quiz.html",
        material_id=material_id,
        material_name=material["filename"]
    )


# =====================================
# GENERATE AI QUIZ API
# =====================================

@app.route("/api/generate-quiz", methods=["POST"])
@login_required
def generate_ai_quiz():

    data = request.get_json(silent=True) or {}

    material_id = data.get("material_id")

    if not material_id:
        return jsonify({"error": "Material ID is required."}), 400

    try:
        material_id = int(material_id)

        material = get_material_text(
            material_id,
            session["user_id"]
        )

        if not material:
            return jsonify({"error": "Material not found."}), 404

        questions = generate_questions(
            material["extracted_text"],
            question_count=5
        )

        # Keep the answer key on the server during this quiz.
        session["active_quiz"] = {
            "material_id": material_id,
            "questions": questions
        }

        # Do not send correct answers to the browser.
        public_questions = []

        for index, question in enumerate(questions):

            public_questions.append({
                "id": index,
                "question": question["question"],
                "options": question["options"],
                "topic": question["topic"]
            })

        return jsonify({
            "message": "Quiz generated successfully!",
            "questions": public_questions
        })

    except (ValueError, TypeError) as error:

        return jsonify({"error": str(error)}), 400

    except Exception:

        app.logger.exception("AI quiz generation failed")

        return jsonify({
            "error": "Unable to generate your quiz. Please try again."
        }), 500


# =====================================
# SUBMIT QUIZ API
# =====================================

@app.route("/submit-quiz", methods=["POST"])
@login_required
def submit_quiz():

    data = request.get_json(silent=True) or {}

    answers = data.get("answers")

    if not isinstance(answers, list):
        return jsonify({
            "error": "Quiz answers are missing or invalid."
        }), 400

    active_quiz = session.get("active_quiz")

    if not active_quiz:
        return jsonify({
            "error": "No active quiz found. Generate a new quiz."
        }), 400

    try:

        user_id = session["user_id"]
        material_id = active_quiz["material_id"]
        questions = active_quiz["questions"]

        if len(answers) != len(questions):
            return jsonify({
                "error": "Please answer every question."
            }), 400

        submitted_answers = {
            int(answer["question_id"]): answer["answer"]
            for answer in answers
        }

        if set(submitted_answers.keys()) != set(range(len(questions))):
            return jsonify({
                "error": "Some quiz answers are missing."
            }), 400

        evaluation_questions = []

        for index, question in enumerate(questions):

            student_answer = submitted_answers[index]

            if student_answer not in question["options"]:
                return jsonify({
                    "error": "An invalid answer was submitted."
                }), 400

            evaluation_questions.append({
                "topic": question["topic"],
                "correct_answer": question["correct_answer"],
                "student_answer": student_answer
            })

        result = evaluate_quiz(evaluation_questions)

        save_quiz_result(
            user_id,
            material_id,
            result
        )

        recommendations = generate_recommendations(
            result["topics"]
        )

        # Remove the active quiz after successful submission.
        session.pop("active_quiz", None)

        return jsonify({
            "message": "Quiz submitted successfully!",
            "results": result,
            "recommendations": recommendations,
            "questions": [
                {
                    "question": question["question"],
                    "correct_answer": question["correct_answer"],
                    "explanation": question["explanation"],
                    "topic": question["topic"]
                }
                for question in questions
            ],
            "submitted_answers": submitted_answers
        })

    except (KeyError, TypeError, ValueError) as error:

        return jsonify({
            "error": str(error)
        }), 400

    except Exception:

        app.logger.exception("Quiz submission failed")

        return jsonify({
            "error": "Quiz submission failed. Please try again."
        }), 500



# =====================================
# TOPIC IMPROVEMENT API
# =====================================

@app.route("/topic-improvement", methods=["GET"])
@login_required
def topic_improvement():

    material_id = request.args.get("material_id")
    topic = request.args.get("topic")

    if not material_id or not topic:
        return jsonify({
            "error": "material_id and topic are required."
        }), 400

    try:
        result = get_topic_improvement(
            session["user_id"],
            int(material_id),
            topic
        )

        return jsonify(result)

    except (ValueError, TypeError) as error:

        return jsonify({
            "error": str(error)
        }), 400


# =====================================
# FILE SIZE ERROR
# =====================================

@app.errorhandler(413)
def file_too_large(error):

    return jsonify({
        "error": "File is too large. Maximum size is 20 MB."
    }), 413




if __name__ == "__main__":
    app.run(
        debug=os.getenv("FLASK_DEBUG", "true").lower() == "true"
    )
