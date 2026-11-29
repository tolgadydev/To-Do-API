# main.py — To-Do API'nin giriş noktası
#
# Görevler için CRUD endpoint'leri (oluştur, oku, güncelle, sil).
# Veri şimdilik bellekte, bir Python listesinde tutuluyor.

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

# Bir sonraki görevin alacağı id. Her yeni görevde 1 artar ve hiç azalmaz,
# böylece silinen görevlerin id'leri asla tekrar kullanılmaz.
next_id = 1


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

    # global: "next_id derken fonksiyonun dışındaki, modül düzeyindeki
    # değişkeni kastediyorum." Bu satır olmasaydı, aşağıdaki
    # next_id += 1 fonksiyon içinde yeni bir yerel değişken sanılırdı.
    global next_id

    new_todo = {
        "id": next_id,
        "title": todo.title,
        "completed": False,     # yeni görev varsayılan olarak tamamlanmamıştır
    }
    next_id += 1
    todos.append(new_todo)
    return new_todo


# Yardımcı fonksiyon: id'ye göre görevi bulur, yoksa 404 fırlatır.
# GET, PUT ve DELETE'in üçü de bu aramaya ihtiyaç duyduğu için
# kod tek bir yerde duruyor. Bir değişiklik gerekirse (örneğin
# hata mesajı), tek yerden değiştirmek yeterli.
# Başında @app.get gibi bir dekoratör yok, yani bir endpoint DEĞİL,
# sadece endpoint'lerin kullandığı sıradan bir Python fonksiyonu.
def find_todo(todo_id: int):
    for todo in todos:
        if todo["id"] == todo_id:
            return todo
    # Döngü bitti ve görev bulunamadı. raise ile fonksiyonu burada keseriz.
    # HTTPException, onu çağıran endpoint'ten de çıkıp FastAPI'ye ulaşır,
    # FastAPI de bunu istemciye 404 ve {"detail": "..."} olarak iletir.
    raise HTTPException(status_code=404, detail="Görev bulunamadı")


# {todo_id} bir "path parametresi": URL'nin değişken kısmı.
# /todos/1 isteğinde todo_id = 1, /todos/42 isteğinde todo_id = 42 olur.
# todo_id: int yazdığımız için FastAPI URL'deki "1" metnini sayıya çevirir.
@app.get("/todos/{todo_id}")
def get_todo(todo_id: int):
    return find_todo(todo_id)


# PUT ile gelen verinin şablonu. PUT "tamamını değiştir" demek olduğu için
# iki alan da zorunlu. id yok, çünkü id URL'de (/todos/1) zaten belli.
class TodoUpdate(BaseModel):
    title: str
    completed: bool


# Aynı adres (/todos/{todo_id}), farklı metod: GET okur, PUT günceller.
@app.put("/todos/{todo_id}")
def update_todo(todo_id: int, todo_update: TodoUpdate):
    # FastAPI iki parametreyi nereden alacağını tipinden anlar:
    # todo_id → URL'den (path parametresi), todo_update → gövdeden (Pydantic modeli).
    todo = find_todo(todo_id)
    # todo, listedeki sözlüğün KENDİSİ (kopyası değil).
    # Onu değiştirmek listedeki kaydı da değiştirir.
    todo["title"] = todo_update.title
    todo["completed"] = todo_update.completed
    return todo


# DELETE = "sil". status_code=204 → "başarılı, gönderecek içerik yok."
@app.delete("/todos/{todo_id}", status_code=204)
def delete_todo(todo_id: int):
    todo = find_todo(todo_id)
    todos.remove(todo)
    # Hiçbir şey döndürmüyoruz (fonksiyon None döner).
    # FastAPI 204 yanıtını gövdesiz gönderir.
