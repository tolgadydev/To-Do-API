# conftest.py — Tüm test dosyalarının paylaştığı hazırlık kodu
#
# pytest bu dosyayı kendisi bulur ve içindeki fixture'ları, aynı klasördeki
# (ve alt klasörlerdeki) BÜTÜN test dosyalarına otomatik olarak sunar.
# Test dosyalarının bu dosyayı import etmesine gerek yoktur.
#
# TestClient, gerçek bir sunucu başlatmadan uygulamamıza HTTP isteği
# göndermemizi sağlar. İstek gerçekten FastAPI'nin içinden geçer,
# yani endpoint'leri gerçekten çalıştırmış oluruz.

import pytest
from fastapi.testclient import TestClient

import database
from main import app


# autouse=True → hiçbir teste elle eklemeye gerek yok, hepsine uygulanır.
#
# tmp_path ve monkeypatch, pytest'in hazır fixture'ları:
# - tmp_path: her test için yeni, boş, geçici bir klasör.
# - monkeypatch: bir değişkeni sadece bu test süresince değiştirir,
#   test bitince eski değerine geri döndürür.
# Böylece her test kendi boş veritabanı dosyasıyla başlar. Gerçek
# todos.db dosyasına hiç dokunulmaz ve testler birbirini etkilemez.
@pytest.fixture(autouse=True)
def gecici_veritabani(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "test.db"))
    database.init_db()


# client fixture'ı: Bir test fonksiyonu parametre olarak "client" yazarsa,
# pytest bu fonksiyonu çalıştırır ve dönen değeri o parametreye koyar.
# (Önceden her dosyanın en üstünde "client = TestClient(app)" vardı.)
@pytest.fixture
def client():
    return TestClient(app)
