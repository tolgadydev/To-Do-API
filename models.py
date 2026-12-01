# models.py — API'nin kabul ettiği verilerin şablonları (Pydantic modelleri)
#
# Bu sınıflar veritabanı tablosu DEĞİL. Tablo database.py'de SQL ile
# tanımlı. Bunlar, istemcinin HTTP isteğinin gövdesinde göndermesi
# gereken JSON'un şablonu. FastAPI gelen veriyi bunlara göre kontrol eder.
# Kurallara uymayan bir istek endpoint'e hiç ulaşmaz, FastAPI 422 döner.

from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

# Görev başlığının kuralları. Annotated: "bu bir str, ama şu ek kurallarla".
# Kurallar tek bir yerde tanımlı, iki model de bu tipi kullanıyor.
# (main.py'deki TodoId ile aynı fikir.)
# - strip_whitespace=True: baştaki ve sondaki boşluklar (boşluk, sekme,
#   satır sonu) kırpılır. "  Süt al  " → "Süt al".
# - min_length=1: başlık boş olamaz.
# - max_length=200: başlık en fazla 200 karakter olabilir (200 dahil).
# Pydantic önce kırpar, SONRA uzunluğa bakar. Bu yüzden "   " önce ""
# olur ve min_length=1 kuralına takılır.
Baslik = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]


# POST /todos için. Sadece title var, çünkü id'yi veritabanı üretir
# ve yeni görev her zaman tamamlanmamış (completed=False) başlar.
class TodoCreate(BaseModel):
    # extra="forbid": modelde olmayan bir alan gelirse sessizce atma, reddet (422).
    # Böylece istemci, yazım hatası yaptığı ya da desteklenmeyen bir alanı
    # gönderdiği zaman işe yaramadığını hemen öğrenir.
    model_config = ConfigDict(extra="forbid")

    title: Baslik


# PUT /todos/{todo_id} için. PUT "tamamını değiştir" demek olduğu için
# iki alan da zorunlu. id yok, çünkü id URL'de (/todos/1) zaten belli.
class TodoUpdate(BaseModel):
    # Gövdede "id" gönderen istemci, id'yi değiştirdiğini sanmasın.
    model_config = ConfigDict(extra="forbid")

    title: Baslik
    completed: bool


# PATCH /todos/{todo_id} için. PATCH "sadece gönderdiğimi değiştir" demek.
# Bu modelde sadece completed var: arayüz bir kutucuğu işaretlerken
# başlığa hiç dokunmaz. Başlık değiştirmek PUT'un işi.
class TodoDurum(BaseModel):
    model_config = ConfigDict(extra="forbid")

    completed: bool
