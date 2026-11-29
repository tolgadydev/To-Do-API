# main.py — To-Do API'nin giriş noktası
#
# AŞAMA 1: Sadece sunucunun ayağa kalktığını görmek istiyoruz.
# CRUD işlemlerini bir sonraki aşamada ekleyeceğiz.

from fastapi import FastAPI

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
