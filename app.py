from flask import Flask, render_template, request, redirect
from pymongo import MongoClient
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from bson.objectid import ObjectId

app = Flask(__name__)
app.secret_key = "secret123"

# MongoDB
client = MongoClient("mongodb://127.0.0.1:27017/")
db = client["local_skill_exchange"]

users_collection = db["users"]
skills_collection = db["skills"]

# Login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


class User(UserMixin):
    def __init__(self, user):
        self.id = str(user["_id"])
        self.username = user["username"]


@login_manager.user_loader
def load_user(user_id):
    user = users_collection.find_one({"_id": ObjectId(user_id)})
    return User(user) if user else None


# ======================
# HOME → REDIRECT LOGIC
# ======================
@app.route("/")
def home():
    if current_user.is_authenticated:
        return redirect("/dashboard")
    return render_template("home.html")


# ======================
# REGISTER
# ======================
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = generate_password_hash(request.form["password"])

        users_collection.insert_one({
            "username": username,
            "password": password
        })

        return redirect("/login")  # go to login after register

    return render_template("register.html")


# ======================
# LOGIN
# ======================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = users_collection.find_one({"username": request.form["username"]})

        if user and check_password_hash(user["password"], request.form["password"]):
            login_user(User(user))
            return redirect("/dashboard")

    return render_template("login.html")


# ======================
# DASHBOARD (MAIN PAGE AFTER LOGIN)
# ======================
@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")


# ======================
# CREATE SKILL
# ======================
@app.route("/create", methods=["GET", "POST"])
@login_required
def create():
    if request.method == "POST":
        skills_collection.insert_one({
            "title": request.form["title"],
            "description": request.form["description"],
            "user": current_user.username
        })
        return redirect("/dashboard")

    return render_template("create.html")


# ======================
# SEARCH SKILLS
# ======================
@app.route("/search", methods=["GET", "POST"])
@login_required
def search():
    results = []
    query = ""

    if request.method == "POST":
        query = request.form["query"]

        results = list(skills_collection.find({
            "title": {"$regex": query, "$options": "i"}
        }))

    return render_template("search.html", results=results, query=query)


# ======================
# LOGOUT
# ======================
@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)