# test_veritabani.py — Verinin SQLite'ta doğru saklanması
#
# client ve geçici veritabanı conftest.py'den geliyor.

import sqlite3

from fastapi.testclient import TestClient

import database
from main import app


def test_olusturulan_gorev_veritabani_dosyasina_kaydedilir(client):
    client.post("/todos", json={"title": "Süt al"})

    # API'yi atlayıp veritabanı dosyasını doğrudan açıyoruz.
    # Görev gerçekten dosyaya yazıldıysa burada görmeliyiz.
    conn = sqlite3.connect(database.DB_PATH)
    satirlar = conn.execute("SELECT id, title, completed FROM todos").fetchall()
    conn.close()

    # SQLite'ta ayrı bir bool tipi yok: False, 0 olarak saklanır.
    # fetchall() her satırı bir tuple (demet) olarak döndürür.
    assert satirlar == [(1, "Süt al", 0)]


def test_uygulama_acilinca_tablo_olusturulur(tmp_path, monkeypatch):
    # Autouse fixture tabloyu zaten oluşturdu. Burada, gerçek sunucunun
    # ilk açılışını taklit etmek için tablosu OLMAYAN yepyeni bir dosyaya
    # geçiyoruz.
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "ilk_acilis.db"))

    # "with" ile kullanılan TestClient, uygulamayı gerçekten açar ve kapatır,
    # yani lifespan çalışır. conftest.py'deki client fixture'ında bu olmuyor.
    with TestClient(app) as acik_istemci:
        response = acik_istemci.get("/todos")

    # lifespan init_db()'yi çağırmasaydı tablo olmazdı ve SQLite
    # "no such table: todos" hatası verirdi.
    assert response.status_code == 200
    assert response.json() == []


def test_en_son_eklenen_gorev_silinince_id_tekrar_kullanilmaz(client):
    # Hazırla: iki görev oluştur (id 1 ve 2), sonra EN SON ekleneni (2) sil.
    # test_crud.py'deki test_silmeden_sonra_eklenen_gorev_yeni_bir_id_alir
    # 1'i siliyordu. Bu test, en büyük id silindiğinde ne olduğunu kontrol
    # ediyor: AUTOINCREMENT olmadan SQLite "en büyük id + 1" kullanırdı.
    client.post("/todos", json={"title": "Süt al"})
    client.post("/todos", json={"title": "Ekmek al"})
    client.delete("/todos/2")

    # Yap: yeni bir görev ekle.
    response = client.post("/todos", json={"title": "Çay al"})

    # Kontrol et: 2 daha önce silinmiş bir görevin id'siydi, tekrar verilmemeli.
    assert response.json() == {"id": 3, "title": "Çay al", "completed": False}
