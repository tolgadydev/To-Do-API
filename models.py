# models.py — API'nin kabul ettiği verilerin şablonları (Pydantic modelleri)
#
# Bu sınıflar veritabanı tablosu DEĞİL. Tablo database.py'de SQL ile
# tanımlı. Bunlar, istemcinin HTTP isteğinin gövdesinde göndermesi
# gereken JSON'un şablonu. FastAPI gelen veriyi bunlara göre kontrol eder.

from pydantic import BaseModel


# POST /todos için. Sadece title var, çünkü id'yi veritabanı üretir
# ve yeni görev her zaman tamamlanmamış (completed=False) başlar.
class TodoCreate(BaseModel):
    title: str


# PUT /todos/{todo_id} için. PUT "tamamını değiştir" demek olduğu için
# iki alan da zorunlu. id yok, çünkü id URL'de (/todos/1) zaten belli.
class TodoUpdate(BaseModel):
    title: str
    completed: bool
