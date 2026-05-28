from flask import Flask, request
import psycopg2, os, smtplib, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
import io

app = Flask(__name__)

def get_db():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "db"),
        database="proyecto",
        user="admin",
        password="admin123"
    )

def get_stats():
    conn = get_db()
    cur  = conn.cursor()

    cur.execute("SELECT comuna, COUNT(*) FROM registros GROUP BY comuna ORDER BY comuna")
    por_comuna = cur.fetchall()

    cur.execute("SELECT comuna, carrera, COUNT(*) FROM registros GROUP BY comuna, carrera ORDER BY comuna, carrera")
    por_carrera = cur.fetchall()

    cur.close()
    conn.close()
    return por_comuna, por_carrera

def make_charts(por_comuna, por_carrera):
    # Gráfica 1: usuarios por comuna
    fig1, ax1 = plt.subplots()
    comunas = [r[0] for r in por_comuna]
    counts  = [r[1] for r in por_comuna]
    ax1.bar(comunas, counts, color="#2980b9")
    ax1.set_title("Usuarios por comuna")
    ax1.set_xlabel("Comuna")
    ax1.set_ylabel("Cantidad")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    buf1 = io.BytesIO()
    fig1.savefig(buf1, format="png")
    buf1.seek(0)
    plt.close(fig1)

    # Gráfica 2: carreras por comuna
    from collections import defaultdict
    data = defaultdict(lambda: defaultdict(int))
    carreras_set = set()
    for comuna, carrera, cnt in por_carrera:
        data[comuna][carrera] += cnt
        carreras_set.add(carrera)

    carreras_list = sorted(carreras_set)
    comunas_list  = sorted(data.keys())
    x = range(len(comunas_list))
    width = 0.2

    fig2, ax2 = plt.subplots(figsize=(12, 5))
    for i, carrera in enumerate(carreras_list):
        vals = [data[c][carrera] for c in comunas_list]
        ax2.bar([xi + i * width for xi in x], vals, width, label=carrera)
    ax2.set_title("Carreras por comuna")
    ax2.set_xticks([xi + width for xi in x])
    ax2.set_xticklabels(comunas_list, rotation=45, ha="right")
    ax2.legend()
    plt.tight_layout()
    buf2 = io.BytesIO()
    fig2.savefig(buf2, format="png")
    buf2.seek(0)
    plt.close(fig2)

    return buf1, buf2

def send_email(buf1, buf2, por_comuna, por_carrera):
    sender   = os.environ.get("EMAIL_USER")
    password = os.environ.get("EMAIL_PASS")
    dest     = "ialondonoo@eafit.edu.co"

    msg = MIMEMultipart("related")
    msg["Subject"] = "Estadísticas acumuladas del sistema de registro"
    msg["From"]    = sender
    msg["To"]      = dest

    # Texto HTML del correo
    html = "<h2>Estadísticas del sistema</h2>"
    html += "<h3>Usuarios por comuna</h3><ul>"
    for comuna, cnt in por_comuna:
        html += f"<li>{comuna}: {cnt} usuario(s)</li>"
    html += "</ul>"
    html += "<h3>Por carrera</h3><ul>"
    for comuna, carrera, cnt in por_carrera:
        html += f"<li>{comuna} - {carrera}: {cnt}</li>"
    html += "</ul>"
    html += '<img src="cid:grafica1"><br><img src="cid:grafica2">'

    msg.attach(MIMEText(html, "html"))

    img1 = MIMEImage(buf1.read())
    img1.add_header("Content-ID", "<grafica1>")
    msg.attach(img1)

    img2 = MIMEImage(buf2.read())
    img2.add_header("Content-ID", "<grafica2>")
    msg.attach(img2)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(sender, password)
        smtp.send_message(msg)

@app.route("/enviar", methods=["POST"])
def enviar():
    por_comuna, por_carrera = get_stats()
    buf1, buf2 = make_charts(por_comuna, por_carrera)
    send_email(buf1, buf2, por_comuna, por_carrera)
    return "Correo enviado correctamente ✅", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=6000)