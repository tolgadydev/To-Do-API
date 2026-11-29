# test_todos.py — To-Do API testleri
#
# TestClient, gerçek bir sunucu başlatmadan uygulamamıza HTTP isteği
# göndermemizi sağlar. İstek gerçekten FastAPI'nin içinden geçer,
# yani endpoint'leri gerçekten çalıştırmış oluruz.

import pytest
from fastapi.testclient import TestClient

import main
from main import app

client = TestClient(app)          # app'imize bağlı bir istemci oluştur


# Fixture: pytest'in her testten önce otomatik çalıştırdığı hazırlık kodu.
# autouse=True → hiçbir teste elle eklemeye gerek yok, hepsine uygulanır.
# Neden gerekli? main.todos tüm testlerin paylaştığı TEK bir liste.
# Bir test görev eklerse, sonraki test o görevi görür ve sonuç
# testlerin çalışma sırasına bağlı hale gelir. Her test temiz bir
# listeyle başlasın diye listeyi her seferinde boşaltıyoruz.
@pytest.fixture(autouse=True)
def bos_listeyle_basla():
    main.todos.clear()


def test_hic_gorev_yokken_liste_bos_doner():
    # Hiç görev eklenmemişken GET /todos boş bir liste dönmeli.
    response = client.get("/todos")              # GET /todos isteği at

    assert response.status_code == 200         # 200, 404 gibi durum kodu
    assert response.json() == []               # JSON gövdeyi Python nesnesine çevir → []


def test_yeni_gorev_olusturulunca_201_ve_gorevi_doner():
    # POST /todos isteğinin gövdesine (body) JSON olarak görev başlığını koyuyoruz.
    response = client.post("/todos", json={"title": "Süt al"})

    # 201 Created: "isteğin başarılı oldu VE yeni bir kaynak oluşturuldu."
    assert response.status_code == 201
    # Sunucu oluşturduğu görevi geri döner: kendi verdiği id ve
    # varsayılan olarak "tamamlanmadı" (completed=False) bilgisiyle.
    assert response.json() == {"id": 1, "title": "Süt al", "completed": False}


def test_olusturulan_gorev_listede_gorunur():
    # Oluşturma gerçekten kaydedildi mi? Bunu GET ile tekrar okuyarak anlarız.
    client.post("/todos", json={"title": "Süt al"})

    response = client.get("/todos")

    assert response.json() == [{"id": 1, "title": "Süt al", "completed": False}]


def test_tek_gorev_id_ile_okunur():
    client.post("/todos", json={"title": "Süt al"})

    # {todo_id} yerine 1 yazıyoruz: /todos/1 → "id'si 1 olan görev"
    response = client.get("/todos/1")

    assert response.status_code == 200
    assert response.json() == {"id": 1, "title": "Süt al", "completed": False}


def test_olmayan_gorev_okununca_404_doner():
    # Liste boş, yani id'si 999 olan bir görev yok.
    response = client.get("/todos/999")

    assert response.status_code == 404
    # Sadece 404'e bakmak yetmez: FastAPI tanımadığı her adres için
    # zaten 404 döner. Hata mesajını da kontrol ederek bu 404'ün
    # BİZİM kodumuzdan geldiğinden emin oluyoruz.
    assert response.json() == {"detail": "Görev bulunamadı"}
