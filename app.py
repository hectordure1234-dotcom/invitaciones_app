from fastapi import FastAPI, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import sqlite3
import os
import shutil
from datetime import datetime

app = FastAPI(title="Invitaciones Digitales")

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

DB_NAME = "invitaciones.db"
UPLOAD_DIR = "static/uploads"


def init_db():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS eventos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            slug TEXT NOT NULL UNIQUE,
            nombre TEXT,
            edad TEXT,
            fecha TEXT,
            hora TEXT,
            lugar TEXT,
            direccion TEXT,
            mensaje TEXT,
            imagen TEXT,
            activo INTEGER DEFAULT 1,
            creado_en TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS confirmaciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            evento_id INTEGER,
            nombre TEXT NOT NULL,
            cantidad INTEGER DEFAULT 1,
            mensaje TEXT,
            fecha_confirmacion TEXT,
            FOREIGN KEY(evento_id) REFERENCES eventos(id)
        )
    """)

    conn.commit()
    conn.close()


init_db()


@app.get("/", response_class=HTMLResponse)
def home():
    return RedirectResponse(url="/admin")


@app.get("/admin", response_class=HTMLResponse)
def admin(request: Request):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT * FROM eventos ORDER BY id DESC")
    eventos = cur.fetchall()
    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="admin.html",
        context={"eventos": eventos}
    )


@app.get("/admin/nuevo", response_class=HTMLResponse)
def nuevo_evento(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="nuevo_evento.html",
        context={}
    )


@app.post("/admin/nuevo")
async def crear_evento(
    titulo: str = Form(...),
    slug: str = Form(...),
    nombre: str = Form(""),
    edad: str = Form(""),
    fecha: str = Form(""),
    hora: str = Form(""),
    lugar: str = Form(""),
    direccion: str = Form(""),
    mensaje: str = Form(""),
    imagen: UploadFile = File(None)
):
    imagen_nombre = ""

    if imagen and imagen.filename:
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        extension = os.path.splitext(imagen.filename)[1]
        imagen_nombre = f"{slug}{extension}"
        ruta = os.path.join(UPLOAD_DIR, imagen_nombre)

        with open(ruta, "wb") as buffer:
            shutil.copyfileobj(imagen.file, buffer)

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO eventos 
        (titulo, slug, nombre, edad, fecha, hora, lugar, direccion, mensaje, imagen, creado_en)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        titulo, slug, nombre, edad, fecha, hora, lugar,
        direccion, mensaje, imagen_nombre,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    conn.close()

    return RedirectResponse(url="/admin", status_code=303)


@app.get("/{slug}", response_class=HTMLResponse)
def ver_evento(request: Request, slug: str):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cur.execute("SELECT * FROM eventos WHERE slug = ? AND activo = 1", (slug,))
    evento = cur.fetchone()

    if not evento:
        conn.close()
        return HTMLResponse("<h1>Invitación no encontrada</h1>", status_code=404)

    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="evento.html",
        context={"evento": evento}
    )


@app.post("/{slug}/confirmar")
def confirmar_asistencia(
    slug: str,
    nombre: str = Form(...),
    cantidad: int = Form(1),
    mensaje: str = Form("")
):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cur.execute("SELECT id FROM eventos WHERE slug = ?", (slug,))
    evento = cur.fetchone()

    if evento:
        cur.execute("""
            INSERT INTO confirmaciones
            (evento_id, nombre, cantidad, mensaje, fecha_confirmacion)
            VALUES (?, ?, ?, ?, ?)
        """, (
            evento["id"],
            nombre,
            cantidad,
            mensaje,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

    conn.commit()
    conn.close()

    return RedirectResponse(url=f"/{slug}", status_code=303)