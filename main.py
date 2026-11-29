# main.py — To-Do API'nin giriş noktası
#
# AŞAMA 1: Sadece sunucunun ayağa kalktığını görmek istiyoruz.
# CRUD işlemlerini bir sonraki aşamada ekleyeceğiz.

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# FastAPI() bir "uygulama" nesnesi oluşturur.
# Tüm endpoint'leri (URL + HTTP metodu çiftleri) bu nesneye kaydedeceğiz.
app = FastAPI(title="To-Do API")


# @app.get("/") bir "dekoratör"dür:
# "Biri bu sunucuya GET metoduyla '/' adresine istek atarsa,
#  hemen altındaki fonksiyonu çalıştır" demektir.
@app.get("/")
def read_root():
    # Python sözlüğü (dict) döndürüyoruz; FastAPI bunu
    # otomatik olarak JSON'a çevirip istemciye gönderir.
    return {"mesaj": "To-Do API çalışıyor!"}


# AŞAMA 2: Görevleri şimdilik bellekte, basit bir Python listesinde tutuyoruz.
# Sunucu kapanınca liste sıfırlanır. Kalıcılığı Aşama 3'te SQLite ile ekleyeceğiz.
todos = []


# GET = "oku". REST'te bir koleksiyonun tamamını okumak için
# koleksiyonun adresine (/todos) GET isteği atılır.
@app.get("/todos")
def list_todos():
    return todos


# Pydantic modeli: istemcinin göndermesi gereken verinin "şablonu".
# FastAPI gelen JSON gövdesini bu şablona göre okur ve kontrol eder.
# Sadece title var, çünkü id ve completed'ı istemci değil sunucu belirler.
class TodoCreate(BaseModel):
    title: str


# POST = "oluştur". Koleksiyona (/todos) yeni bir görev ekler.
# status_code=201 → başarılı olursa varsayılan 200 yerine "201 Created" dön.
@app.post("/todos", status_code=201)
def create_todo(todo: TodoCreate):
    # Parametrenin tipi bir Pydantic modeli olduğu için FastAPI,
    # isteğin gövdesindeki JSON'u okuyup TodoCreate nesnesine çevirir.
    new_todo = {
        "id": len(todos) + 1,   # şimdilik en basit id üretimi
        "title": todo.title,
        "completed": False,     # yeni görev varsayılan olarak tamamlanmamıştır
    }
    todos.append(new_todo)
    return new_todo


# {todo_id} bir "path parametresi": URL'nin değişken kısmı.
# /todos/1 isteğinde todo_id = 1, /todos/42 isteğinde todo_id = 42 olur.
# todo_id: int yazdığımız için FastAPI URL'deki "1" metnini sayıya çevirir.
@app.get("/todos/{todo_id}")
def get_todo(todo_id: int):
    for todo in todos:
        if todo["id"] == todo_id:
            return todo
    # Döngü bitti ve görev bulunamadı. raise ile fonksiyonu burada keseriz,
    # FastAPI de bunu istemciye 404 ve {"detail": "..."} olarak iletir.
    raise HTTPException(status_code=404, detail="Görev bulunamadı")
