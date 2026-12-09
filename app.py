import sqlite3
import time
import math
import secrets
from datetime import datetime, timedelta
from unittest import result
import markupsafe
from flask import Flask, redirect, render_template, request, session, abort, make_response, g, flash
from werkzeug.security import check_password_hash, generate_password_hash
import config
import db
import forum
import users


app = Flask(__name__)
app.secret_key = config.SECRET_KEY

# FLAW 5 (A09:2021 - Security Logging and Monitoring Failures:
# The application does not record security-relevant events (failed logins,
# unauthorized access attempts, or destructive actions)
# FIX 5: Uncomment the logging configuration below and the security_logger calls rows
# in login(), remove_thread(), and forbidden() functions.
# import logging
# security_logger = logging.getLogger("security")
# security_logger.setLevel(logging.INFO)
# if not security_logger.handlers:
#     _formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
#     _file_handler = logging.FileHandler("security.log", encoding="utf-8")
#     _file_handler.setFormatter(_formatter)
#     _stream_handler = logging.StreamHandler()
#     _stream_handler.setFormatter(_formatter)
#     security_logger.addHandler(_file_handler)
#     security_logger.addHandler(_stream_handler)



@app.template_filter()
def show_lines(content):
    content = str(markupsafe.escape(content))
    content = content.replace("\n", "<br />")
    return markupsafe.Markup(content)

@app.template_filter()
def english_location(location):
    return {
        "Kimpisen massatenniskentät": "Kimpinen outdoor tennis courts",
        "Huhtiniemen sisähalli": "Huhtiniemi indoor tennis hall",
    }.get(location, location)

@app.template_filter()
def english_skill_level(skill_level):
    return {
        "Aloittelija": "Beginner",
        "Keskitaso": "Intermediate",
        "Kilpa": "Advanced",
    }.get(skill_level, skill_level)

@app.template_filter()
def english_play_time(play_time):
    return play_time.replace(" klo ", " at ")

@app.template_filter()
def english_thread_title(title):
    location, separator, play_time = title.partition(" (")
    if not separator or not play_time.endswith(")"):
        return title
    return f"{english_location(location)} ({english_play_time(play_time[:-1])})"

def require_login():
    if "user_id" not in session:
        abort(403)

def check_csrf():
    if request.form.get("csrf_token") != session.get("csrf_token"):
        abort(403)

@app.route("/")
@app.route("/<int:page>")
def index(page=1):
    if "user_id" not in session:
        flash("Log in to view open tennis sessions.", "error")
        return redirect("/login")

    page_size = 10
    total_threads = forum.thread_count()
    page_count = math.ceil(total_threads / page_size)
    page_count = max(page_count, 1)

    if page < 1:
        return redirect("/1")
    if page > page_count:
        return redirect("/" + str(page_count))

    threads = forum.get_threads(page, page_size)
    return render_template("index.html", page=page, page_count=page_count, threads=threads)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html", filled={})

    if request.method == "POST":
        username = request.form["username"].strip()
        password1 = request.form["password1"]
        password2 = request.form["password2"]

        if not username or " " in username:
            flash("Error: Username cannot be empty or contain spaces.", "error")
            return render_template("register.html", filled={"username": username})

        if len(username) > 16:
            flash("Error: Username must be no more than 16 characters long.", "error")
            return render_template("register.html", filled={"username": username})

        if " " in password1:
            flash("Error: Password cannot contain spaces.", "error")
            return render_template("register.html", filled={"username": username})

        if len(password1) < 4:
            flash("Error: Password must be at least 4 characters long.", "error")
            return render_template("register.html", filled={"username": username})

        if len(password1) > 20:
            flash("Error: Password must be no more than 20 characters long.", "error")
            return render_template("register.html", filled={"username": username})

        if password1 != password2:
            flash("Error: The passwords do not match.", "error")
            return render_template("register.html", filled={"username": username})

        password_hash = generate_password_hash(password1)

        try:
            sql = "INSERT INTO users (username, password_hash) VALUES (?, ?)"
            db.execute(sql, [username, password_hash])
            flash("Account created successfully. You can now log in.")
            return redirect("/")
        except sqlite3.IntegrityError:
            flash("Error: That username is already taken.", "error")
            return render_template("register.html", filled={"username": username})

# FIX 4 (helper variables for rate limiting / brute-force protection):
# MAX_LOGIN_ATTEMPTS = 5
# LOCKOUT_WINDOW = 60  # seconds
# failed_login_attempts = {}

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        # FLAW 4 (A07:2021 - Identification and Authentication Failures / CWE-307):
        # Endless amount of authentications allowed which allows brute forcing.
        # FIX 4: Uncomment the helper variables above the function and the rate-limiting lines
        # below to temporarily block excessive failed attempts with HTTP 429.
        # now = time.time()
        # key = (request.remote_addr, username)
        # attempts = [t for t in failed_login_attempts.get(key, []) if now - t < LOCKOUT_WINDOW]
        # failed_login_attempts[key] = attempts
        # if len(attempts) >= MAX_LOGIN_ATTEMPTS:
        #     flash("ERROR: Too many logins, try again later.", "error")
        #     return render_template("login.html", filled_username=username), 429

        sql = "SELECT id, password_hash FROM users WHERE username = ?"
        result = db.query(sql, [username])

        if result and check_password_hash(result[0]["password_hash"], password):
            # FIX 4: Reset failed attempts after a successful login.
            # failed_login_attempts.pop(key, None)

            user_id = result[0]["id"]
            session["username"] = username
            session["user_id"] = user_id
            session["csrf_token"] = secrets.token_hex(16)


            # FIX 5: Log successful authentication without sensitive secrets.
            security_logger.info("LOGIN_SUCCESS username=%r user_id=%s ip=%s", username, user_id, request.remote_addr)

            flash("Login successful!")
            return redirect("/user/" + str(user_id))

        # FIX 4: Record the timestamp of the failed login attempt.
        # failed_login_attempts.setdefault(key, []).append(now)

        # FIX 5: Log failed login attempts with target username and client IP.
        # security_logger.warning("LOGIN_FAILED username=%r ip=%s", username, request.remote_addr)

        flash("ERROR: Incorrect username or password.", "error")
        return render_template("login.html", filled_username=username)

@app.route("/logout")
def logout():
    session.pop("username", None)
    session.pop("user_id", None)
    session.pop("csrf_token", None)
    return redirect("/")

@app.route("/new_thread", methods=["GET", "POST"])
def new_thread():
    require_login()

    if request.method == "GET":
        current_time = datetime.now()
        next_hour = (current_time + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
        min_time = next_hour.strftime("%Y-%m-%dT%H:%M")
        return render_template("new_thread.html", min_time=min_time)

    if request.method == "POST":
        check_csrf()

        play_time_raw = request.form["play_time"]
        location = request.form["location"]
        skill_level = request.form["skill_level"]
        player_count = request.form["player_count"]
        duration = request.form["duration"]
        content = request.form["content"]

        try:
            dt = datetime.strptime(play_time_raw, "%Y-%m-%dT%H:%M")
            if dt < datetime.now():
                flash("The session must be scheduled for a future date and time.", "error")
                return redirect("/new_thread")

            dt = dt.replace(minute=0)
            play_time = dt.strftime("%d.%m.%Y klo %H:%M")
        except ValueError:
            abort(403)

        allowed_locations = ["Kimpisen massatenniskentät", "Huhtiniemen sisähalli"]
        allowed_levels = ["Aloittelija", "Keskitaso", "Kilpa"]

        try:
            p_count = int(player_count)
            duration_h = int(duration)
        except ValueError:
            abort(403)

        if location not in allowed_locations or skill_level not in allowed_levels:
            abort(403)

        if not (1 <= p_count <= 4) or not (1 <= duration_h <= 10):
            abort(403)

        if not play_time or len(content) > 5000:
            abort(403)

        user_id = session["user_id"]

        forum.add_thread(play_time, location, skill_level, p_count, duration_h, content, user_id)

        # FIX 5: Log successful thread creation.
        # security_logger.info("THREAD_CREATED play_time=%r location=%r skill_level=%r p_count=%d duration_h=%d user_id=%s ip=%s", play_time, location, skill_level, p_count, duration_h, user_id, request.remote_addr)

        flash("Tennis session posted successfully!")
        return redirect("/")

@app.route("/thread/<int:thread_id>")
def show_thread(thread_id):
    if "user_id" not in session:
        flash("Log in to view the full details of this session.", "error")
        return redirect("/login")

    thread = forum.get_thread(thread_id)
    if not thread:
        abort(404)

    messages = forum.get_messages(thread_id)
    participants = forum.get_participants(thread_id)

    is_participant = any(p["id"] == session["user_id"] for p in participants)

    return render_template("thread.html", thread=thread, messages=messages, participants=participants, is_participant=is_participant)

@app.route("/new_message", methods=["POST"])
def new_message():
    require_login()
    check_csrf()

    content = request.form["content"]
    user_id = session["user_id"]
    thread_id = request.form["thread_id"]

    if not content or len(content) > 5000:
        abort(403)

    try:
        forum.add_message(content, user_id, thread_id)
    except sqlite3.IntegrityError:
        abort(403)

    return redirect("/thread/" + str(thread_id))

@app.route("/edit/<int:message_id>", methods=["GET", "POST"])
def edit_message(message_id):
    require_login()
    message = forum.get_message(message_id)

    if not message:
        abort(404)

    # FLAW 1 (A01:2021 - Broken Access Control):
    # The application does not verify that the logged-in user owns the message,
    # allowing any authenticated user to edit other users' messages by changing
    # the message_id in the URL (IDOR).
    # FIX 1: Uncomment the lines below to verify ownership before allowing edits.
    # if message["user_id"] != session["user_id"]:
    #     abort(403)

    if request.method == "GET":
        return render_template("edit.html", message=message)

    if request.method == "POST":
        check_csrf()
        content = request.form["content"]
        if not content or len(content) > 5000:
            abort(403)
        forum.update_message(message["id"], content)
        return redirect("/thread/" + str(message["thread_id"]))

@app.route("/remove_thread/<int:thread_id>", methods=["POST"])
def remove_thread(thread_id):
    require_login()
    check_csrf()
    thread = forum.get_thread(thread_id)
    if not thread or thread["user_id"] != session["user_id"]:
        abort(403)

    forum.remove_thread(thread_id)
    # FIX 5: Log destructive state-changing actions for auditability.
    # security_logger.info("THREAD_DELETED thread_id=%s user_id=%s ip=%s", thread_id, session["user_id"], request.remote_addr)
    flash("Post deleted successfully.")
    return redirect("/")

@app.route("/search")
def search():
    if "user_id" not in session:
        flash("Log in to search for tennis sessions.", "error")
        return redirect("/login")

    play_time = request.args.get("play_time", "")
    location = request.args.get("location", "")
    player_count = request.args.get("player_count", "")

    try:
        page = int(request.args.get("page", 1))
    except ValueError:
        page = 1

    if "play_time" in request.args:
        page_size = 10
        total_results = forum.search_thread_count(play_time, location, player_count)
        page_count = math.ceil(total_results / page_size)
        page_count = max(page_count, 1)

        page = max(page, 1)
        page = min(page, page_count)

        results = forum.search_threads(
            play_time, location, player_count, page, page_size
        )
        searched = True
    else:
        results = []
        searched = False
        page = 1
        page_count = 1

    return render_template(
        "search.html",
        results=results,
        searched=searched,
        play_time=play_time,
        location=location,
        player_count=player_count,
        page=page,
        page_count=page_count
    )

@app.route("/user/<int:user_id>")
@app.route("/user/<int:user_id>/<int:page>")
def show_user(user_id, page=1):
    user = users.get_user(user_id)
    if not user:
        abort(404)

    page_size = 10
    total_messages = users.message_count(user_id)
    page_count = math.ceil(total_messages / page_size)
    page_count = max(page_count, 1)

    if page < 1:
        return redirect("/user/" + str(user_id) + "/1")
    if page > page_count:
        return redirect("/user/" + str(user_id) + "/" + str(page_count))

    messages = users.get_messages(user_id, page, page_size)
    return render_template("user.html", user=user, messages=messages, page=page, page_count=page_count, total_messages=total_messages)

@app.route("/add_image", methods=["GET", "POST"])
def add_image():
    require_login()

    if request.method == "GET":
        return render_template("add_image.html")

    if request.method == "POST":
        check_csrf()
        file = request.files["image"]
        if not file.filename.endswith(".jpg"):
            flash("Error: The uploaded file is not a JPG image.", "error")
            return redirect("/add_image")

        image = file.read()
        if len(image) > 100 * 1024:
            flash("Error: The uploaded file is too large.", "error")
            return redirect("/add_image")

        user_id = session["user_id"]
        users.update_image(user_id, image)
        flash("Profile picture uploaded successfully.")
        return redirect("/user/" + str(user_id))

@app.route("/image/<int:user_id>")
def show_image(user_id):
    image = users.get_image(user_id)
    if not image:
        abort(404)

    response = make_response(bytes(image))
    response.headers.set("Content-Type", "image/jpeg")
    return response

@app.route("/join", methods=["POST"])
def join():
    require_login()
    check_csrf()
    thread_id = int(request.form["thread_id"])
    thread = forum.get_thread(thread_id)
    if not thread:
        abort(404)

    participants = forum.get_participants(thread_id)

    if len(participants) < thread["player_count"]:
        try:
            forum.add_participant(session["user_id"], thread_id)
            flash("You have joined the session!")
        except sqlite3.IntegrityError:
            flash("You have already joined this session.", "error")
    else:
        flash("This session is already full.", "error")
    return redirect("/thread/" + str(thread_id))

@app.route("/leave", methods=["POST"])
def leave():
    require_login()
    check_csrf()
    thread_id = int(request.form["thread_id"])
    forum.remove_participant(session["user_id"], thread_id)
    flash("You have left the session.")
    return redirect("/thread/" + str(thread_id))

@app.route("/edit_thread/<int:thread_id>", methods=["GET", "POST"])
def edit_thread(thread_id):
    require_login()
    thread = forum.get_thread(thread_id)

    if not thread:
        abort(404)

    if thread["user_id"] != session["user_id"]:
        abort(403)

    messages = forum.get_messages(thread_id)
    first_message = messages[0] if messages else None

    if request.method == "GET":
        current_time = datetime.now()
        next_hour = (current_time + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
        min_time = next_hour.strftime("%Y-%m-%dT%H:%M")

        try:
            dt = datetime.strptime(thread["play_time"], "%d.%m.%Y klo %H:%M")
            current_play_time = dt.strftime("%Y-%m-%dT%H:%M")
        except ValueError:
            current_play_time = ""

        return render_template("edit_thread.html", thread=thread, current_play_time=current_play_time, min_time=min_time, content=first_message["content"] if first_message else "")

    if request.method == "POST":
        check_csrf()

        play_time_raw = request.form["play_time"]
        location = request.form["location"]
        skill_level = request.form["skill_level"]
        player_count = request.form["player_count"]
        duration = request.form["duration"]
        content = request.form["content"]

        try:
            dt = datetime.strptime(play_time_raw, "%Y-%m-%dT%H:%M")
            if dt < datetime.now():
                flash("The session must be scheduled for a future date and time.", "error")
                return redirect("/edit_thread/" + str(thread_id))

            dt = dt.replace(minute=0)
            play_time = dt.strftime("%d.%m.%Y klo %H:%M")
        except ValueError:
            abort(403)

        allowed_locations = ["Kimpisen massatenniskentät", "Huhtiniemen sisähalli"]
        allowed_levels = ["Aloittelija", "Keskitaso", "Kilpa"]

        try:
            p_count = int(player_count)
            duration_h = int(duration)
        except ValueError:
            abort(403)

        if location not in allowed_locations or skill_level not in allowed_levels or p_count < 1 or p_count > 4 or duration_h < 1 or duration_h > 10:
            abort(403)

        if not play_time or len(content) > 5000:
            abort(403)

        forum.update_thread(thread_id, play_time, location, skill_level, p_count, duration_h)
        if first_message:
            forum.update_message(first_message["id"], content)

        flash("Session updated successfully!")
        return redirect("/thread/" + str(thread_id))


@app.errorhandler(403)
def forbidden(_e):
    # FIX 5: Log all 403 Forbidden events.
    # security_logger.warning("ACCESS_DENIED_403 path=%r user_id=%s ip=%s", request.path, session.get("user_id"), request.remote_addr)
    flash("Access denied. Log in to use this feature.", "error")
    return redirect("/login")

@app.errorhandler(404)
def not_found(_e):
    flash("The page or session you requested could not be found.", "error")
    return redirect("/")
