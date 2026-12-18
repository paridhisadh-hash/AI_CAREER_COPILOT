from flask import Flask, render_template, request, redirect, session
from dotenv import load_dotenv
from sqlalchemy import func
from db import Base, engine, SessionLocal
import models
from ai import analyze_resume
import pypdf
import docx
import json
import os

load_dotenv(override=True)

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or os.getenv("secret_key") or "dev-fallback-secret-key"
Base.metadata.create_all(bind=engine)




@app.route("/")
def home():
    if "user" in session:
        return redirect("/dashboard")
    return redirect("/login")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = (request.form.get("password") or "").strip()
        if not email or not password:
            return render_template("signup.html", error="Email and password are required.")

        db = SessionLocal()
        try:
            existing_user = (
                db.query(models.User)
                .filter(func.lower(models.User.email) == email)
                .first()
            )
            if existing_user:
                return render_template(
                    "signup.html",
                    error="User already exists with this email. Please login.",
                )

            user = models.User(email=email, password=password)
            db.add(user)
            db.commit()
            return redirect("/login")
        finally:
            db.close()

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        raw_password = request.form.get("password") or ""
        password = raw_password.strip()
        db = SessionLocal()
        try:
            user = (
                db.query(models.User)
                .filter(func.lower(models.User.email) == email)
                .first()
            )
            if user and (user.password == raw_password or user.password == password):
                session["user"] = user.email
                return redirect("/dashboard")
            return render_template(
                "login.html",
                error="Invalid email or password. New here? Sign up first or check your password.",
            )
        finally:
            db.close()

    return render_template("login.html")


@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if "user" not in session:
        return redirect("/login")

    result = None

    if request.method == "POST":
        user_goal = request.form.get("role")
        resume_text = request.form.get("resume")
        file = request.files.get("file")

        if file and file.filename:
            if file.filename.lower().endswith(".pdf"):
                try:
                    pdf_reader = pypdf.PdfReader(file)
                    text = ""
                    for page in pdf_reader.pages:
                        text += page.extract_text() or ""
                    resume_text = text
                except Exception as e:
                    result = {"error": f"pdf error:{str(e)}"}

            elif file.filename.lower().endswith(".docx"):
                try:
                    doc = docx.Document(file)
                    text = ""
                    for para in doc.paragraphs:
                        text += para.text + "\n"
                    resume_text = text
                except Exception as e:
                    result = {"error": f"Docx error:{str(e)}"}

        if resume_text and user_goal:
            db = SessionLocal()
            try:
                result = analyze_resume(resume_text, user_goal)
                user = db.query(models.User).filter_by(email=session["user"]).first()
                if user:
                    report = models.Reports(
                        user_id=user.id,
                        resume_text=resume_text,
                        result=json.dumps(result),
                    )
                    db.add(report)
                    db.commit()
            except Exception as e:
                result = {"error": f"AI error:{str(e)}"}
            finally:
                db.close()

    return render_template(
        "dashboard.html",
        user=session["user"],
        result=result,
    )


@app.route("/history")
def history():
    if "user" not in session:
        return redirect("/login")

    db = SessionLocal()
    try:
        user = db.query(models.User).filter_by(email=session["user"]).first()
        reports = db.query(models.Reports).filter_by(user_id=user.id).all() if user else []

        parsed_reports = []
        for r in reports:
            try:
                parsed_result = json.loads(r.result)
            except Exception:
                parsed_result = {}

            parsed_reports.append({
                "resume": r.resume_text or "",
                "result": parsed_result if isinstance(parsed_result, dict) else {},
            })

        return render_template("history.html", reports=parsed_reports)
    finally:
        db.close()

@app.route("/logout")
def logout():
    session.pop("user",None)
    return redirect("/login")


@app.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form["email"]

        # Password reset logic will come here

        return "Password reset request submitted"

    return render_template("forgot_passward.html")

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
