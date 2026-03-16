from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import os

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
    client_kwargs={
        'scope': 'openid email profile'
    }
)

# -------------------------------
# HOME PAGE
# -------------------------------

@app.route("/")
def home():
    return render_template("index.html")

# -------------------------------
# NORMAL LOGIN
# -------------------------------

@app.route("/login", methods=["GET","POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username,password)
        )

        user = cursor.fetchone()
        conn.close()

        if user:
            session["user"] = username
            return redirect("/admin")

    return render_template("login.html")

# -------------------------------
# GOOGLE LOGIN
# -------------------------------

@app.route("/google-login")
def google_login():
    redirect_uri = url_for("google_callback", _external=True)
    return google.authorize_redirect(redirect_uri)

# -------------------------------
# GOOGLE CALLBACK
# -------------------------------

@app.route("/google-callback")
def google_callback():

    token = google.authorize_access_token()
    user = google.parse_id_token(token)

    session["user"] = user["email"]

    return redirect("/admin")

# -------------------------------
# ADMIN PANEL
# -------------------------------

@app.route("/admin", methods=["GET","POST"])
def admin():

    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":

        file = request.files["image"]
        category = request.form["category"]

        path = os.path.join(UPLOAD_FOLDER, category, file.filename)
        file.save(path)

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO images(filename,category) VALUES (?,?)",
            (file.filename,category)
        )

        conn.commit()
        conn.close()

    return render_template("admin.html")

# -------------------------------
# CATEGORY PAGE
# -------------------------------

@app.route("/category/<name>")
def category(name):

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT filename FROM images WHERE category=?",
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
# RUN APP
# -------------------------------

if __name__ == "__main__":
    app.run(debug=True)