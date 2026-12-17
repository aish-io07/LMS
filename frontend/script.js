
const API = "http://127.0.0.1:5000";

let allBooks = [];
let showSavedOnly = false;
let currentUserId = null;
let selectedReviewBookId = null;
let currentReviewId = null;


// ==========================================
// PAGE ELEMENTS
// ==========================================

const loginPage = document.getElementById("loginPage");
const adminDashboard = document.getElementById("adminDashboard");
const studentDashboard = document.getElementById("studentDashboard");
const logoutBtn = document.getElementById("logoutBtn");


// ==========================================
// PAGE DISPLAY
// ==========================================

function showPage(page) {
    loginPage.classList.add("hidden");
    adminDashboard.classList.add("hidden");
    studentDashboard.classList.add("hidden");

    page.classList.remove("hidden");
    logoutBtn.classList.remove("hidden");
}


// ==========================================
// HTML SECURITY
// ==========================================

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[char]);
}


// ==========================================
// FORMAT DATE AND TIME (IST)
// ==========================================

function formatDateTime(dateValue) {
    if (!dateValue) return "Date unavailable";

    const localDateString = String(dateValue).replace(" GMT", "");
    const date = new Date(localDateString);

    if (isNaN(date.getTime())) {
        return "Date unavailable";
    }

    return date.toLocaleString("en-IN", {
        timeZone: "Asia/Kolkata",
        dateStyle: "medium",
        timeStyle: "short"
    });
}


// ==========================================
// LOGIN
// ==========================================

document.getElementById("loginForm").addEventListener("submit", async function(e) {
    e.preventDefault();

    const message = document.getElementById("loginMessage");
    message.textContent = "Logging in...";

    try {
        const response = await fetch(`${API}/api/login`, {
            method: "POST",
            credentials: "include",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                email: document.getElementById("email").value,
                password: document.getElementById("password").value
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Login failed");
        }

        if (data.user.role === "admin") {

            currentUserId = data.user.user_id;

            document.getElementById("adminName").textContent = data.user.name;

            showPage(adminDashboard);
            await loadBooks();

        } else {

            currentUserId = data.user.user_id;

            document.getElementById("studentName").textContent = data.user.name;

            showPage(studentDashboard);
            await loadBooks();
        }

        message.textContent = "";

    } catch (error) {
        message.textContent = error.message;
    }
});


// ==========================================
// LOAD BOOKS
// ==========================================

async function loadBooks() {
    try {
        const response = await fetch(`${API}/api/books`, {
            credentials: "include"
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Unable to load books");
        }

        allBooks = data.books || [];

        renderAdminBooks();
        renderStudentBooks();

    } catch (error) {
        console.error(error);
        document.getElementById("studentBooks").textContent = error.message;
    }
}


// ==========================================
// GET PDF URL
// ==========================================

function getPdfUrl(path) {
    if (path.startsWith("http://") || path.startsWith("https://")) {
        return path;
    }

    return API + path;
}


// ==========================================
// ADMIN BOOK LIST
// ==========================================

function renderAdminBooks() {
    const container = document.getElementById("adminBooks");
    container.innerHTML = "";

    if (allBooks.length === 0) {
        container.textContent = "No books added yet.";
        return;
    }

    allBooks.forEach(book => {

        const card = document.createElement("div");
        card.className = "book-card";

        card.innerHTML = `
            <h3>${escapeHTML(book.book_title)}</h3>

            <p>Author: ${escapeHTML(book.book_author || "Not specified")}</p>
            <p>Category: ${escapeHTML(book.book_segment)}</p>
            <p>Department: ${escapeHTML(book.book_stream || "General")}</p>

            <a href="${escapeHTML(getPdfUrl(book.book_pdf_path))}"
               target="_blank" rel="noopener">View PDF</a>

            <br><br>

            <button class="edit-book-btn">Edit Book</button>
            <button class="delete-book-btn">Delete Book</button>
        `;

        card.querySelector(".edit-book-btn").addEventListener("click", () => {
            editBook(book);
        });

        card.querySelector(".delete-book-btn").addEventListener("click", () => {
            deleteBook(book.book_id);
        });

        container.appendChild(card);
    });
}


// ==========================================
// EDIT BOOK
// ==========================================

async function editBook(book) {

    const title = prompt("Enter book title:", book.book_title);
    if (title === null) return;

    const author = prompt("Enter author:", book.book_author || "");
    if (author === null) return;

    const category = prompt(
        "Enter category (E-Curricular or Others):",
        book.book_segment
    );
    if (category === null) return;

    const department = prompt(
        "Enter department:",
        book.book_stream || ""
    );
    if (department === null) return;

    const subject = prompt(
        "Enter subject:",
        book.book_subject || ""
    );
    if (subject === null) return;

    const description = prompt(
        "Enter description:",
        book.book_description || ""
    );
    if (description === null) return;

    const pdfLink = prompt(
        "Enter PDF link:",
        book.book_pdf_path
    );
    if (pdfLink === null) return;

    if (!title.trim() || !["E-Curricular", "Others"].includes(category)) {
        alert("Please enter a valid title and category.");
        return;
    }

    try {
        const response = await fetch(`${API}/api/books/${book.book_id}`, {
            method: "PUT",
            credentials: "include",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                book_title: title,
                book_author: author,
                book_segment: category,
                book_stream: department,
                book_subject: subject,
                book_description: description,
                book_pdf_path: pdfLink
            })
        });

        const data = await response.json();

        if (data.status === "success") {
            alert("Book updated successfully!");
            window.location.reload();
        } else {
            alert(data.message || "Unable to update book.");
        }

    } catch (error) {
        console.error(error);
        alert("Something went wrong while editing the book.");
    }
}


// ==========================================
// DELETE BOOK
// ==========================================

async function deleteBook(bookId) {

    const confirmDelete = confirm(
        "Are you sure you want to delete this book?"
    );

    if (!confirmDelete) return;

    try {
        const response = await fetch(`${API}/api/books/${bookId}`, {
            method: "DELETE",
            credentials: "include"
        });

        const data = await response.json();

        if (data.status === "success") {
            alert("Book deleted successfully!");
            window.location.reload();
        } else {
            alert(data.message || "Unable to delete book.");
        }

    } catch (error) {
        alert("Something went wrong while deleting the book.");
        console.error(error);
    }
}


// ==========================================
// STUDENT BOOK LIST
// ==========================================

function renderStudentBooks() {

    const container = document.getElementById("studentBooks");
    container.innerHTML = "";

    const category = document.getElementById("categoryFilter").value;
    const department = document.getElementById("departmentFilter").value;

    const savedBooks = JSON.parse(localStorage.getItem("savedBooks") || "[]");

    const filtered = allBooks.filter(book => {

        const categoryMatch =
            category === "All" || book.book_segment === category;

        const departmentMatch =
            department === "All" || book.book_stream === department;

        const savedMatch =
            !showSavedOnly || savedBooks.includes(Number(book.book_id));

        return categoryMatch && departmentMatch && savedMatch;
    });

    if (filtered.length === 0) {
        container.textContent = "No books found.";
        return;
    }

    filtered.forEach(book => {

        const isSaved = savedBooks.includes(Number(book.book_id));

        const card = document.createElement("div");
        card.className = "book-card";

        card.innerHTML = `
            <h3>${escapeHTML(book.book_title)}</h3>

            <p>Author: ${escapeHTML(book.book_author || "Not specified")}</p>
            <p>Category: ${escapeHTML(book.book_segment)}</p>
            <p>Department: ${escapeHTML(book.book_stream || "General")}</p>
            <p>Subject: ${escapeHTML(book.book_subject || "General")}</p>
            <p>${escapeHTML(book.book_description || "")}</p>

            <div class="book-actions">

                <a href="${escapeHTML(getPdfUrl(book.book_pdf_path))}"
                   target="_blank" rel="noopener">View / Download</a>

                <button type="button" class="save-btn">
                    ${isSaved ? "Remove Saved" : "Save Book"}
                </button>

                <button type="button" class="review-btn">
                    Write / View Review
                </button>

            </div>
        `;

        card.querySelector(".save-btn").addEventListener("click", () => {
            toggleSaved(book.book_id);
        });

        card.querySelector(".review-btn").addEventListener("click", () => {
            openReviewSection(book);
        });

        container.appendChild(card);
    });
}


// ==========================================
// SAVE BOOKS
// ==========================================

function toggleSaved(bookId) {

    let saved = JSON.parse(localStorage.getItem("savedBooks") || "[]");

    bookId = Number(bookId);

    if (saved.includes(bookId)) {
        saved = saved.filter(id => Number(id) !== bookId);
    } else {
        saved.push(bookId);
    }

    localStorage.setItem("savedBooks", JSON.stringify(saved));

    renderStudentBooks();
}


// ==========================================
// OPEN REVIEW SECTION
// ==========================================

async function openReviewSection(book) {

    selectedReviewBookId = Number(book.book_id);
    currentReviewId = null;

    const section = document.getElementById("reviewsSection");

    section.classList.remove("hidden");

    document.getElementById("reviewBookTitle").textContent =
        "Reviews for: " + book.book_title;

    document.getElementById("reviewText").value = "";

    document.getElementById("reviewMessage").textContent = "";

    document.getElementById("submitReviewBtn").textContent =
        "Submit Review";

    await loadBookReviews();

    section.scrollIntoView({
        behavior: "smooth",
        block: "start"
    });
}


// ==========================================
// LOAD REVIEWS
// ==========================================

async function loadBookReviews() {

    const container = document.getElementById("bookReviews");

    container.innerHTML = "Loading reviews...";

    try {

        const response = await fetch(
            `${API}/api/books/${selectedReviewBookId}/reviews`,
            {
                credentials: "include"
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Unable to load reviews");
        }

        const reviews = data.reviews || [];

        container.innerHTML = "";

        const ownReview = reviews.find(
            review => Number(review.review_by) === Number(currentUserId)
        );

        const reviewText = document.getElementById("reviewText");
        const submitButton = document.getElementById("submitReviewBtn");

        if (ownReview) {

            currentReviewId = ownReview.review_id;

            reviewText.value = ownReview.review_text;

            submitButton.textContent = "Update Review";

        } else {

            currentReviewId = null;

            reviewText.value = "";

            submitButton.textContent = "Submit Review";
        }

        if (reviews.length === 0) {

            container.textContent = "No reviews yet. Be the first to review this book!";

            return;
        }

        reviews.forEach(review => {

            const reviewCard = document.createElement("div");
            reviewCard.className = "review-card";

            const isOwnReview =
                Number(review.review_by) === Number(currentUserId);

            const date = formatDateTime(review.reviewed_on);

            reviewCard.innerHTML = `
                <h3>${escapeHTML(review.user_name)}</h3>

                <p>${escapeHTML(review.review_text)}</p>

                <small>Reviewed on: ${escapeHTML(date)}</small>

                ${isOwnReview ? `
                    <div class="review-actions">
                        <button type="button" class="edit-review-btn">
                            Edit My Review
                        </button>

                        <button type="button" class="history-btn">
                            View Review History
                        </button>
                    </div>
                ` : ""}
            `;

            if (isOwnReview) {

                reviewCard.querySelector(".edit-review-btn")
                    .addEventListener("click", () => {

                        document.getElementById("reviewText").value =
                            review.review_text;

                        currentReviewId = review.review_id;

                        document.getElementById("submitReviewBtn").textContent =
                            "Update Review";

                        document.getElementById("reviewForm")
                            .scrollIntoView({
                                behavior: "smooth",
                                block: "center"
                            });
                    });

                reviewCard.querySelector(".history-btn")
                    .addEventListener("click", () => {
                        loadReviewHistory(review.review_id);
                    });
            }

            container.appendChild(reviewCard);
        });

    } catch (error) {

        console.error(error);
        container.textContent = error.message;
    }
}


// ==========================================
// SUBMIT OR UPDATE REVIEW
// ==========================================

document.getElementById("reviewForm").addEventListener(
    "submit",
    async function(e) {

        e.preventDefault();

        const reviewText =
            document.getElementById("reviewText").value.trim();

        const message =
            document.getElementById("reviewMessage");

        if (!reviewText) {
            message.textContent = "Please write a review first.";
            return;
        }

        const isEditing = currentReviewId !== null;

        const url = isEditing
            ? `${API}/api/reviews/${currentReviewId}`
            : `${API}/api/reviews`;

        try {

            message.textContent = isEditing
                ? "Updating review..."
                : "Submitting review...";

            const response = await fetch(url, {

                method: isEditing ? "PUT" : "POST",

                credentials: "include",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify(
                    isEditing
                        ? { review_text: reviewText }
                        : {
                            book_id: selectedReviewBookId,
                            review_text: reviewText
                        }
                )
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.message || "Review operation failed");
            }

            message.textContent = data.message;

            await loadBookReviews();

        } catch (error) {

            message.textContent = error.message;
            console.error(error);
        }
    }
);


// ==========================================
// VIEW REVIEW HISTORY
// ==========================================

async function loadReviewHistory(reviewId) {

    const container = document.getElementById("bookReviews");

    try {

        const response = await fetch(
            `${API}/api/reviews/${reviewId}/history`,
            {
                credentials: "include"
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Unable to load history");
        }

        const history = data.history || [];

        let historyHTML = `
            <div class="review-history">
                <h3>Review History</h3>
        `;

        if (history.length === 0) {

            historyHTML += "<p>No previous edits found.</p>";

        } else {

            history.forEach(item => {

                const date = formatDateTime(item.edited_on);

                historyHTML += `
                    <div class="history-item">

                        <p>${escapeHTML(item.old_review_text)}</p>

                        <small>
                            Edited on: ${escapeHTML(date)}
                        </small>

                    </div>
                `;
            });
        }

        historyHTML += `
                <button type="button" id="backToReviewsBtn">
                    Back to Reviews
                </button>
            </div>
        `;

        container.innerHTML = historyHTML;

        document.getElementById("backToReviewsBtn")
            .addEventListener("click", loadBookReviews);

    } catch (error) {

        console.error(error);
        alert(error.message);
    }
}


// ==========================================
// CATEGORY FILTERS
// ==========================================

document.getElementById("categoryFilter")
    .addEventListener("change", renderStudentBooks);

document.getElementById("departmentFilter")
    .addEventListener("change", renderStudentBooks);

document.getElementById("showSavedBtn").addEventListener("click", () => {

    showSavedOnly = true;
    renderStudentBooks();

});

document.getElementById("showAllBtn").addEventListener("click", () => {

    showSavedOnly = false;
    renderStudentBooks();

});


// ==========================================
// PDF TYPE SELECTION
// ==========================================

const pdfType = document.getElementById("pdfType");
const uploadField = document.getElementById("uploadField");
const linkField = document.getElementById("linkField");

function updatePdfFields() {

    const isUpload = pdfType.value === "upload";

    uploadField.classList.toggle("hidden", !isUpload);
    linkField.classList.toggle("hidden", isUpload);

    uploadField.querySelector("input").required = isUpload;
    linkField.querySelector("input").required = !isUpload;
}

pdfType.addEventListener("change", updatePdfFields);

updatePdfFields();


// ==========================================
// ADMIN ADD BOOK
// ==========================================

document.getElementById("bookForm").addEventListener(
    "submit",
    async function(e) {

        e.preventDefault();

        const message = document.getElementById("uploadMessage");

        message.textContent = "Adding book...";

        const formData = new FormData(this);

        try {

            const response = await fetch(`${API}/api/books`, {

                method: "POST",

                credentials: "include",

                body: formData
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.message || "Book upload failed");
            }

            message.textContent = data.message;

            this.reset();

            updatePdfFields();

            await loadBooks();

        } catch (error) {

            message.textContent = error.message;
        }
    }
);


// ==========================================
// LOGOUT
// ==========================================

async function logout() {

    try {

        await fetch(`${API}/api/logout`, {
            method: "POST",
            credentials: "include"
        });

    } catch (error) {

        console.error(error);
    }

    allBooks = [];
    showSavedOnly = false;
    currentUserId = null;
    selectedReviewBookId = null;
    currentReviewId = null;

    logoutBtn.classList.add("hidden");

    adminDashboard.classList.add("hidden");
    studentDashboard.classList.add("hidden");

    document.getElementById("reviewsSection").classList.add("hidden");

    loginPage.classList.remove("hidden");

    document.getElementById("loginForm").reset();
    document.getElementById("loginMessage").textContent = "";
}


// LOGOUT BUTTON
logoutBtn.addEventListener("click", logout);
