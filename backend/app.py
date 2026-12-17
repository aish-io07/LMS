from flask import Flask, jsonify, request, session
from flask_cors import CORS
from werkzeug.security import generate_password_hash
import mysql.connector
from werkzeug.security import check_password_hash
import os
import uuid
from werkzeug.utils import secure_filename
from flask import send_from_directory

from database import get_db_connection


app = Flask(__name__)
app.secret_key = "change-this-development-secret"
CORS(app, supports_credentials=True)

UPLOAD_FOLDER = os.path.join(app.root_path, "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024

# Home Route
@app.route("/")
def home():
    return jsonify({
        "message": "Digital Library Management System API is running!"
    })


# Test MySQL Database Connection
@app.route("/test-db")
def test_database():

    connection = get_db_connection()

    if connection:
        connection.close()

        return jsonify({
            "status": "success",
            "message": "MySQL Database Connected Successfully!"
        })

    return jsonify({
        "status": "error",
        "message": "Database Connection Failed!"
    }), 500


# Student Registration API
@app.route("/api/register", methods=["POST"])
def register():

    data = request.get_json()

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Invalid request data"
        }), 400

    name = data.get("name", "")
    email = data.get("email", "")
    password = data.get("password", "")
    dob = data.get("dob") or None
    reg_id = data.get("reg_id") or None

    if not all(isinstance(value, str) for value in [name, email, password]):
        return jsonify({
            "status": "error",
            "message": "Invalid input format"
        }), 400

    name = name.strip()
    email = email.strip().lower()

    if not name or not email or not password:
        return jsonify({
            "status": "error",
            "message": "Name, email and password are required"
        }), 400

    if len(password) < 8:
        return jsonify({
            "status": "error",
            "message": "Password must contain at least 8 characters"
        }), 400

    hashed_password = generate_password_hash(password)

    connection = get_db_connection()

    if connection is None:
        return jsonify({
            "status": "error",
            "message": "Database connection failed"
        }), 500

    cursor = None

    try:
        cursor = connection.cursor()

        query = """
            INSERT INTO User_Master
            (user_name, user_email, user_password,
             user_dob, user_reg_id)
            VALUES (%s, %s, %s, %s, %s)
        """

        values = (name, email, hashed_password, dob, reg_id)

        cursor.execute(query, values)
        connection.commit()

        return jsonify({
            "status": "success",
            "message": "Student registered successfully!"
        }), 201

    except mysql.connector.IntegrityError:
        connection.rollback()

        return jsonify({
            "status": "error",
            "message": "Email or registration ID already exists"
        }), 409

    except mysql.connector.Error:
        connection.rollback()

        return jsonify({
            "status": "error",
            "message": "Registration failed"
        }), 500

    finally:
        if cursor:
            cursor.close()

        connection.close()


# User Login API
@app.route("/api/login", methods=["POST"])
def login():

    data = request.get_json()

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Invalid request"
        }), 400

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({
            "status": "error",
            "message": "Email and password are required"
        }), 400

    connection = get_db_connection()

    if connection is None:
        return jsonify({
            "status": "error",
            "message": "Database connection failed"
        }), 500

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT user_id, user_name, user_email,
                   user_password, user_role
            FROM User_Master
            WHERE user_email = %s
            """,
            (email,)
        )

        user = cursor.fetchone()

        if user and check_password_hash(
            user["user_password"], password
        ):
            session["user_id"] = user["user_id"]
            session["user_role"] = user["user_role"]
            session["user_name"] = user["user_name"]

            return jsonify({
                "status": "success",
                "message": "Login successful!",
                "user": {
                    "user_id": user["user_id"],
                    "name": user["user_name"],
                    "email": user["user_email"],
                    "role": user["user_role"]
                }
            }), 200

        return jsonify({
            "status": "error",
            "message": "Invalid email or password"
        }), 401

    except mysql.connector.Error:
        return jsonify({
            "status": "error",
            "message": "Login failed"
        }), 500

    finally:
        if cursor:
            cursor.close()
        connection.close()


# Admin Book Upload API
@app.route("/api/books", methods=["POST"])
def add_book():

    if "user_id" not in session or session.get("user_role") != "admin":
        return jsonify({
            "status": "error",
            "message": "Admin login required"
        }), 403

    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip()
    segment = request.form.get("segment", "").strip()
    stream = request.form.get("stream", "").strip()
    subject = request.form.get("subject", "").strip()
    description = request.form.get("description", "").strip()
    pdf_type = request.form.get("pdf_type", "").strip()

    if not title or not segment or not pdf_type:
        return jsonify({
            "status": "error",
            "message": "Title, category and PDF type are required"
        }), 400

    if segment not in ["E-Curricular", "Others"]:
        return jsonify({
            "status": "error",
            "message": "Invalid book category"
        }), 400

    if pdf_type not in ["upload", "link"]:
        return jsonify({
            "status": "error",
            "message": "Invalid PDF type"
        }), 400

    if pdf_type == "upload":
        file = request.files.get("pdf")

        if not file or not file.filename:
            return jsonify({
                "status": "error",
                "message": "Please select a PDF file"
            }), 400

        if not file.filename.lower().endswith(".pdf"):
            return jsonify({
                "status": "error",
                "message": "Only PDF files are allowed"
            }), 400

        filename = secure_filename(file.filename)

        if not filename:
            return jsonify({
                "status": "error",
                "message": "Invalid filename"
            }), 400

        filename = f"{uuid.uuid4().hex}_{filename}"
        file.save(os.path.join(UPLOAD_FOLDER, filename))
        pdf_path = f"/uploads/{filename}"

    else:
        pdf_path = request.form.get("pdf_link", "").strip()

        if not pdf_path.startswith(("https://", "http://")):
            return jsonify({
                "status": "error",
                "message": "Enter a valid PDF link"
            }), 400

    connection = get_db_connection()

    if connection is None:
        return jsonify({
            "status": "error",
            "message": "Database connection failed"
        }), 500

    cursor = None

    try:
        cursor = connection.cursor()

        query = """
            INSERT INTO Book_Master
            (book_title, book_author, book_segment, book_stream,
             book_subject, book_description, book_pdf_type,
             book_pdf_path, uploaded_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        values = (
            title, author, segment, stream or None,
            subject or None, description or None,
            pdf_type, pdf_path, session["user_id"]
        )

        cursor.execute(query, values)
        connection.commit()

        return jsonify({
            "status": "success",
            "message": "Book added successfully!",
            "book_id": cursor.lastrowid
        }), 201

    except mysql.connector.Error:
        connection.rollback()
        return jsonify({
            "status": "error",
            "message": "Unable to add book"
        }), 500

    finally:
        if cursor:
            cursor.close()
        connection.close()


# Serve uploaded PDF files
@app.route("/uploads/<filename>")
def serve_pdf(filename):
    return send_from_directory(
        UPLOAD_FOLDER,
        filename,
        as_attachment=False
    )


# Get all active books
@app.route("/api/books", methods=["GET"])
def get_books():

    connection = get_db_connection()

    if connection is None:
        return jsonify({"status": "error", "message": "Database error"}), 500

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT book_id, book_title, book_author,
                   book_segment, book_stream, book_subject,
                   book_description, book_pdf_type, book_pdf_path
            FROM Book_Master
            WHERE is_active = TRUE
            ORDER BY created_at DESC
        """)

        books = cursor.fetchall()

        return jsonify({
            "status": "success",
            "books": books
        })

    finally:
        if cursor:
            cursor.close()
        connection.close()

@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({
        "status": "success",
        "message": "Logged out successfully"
    })


@app.route("/api/books/<int:book_id>", methods=["DELETE"])
def delete_book(book_id):
    if session.get("user_role") != "admin":
        return jsonify({
            "status": "error",
            "message": "Unauthorized access"
        }), 403

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE Book_Master SET is_active = FALSE WHERE book_id = %s",
        (book_id,)
    )

    conn.commit()

    cursor.close()
    conn.close()

    return jsonify({
        "status": "success",
        "message": "Book deleted successfully!"
    })


# EDIT BOOK
@app.route("/api/books/<int:book_id>", methods=["PUT"])
def edit_book(book_id):
    if session.get("user_role") != "admin":
        return jsonify({
            "status": "error",
            "message": "Unauthorized access"
        }), 403

    data = request.get_json()

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE Book_Master
        SET book_title = %s,
            book_author = %s,
            book_segment = %s,
            book_stream = %s,
            book_subject = %s,
            book_description = %s,
            book_pdf_path = %s
        WHERE book_id = %s AND is_active = TRUE
    """, (
        data["book_title"],
        data.get("book_author"),
        data["book_segment"],
        data.get("book_stream"),
        data.get("book_subject"),
        data.get("book_description"),
        data["book_pdf_path"],
        book_id
    ))

    conn.commit()
    updated = cursor.rowcount

    cursor.close()
    conn.close()

    if updated == 0:
        return jsonify({
            "status": "error",
            "message": "Book not found"
        }), 404

    return jsonify({
        "status": "success",
        "message": "Book updated successfully!"
    })


# ==========================================
# BOOK REVIEW SYSTEM
# ==========================================

# 1. ADD A REVIEW
@app.route("/api/reviews", methods=["POST"])
def add_review():

    if session.get("user_role") != "student":
        return jsonify({
            "status": "error",
            "message": "Only students can submit reviews"
        }), 403

    data = request.get_json(silent=True) or {}

    book_id = data.get("book_id")
    review_text = data.get("review_text", "").strip()
    user_id = session.get("user_id")

    if not book_id or not review_text:
        return jsonify({
            "status": "error",
            "message": "Book ID and review text are required"
        }), 400

    conn = get_db_connection()

    if conn is None:
        return jsonify({"status": "error", "message": "Database error"}), 500

    cursor = None

    try:
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT book_id FROM Book_Master
            WHERE book_id = %s AND is_active = TRUE
        """, (book_id,))

        if not cursor.fetchone():
            return jsonify({
                "status": "error",
                "message": "Book not found"
            }), 404

        cursor.execute("""
            INSERT INTO Review_Master
            (book_id, review_by, review_text)
            VALUES (%s, %s, %s)
        """, (book_id, user_id, review_text))

        conn.commit()

        return jsonify({
            "status": "success",
            "message": "Review submitted successfully!"
        }), 201

    except mysql.connector.IntegrityError:
        conn.rollback()
        return jsonify({
            "status": "error",
            "message": "You have already reviewed this book"
        }), 409

    except Exception:
        conn.rollback()
        return jsonify({
            "status": "error",
            "message": "Could not submit review"
        }), 500

    finally:
        if cursor:
            cursor.close()
        conn.close()


# 2. GET REVIEWS FOR A BOOK
@app.route("/api/books/<int:book_id>/reviews", methods=["GET"])
def get_reviews(book_id):

    if not session.get("user_id"):
        return jsonify({
            "status": "error",
            "message": "Please log in"
        }), 401

    conn = get_db_connection()
    cursor = None

    if conn is None:
        return jsonify({"status": "error", "message": "Database error"}), 500

    try:
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT r.review_id, r.book_id, r.review_by,
                   r.review_text, r.reviewed_on,
                   u.user_name
            FROM Review_Master r
            JOIN User_Master u ON r.review_by = u.user_id
            WHERE r.book_id = %s
            ORDER BY r.reviewed_on DESC
        """, (book_id,))

        reviews = cursor.fetchall()

        return jsonify({
            "status": "success",
            "reviews": reviews
        })

    finally:
        if cursor:
            cursor.close()
        conn.close()


# 3. EDIT AN EXISTING REVIEW
@app.route("/api/reviews/<int:review_id>", methods=["PUT"])
def edit_review(review_id):

    if session.get("user_role") != "student":
        return jsonify({
            "status": "error",
            "message": "Only students can edit reviews"
        }), 403

    data = request.get_json(silent=True) or {}
    new_review = data.get("review_text", "").strip()
    user_id = session.get("user_id")

    if not new_review:
        return jsonify({
            "status": "error",
            "message": "Review text cannot be empty"
        }), 400

    conn = get_db_connection()

    if conn is None:
        return jsonify({"status": "error", "message": "Database error"}), 500

    cursor = None

    try:
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT review_text FROM Review_Master
            WHERE review_id = %s AND review_by = %s
        """, (review_id, user_id))

        review = cursor.fetchone()

        if not review:
            return jsonify({
                "status": "error",
                "message": "Review not found or unauthorized"
            }), 404

        old_review = review["review_text"]

        # Save the previous review in history
        cursor.execute("""
            INSERT INTO Review_History
            (review_id, old_review_text)
            VALUES (%s, %s)
        """, (review_id, old_review))

        # Update the current review
        cursor.execute("""
            UPDATE Review_Master
            SET review_text = %s
            WHERE review_id = %s AND review_by = %s
        """, (new_review, review_id, user_id))

        conn.commit()

        return jsonify({
            "status": "success",
            "message": "Review updated successfully!"
        })

    except Exception:
        conn.rollback()
        return jsonify({
            "status": "error",
            "message": "Could not update review"
        }), 500

    finally:
        if cursor:
            cursor.close()
        conn.close()


# 4. GET REVIEW HISTORY
@app.route("/api/reviews/<int:review_id>/history", methods=["GET"])
def get_review_history(review_id):

    if not session.get("user_id"):
        return jsonify({
            "status": "error",
            "message": "Please log in"
        }), 401

    conn = get_db_connection()
    cursor = None

    if conn is None:
        return jsonify({"status": "error", "message": "Database error"}), 500

    try:
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT history_id, old_review_text, edited_on
            FROM Review_History
            WHERE review_id = %s
            ORDER BY edited_on DESC
        """, (review_id,))

        history = cursor.fetchall()

        return jsonify({
            "status": "success",
            "history": history
        })

    finally:
        if cursor:
            cursor.close()
        conn.close()


# Run Flask Application
if __name__ == "__main__":
    app.run(debug=True)
