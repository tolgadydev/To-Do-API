# main.py — To-Do API'nin giriş noktası
#
# Görevler için CRUD endpoint'leri (oluştur, oku, güncelle, sil).
# Veri SQLite veritabanında (database.py) saklanıyor.

import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path as DosyaYolu
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from database import get_db, init_db
from models import TodoCreate, TodoDurum, TodoUpdate

# Arayüz dosyalarının (HTML, CSS, JS) bulunduğu klasör.
# DB_PATH'teki gibi bu dosyanın konumuna göre mutlak yol: sunucu
# nereden başlatılırsa başlatılsın doğru klasörü bulur.
# (Path adı FastAPI'nin path parametresi için kullanıldığından,
# pathlib'in Path'ini DosyaYolu adıyla içe aktardık.)
STATIC_DIR = DosyaYolu(__file__).parent / "static"

# SQLite tamsayıları 64 bitte saklar, en büyük değer 2**63 - 1.
# Python'un int'inin sınırı yok, bu yüzden daha büyük bir id SQL'e
# verilince sqlite3 OverflowError fırlatır ve istemci 500 alır.
# Path(le=...) ile id'yi baştan sınırlıyoruz: daha büyük bir değer
# endpoint'e hiç ulaşmaz, FastAPI kendisi 422 döner.
# ge=1: id'ler 1'den başlar (AUTOINCREMENT), 0 veya negatif bir id hiçbir
# zaman var olamaz. Bu "görev bulunamadı" (404) değil, "geçersiz istek" (422).
# Annotated: "bu bir int, ama şu ek kuralla" demenin yolu. TodoId'yi
# üç endpoint'te kullanıyoruz, kural tek bir yerde tanımlı.
TodoId = Annotated[int, Path(ge=1, le=2**63 - 1)]


# lifespan: uygulamanın açılışında ve kapanışında çalışacak kod.
# yield'den önceki kısım sunucu açılırken bir kez çalışır.
# Burada tablonun var olduğundan emin oluyoruz.
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


# FastAPI() bir "uygulama" nesnesi oluşturur.
# Tüm endpoint'leri (URL + HTTP metodu çiftleri) bu nesneye kaydedeceğiz.
app = FastAPI(title="To-Do API", lifespan=lifespan)


# mount: "/static ile başlayan her adresi StaticFiles'a devret."
# /static/app.js isteği gelince STATIC_DIR/app.js dosyası olduğu gibi
# gönderilir. Content-Type'ı dosya uzantısından kendisi belirler
# (.js → javascript, .css → text/css).
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


# @app.get("/") bir "dekoratör"dür:
# "Biri bu sunucuya GET metoduyla '/' adresine istek atarsa,
#  hemen altındaki fonksiyonu çalıştır" demektir.
# Ana sayfa arayüzü döndürür. FileResponse dosyayı okuyup gönderir ve
# .html uzantısından Content-Type: text/html başlığını ekler.
# include_in_schema=False: bu bir API endpoint'i değil, /docs'ta görünmesin.
@app.get("/", include_in_schema=False)
def ana_sayfa():
    return FileResponse(STATIC_DIR / "index.html")


# Veritabanından gelen satırı API'nin döndürdüğü sözlüğe çevirir.
# SQLite completed'ı 0/1 olarak saklar, API'de ise True/False olmalı.
def row_to_dict(row: sqlite3.Row):
    return {
        "id": row["id"],
        "title": row["title"],
        "completed": bool(row["completed"]),
    }


# Görev bulunamadığında fırlatılacak hata. Mesaj üç endpoint'te
# kullanıldığı için tek bir yerde tanımlı.
def gorev_bulunamadi():
    return HTTPException(status_code=404, detail="Görev bulunamadı")


# GET = "oku". REST'te bir koleksiyonun tamamını okumak için
# koleksiyonun adresine (/todos) GET isteği atılır.
#
# conn = Depends(get_db): "Bu endpoint'i çalıştırmadan önce get_db'yi
# çağır ve verdiği bağlantıyı conn parametresine koy." İstek bitince
# get_db bağlantıyı kendisi kapatır.
@app.get("/todos")
def list_todos(conn: sqlite3.Connection = Depends(get_db)):
    # ORDER BY id: SQL, ORDER BY olmadan satırların sırasını garanti etmez.
    rows = conn.execute("SELECT id, title, completed FROM todos ORDER BY id").fetchall()
    return [row_to_dict(row) for row in rows]


# POST = "oluştur". Koleksiyona (/todos) yeni bir görev ekler.
# status_code=201 → başarılı olursa varsayılan 200 yerine "201 Created" dön.
@app.post("/todos", status_code=201)
def create_todo(todo: TodoCreate, conn: sqlite3.Connection = Depends(get_db)):
    # INSERT INTO: tabloya yeni bir satır ekle.
    # Sadece title'ı veriyoruz: id'yi SQLite üretir, completed varsayılan 0 olur.
    #
    # ? bir "yer tutucu" (placeholder). Değeri SQL metnine kendimiz
    # yapıştırmıyoruz, ikinci parametre olarak ayrıca veriyoruz.
    # sqlite3 değeri güvenli şekilde yerleştirir. Böylece başlığında
    # tırnak veya SQL komutu olan bir görev, sorgumuzu bozamaz
    # (bu saldırının adı "SQL injection").
    # (todo.title,) sondaki virgül önemli: tek elemanlı bir tuple demek.
    cursor = conn.execute("INSERT INTO todos (title) VALUES (?)", (todo.title,))
    conn.commit()

    # lastrowid: az önce eklenen satıra SQLite'ın verdiği id.
    return {"id": cursor.lastrowid, "title": todo.title, "completed": False}


# {todo_id} bir "path parametresi": URL'nin değişken kısmı.
# /todos/1 isteğinde todo_id = 1, /todos/42 isteğinde todo_id = 42 olur.
# todo_id: int yazdığımız için FastAPI URL'deki "1" metnini sayıya çevirir.
@app.get("/todos/{todo_id}")
def get_todo(todo_id: TodoId, conn: sqlite3.Connection = Depends(get_db)):
    # WHERE id = ?: sadece id'si eşleşen satırı getir.
    # fetchone(): tek bir satır döndürür, satır yoksa None.
    row = conn.execute(
        "SELECT id, title, completed FROM todos WHERE id = ?", (todo_id,)
    ).fetchone()
    if row is None:
        raise gorev_bulunamadi()
    return row_to_dict(row)


# Aynı adres (/todos/{todo_id}), farklı metod: GET okur, PUT günceller.
@app.put("/todos/{todo_id}")
def update_todo(
    todo_id: TodoId, todo_update: TodoUpdate, conn: sqlite3.Connection = Depends(get_db)
):
    # UPDATE ... SET ... WHERE: id'si eşleşen satırın sütunlarını değiştir.
    # sqlite3, Python'daki True/False'u otomatik olarak 1/0'a çevirir.
    cursor = conn.execute(
        "UPDATE todos SET title = ?, completed = ? WHERE id = ?",
        (todo_update.title, todo_update.completed, todo_id),
    )
    conn.commit()

    # rowcount: sorgunun kaç satırı etkilediği. 0 ise bu id'de bir görev yok.
    # Önce arayıp sonra güncellemek yerine tek sorguda ikisini birden yapıyoruz.
    if cursor.rowcount == 0:
        raise gorev_bulunamadi()
    return {"id": todo_id, "title": todo_update.title, "completed": todo_update.completed}


# PATCH = "kısmi güncelle". PUT'tan farkı: sadece gönderilen alan değişir.
# Arayüz bir kutucuğu işaretlerken bunu kullanır, böylece başka bir yerde
# değiştirilmiş bir başlığı eski haliyle ezmez.
@app.patch("/todos/{todo_id}")
def patch_todo(
    todo_id: TodoId, durum: TodoDurum, conn: sqlite3.Connection = Depends(get_db)
):
    # Yanıtta görevin tamamını (başlığıyla birlikte) döndürmemiz gerekiyor,
    # ama başlık istekte yok. RETURNING: "güncellediğin satırı bana geri ver."
    # Böylece güncelleme ve okuma tek bir SQL ifadesinde, araya başka bir
    # değişiklik giremeden yapılır.
    row = conn.execute(
        "UPDATE todos SET completed = ? WHERE id = ? RETURNING id, title, completed",
        (durum.completed, todo_id),
    ).fetchone()
    conn.commit()

    # Hiçbir satır güncellenmediyse RETURNING de hiçbir şey döndürmez.
    if row is None:
        raise gorev_bulunamadi()
    return row_to_dict(row)


# DELETE = "sil". status_code=204 → "başarılı, gönderecek içerik yok."
@app.delete("/todos/{todo_id}", status_code=204)
def delete_todo(todo_id: TodoId, conn: sqlite3.Connection = Depends(get_db)):
    cursor = conn.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    conn.commit()
    if cursor.rowcount == 0:
        raise gorev_bulunamadi()
    # Hiçbir şey döndürmüyoruz (fonksiyon None döner).
    # FastAPI 204 yanıtını gövdesiz gönderir.
