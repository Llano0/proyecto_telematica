from flask import Flask, render_template, request, redirect
import psycopg2
import os

app = Flask(__name__)

def get_db():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "db"),
        database="proyecto",
        user="admin",
        password="admin123"
    )

@app.route("/", methods=["GET", "POST"])
def index():
    message = None
    if request.method == "POST":
        name     = request.form["name"]
        comuna   = request.form["comuna"]
        carrera  = request.form["carrera"]
        conn = get_db()
        cur  = conn.cursor()
        cur.execute(
            "INSERT INTO registros (nombre, comuna, carrera) VALUES (%s, %s, %s)",
            (name, comuna, carrera)
        )
        conn.commit()
        cur.close()
        conn.close()
        message = "Registered successfully!"
    return render_template("index.html", message=message)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)