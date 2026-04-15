from functools import wraps

from flask import Flask, redirect, render_template, request, session, url_for

from account_manager import AccountManager
from config import ADMIN_PASSWORD, ADMIN_USERNAME, SECRET_KEY
from logger import get_logger
from rss_parser import RSSParser
from scheduler import SchedulerService
from twitter_client import TwitterClient

app = Flask(__name__)
app.secret_key = SECRET_KEY
logger = get_logger()

rss_parser = RSSParser()
account_manager = AccountManager()
twitter_client = TwitterClient()
scheduler = SchedulerService(rss_parser, account_manager, twitter_client)



def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return fn(*args, **kwargs)

    return wrapper


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["logged_in"] = True
            return redirect(url_for("index"))
        return render_template("login.html", error="Invalid credentials")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/", methods=["GET"])
@login_required
def index():
    return render_template(
        "index.html",
        accounts=account_manager.all_accounts(),
        posts=scheduler.last_posts,
        errors=scheduler.errors,
        running=not scheduler.stop_event.is_set() and bool(scheduler._threads),
    )


@app.route("/start", methods=["POST"])
@login_required
def start_system():
    scheduler.start()
    return redirect(url_for("index"))


@app.route("/stop", methods=["POST"])
@login_required
def stop_system():
    scheduler.stop()
    return redirect(url_for("index"))


@app.route("/manual_post", methods=["POST"])
@login_required
def manual_post():
    text = request.form.get("text", "").strip()
    if text:
        scheduler.enqueue_manual_post(text)
    return redirect(url_for("index"))


@app.route("/logs", methods=["GET"])
@login_required
def logs():
    try:
        with open("autopost.log", "r", encoding="utf-8") as f:
            content = f.read().splitlines()[-200:]
    except FileNotFoundError:
        content = []
    return "<br>".join(content)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
