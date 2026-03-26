from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import os
import time
from authlib.integrations.flask_client import OAuth

app = Flask(__name__)
app.secret_key = "secret123"

UPLOAD_FOLDER = "static/uploads"

# -------------------------------
# GOOGLE AUTH SETUP
# -------------------------------
oauth = OAuth(app)

google = oauth.register(
    name='google',
    client_id='YOUR_GOOGLE_CLIENT_ID',
    client_secret='YOUR_GOOGLE_CLIENT_SECRET',
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={'scope': 'openid email profile'}
)

# -------------------------------
# HOME PAGE
# -------------------------------
@app.route("/")
def home():
    return render_template("index.html")

# -------------------------------
# LOGIN
# -------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, password)
        )

        user = cursor.fetchone()
        conn.close()

        if user:
            session["user"] = username
            return redirect("/admin")

    return render_template("login.html")

# -------------------------------
# ADMIN PANEL
# -------------------------------
@app.route("/admin", methods=["GET", "POST"])
def admin():

    if session.get("user") != "admin":
        return redirect("/login")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    if request.method == "POST":
        file = request.files["image"]
        category = request.form["category"]

        folder_path = os.path.join(UPLOAD_FOLDER, category)
        os.makedirs(folder_path, exist_ok=True)

        filename = str(int(time.time())) + "_" + file.filename
        file.save(os.path.join(folder_path, filename))

        cursor.execute(
            "INSERT INTO images(filename, category) VALUES (?, ?)",
            (filename, category)
        )

        conn.commit()
        conn.close()

        # ✅ redirect to admin category page
        return redirect(f"/admin/category/{category}")

    return render_template("admin.html")

# -------------------------------
# ADMIN CATEGORY PAGE
# -------------------------------
@app.route("/admin/category/<name>")
def admin_category(name):

    if session.get("user") != "admin":
        return redirect("/login")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id, filename FROM images WHERE category=?",
        (name,)
    )

    images = cursor.fetchall()
    conn.close()

    return render_template(
        "admin_category.html",
        images=images,
        category=name
    )

# -------------------------------
# CUSTOMER CATEGORY PAGE
# -------------------------------
@app.route("/category/<name>")
def category(name):

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id, filename FROM images WHERE category=?",
        (name,)
    )

    images = cursor.fetchall()
    conn.close()

    return render_template(
        "category.html",
        images=images,
        category=name
    )

# -------------------------------
# DELETE IMAGE (ADMIN ONLY)
# -------------------------------
@app.route("/delete/<int:image_id>", methods=["POST"])
def delete_image(image_id):

    if session.get("user") != "admin":
        return "Unauthorized", 403

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT filename, category FROM images WHERE id=?",
        (image_id,)
    )
    image = cursor.fetchone()

    if image:
        filename, category = image
        path = os.path.join(UPLOAD_FOLDER, category, filename)

        if os.path.exists(path):
            os.remove(path)

        cursor.execute("DELETE FROM images WHERE id=?", (image_id,))
        conn.commit()

    conn.close()
    return redirect(request.referrer or "/admin")

# -------------------------------
# RUN APP
# -------------------------------
if __name__ == "__main__":
    app.run(debug=True)