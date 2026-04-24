from flask import Flask, render_template, request, redirect
import sqlite3, os
from werkzeug.utils import secure_filename
from flask_socketio import SocketIO, join_room, emit

app = Flask(__name__)
app.secret_key = "secret"

socketio = SocketIO(app)

UPLOAD_FOLDER = "static/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

cart = []

# ================= DB =================
def init_db():
    conn = sqlite3.connect("db.sqlite3")
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS ads (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        description TEXT,
        lat REAL,
        lng REAL,
        image TEXT
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ad_id INTEGER,
        sender TEXT,
        text TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()

# ================= HOME =================
@app.route("/", methods=["GET", "POST"])
def index():
    conn = sqlite3.connect("db.sqlite3")
    c = conn.cursor()

    if request.method == "POST":
        title = request.form["title"]
        desc = request.form["description"]
        lat = request.form["lat"]
        lng = request.form["lng"]

        file = request.files["image"]
        filename = ""

        if file:
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

        c.execute("INSERT INTO ads (title, description, lat, lng, image) VALUES (?, ?, ?, ?, ?)",
                  (title, desc, lat, lng, filename))
        conn.commit()

    ads = c.execute("SELECT * FROM ads").fetchall()
    conn.close()

    return render_template("index.html", ads=ads)

# ================= AD PAGE =================
@app.route("/ad/<int:id>")
def ad_page(id):
    conn = sqlite3.connect("db.sqlite3")
    c = conn.cursor()
    ad = c.execute("SELECT * FROM ads WHERE id=?", (id,)).fetchone()
    conn.close()
    return render_template("ad.html", ad=ad)

# ================= CART =================
@app.route("/add_to_cart/<int:id>")
def add_to_cart(id):
    cart.append(id)
    return redirect("/")

@app.route("/cart")
def view_cart():
    conn = sqlite3.connect("db.sqlite3")
    c = conn.cursor()

    items = []
    for id in cart:
        ad = c.execute("SELECT * FROM ads WHERE id=?", (id,)).fetchone()
        if ad:
            items.append(ad)

    conn.close()
    return render_template("cart.html", items=items)

# ================= CHAT =================
@socketio.on("join")
def join(data):
    join_room(str(data["ad_id"]))

@socketio.on("send_message")
def send_msg(data):
    conn = sqlite3.connect("db.sqlite3")
    c = conn.cursor()

    c.execute("INSERT INTO messages (ad_id, sender, text) VALUES (?, ?, ?)",
              (data["ad_id"], data["sender"], data["text"]))

    conn.commit()
    conn.close()

    emit("receive_message", data, room=str(data["ad_id"]))

@app.route("/messages/<int:ad_id>")
def get_messages(ad_id):
    conn = sqlite3.connect("db.sqlite3")
    c = conn.cursor()

    msgs = c.execute("SELECT sender, text FROM messages WHERE ad_id=?", (ad_id,)).fetchall()
    conn.close()

    return {"messages": msgs}

# ================= RUN =================
if __name__ == "__main__":
    socketio.run(app, debug=True)
