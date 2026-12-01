# test_todos.py — To-Do API testleri
#
# TestClient, gerçek bir sunucu başlatmadan uygulamamıza HTTP isteği
# göndermemizi sağlar. İstek gerçekten FastAPI'nin içinden geçer,
# yani endpoint'leri gerçekten çalıştırmış oluruz.

import sqlite3

import pytest
from fastapi.testclient import TestClient

import database
from main import app

client = TestClient(app)          # app'imize bağlı bir istemci oluştur


# Fixture: pytest'in her testten önce otomatik çalıştırdığı hazırlık kodu.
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


def test_gorev_put_ile_guncellenir():
    client.post("/todos", json={"title": "Süt al"})

    # PUT ile görevin YENİ halini bütün olarak gönderiyoruz.
    response = client.put("/todos/1", json={"title": "Ekmek al", "completed": True})

    assert response.status_code == 200
    # id aynı kalır, değişen alanlar yeni değerlerini alır.
    assert response.json() == {"id": 1, "title": "Ekmek al", "completed": True}


def test_guncellenen_gorev_okununca_yeni_hali_doner():
    # Güncelleme sadece yanıtta değil, gerçekten kayıtta da olmuş mu?
    client.post("/todos", json={"title": "Süt al"})
    client.put("/todos/1", json={"title": "Ekmek al", "completed": True})

    response = client.get("/todos/1")

    assert response.json() == {"id": 1, "title": "Ekmek al", "completed": True}


def test_olmayan_gorev_guncellenince_404_doner():
    response = client.put("/todos/999", json={"title": "Ekmek al", "completed": True})

    assert response.status_code == 404
    assert response.json() == {"detail": "Görev bulunamadı"}


def test_gorev_silinince_204_doner():
    client.post("/todos", json={"title": "Süt al"})

    response = client.delete("/todos/1")

    # 204 No Content: "başarılı, ama sana geri gönderecek bir şeyim yok."
    assert response.status_code == 204
    # Gövde gerçekten boş mu? response.content ham baytları verir.
    assert response.content == b""


def test_silinen_gorev_artik_okunamaz():
    # Silme gerçekten kayıttan da kaldırdı mı?
    client.post("/todos", json={"title": "Süt al"})
    client.delete("/todos/1")

    response = client.get("/todos/1")

    assert response.status_code == 404


def test_olmayan_gorev_silinince_404_doner():
    response = client.delete("/todos/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Görev bulunamadı"}


def test_silmeden_sonra_eklenen_gorev_yeni_bir_id_alir():
    # Hazırla: iki görev oluştur (id 1 ve 2), sonra 1'i sil.
    # Listede sadece id'si 2 olan "Ekmek al" kalır.
    client.post("/todos", json={"title": "Süt al"})
    client.post("/todos", json={"title": "Ekmek al"})
    client.delete("/todos/1")

    # Yap: üçüncü bir görev ekle.
    response = client.post("/todos", json={"title": "Çay al"})

    # Kontrol et: yeni görev daha önce hiç kullanılmamış bir id almalı.
    # 2 olamaz (Ekmek al'ın id'si), 1 de olamaz (silinmiş bir görevin
    # id'si tekrar kullanılırsa, eski id'yi bilen biri yanlış göreve ulaşır).
    assert response.json() == {"id": 3, "title": "Çay al", "completed": False}


def test_olusturulan_gorev_veritabani_dosyasina_kaydedilir():
    client.post("/todos", json={"title": "Süt al"})

    # API'yi atlayıp veritabanı dosyasını doğrudan açıyoruz.
    # Görev gerçekten dosyaya yazıldıysa burada görmeliyiz.
    conn = sqlite3.connect(database.DB_PATH)
    satirlar = conn.execute("SELECT id, title, completed FROM todos").fetchall()
    conn.close()

    # SQLite'ta ayrı bir bool tipi yok: False, 0 olarak saklanır.
    # fetchall() her satırı bir tuple (demet) olarak döndürür.
    assert satirlar == [(1, "Süt al", 0)]


def test_en_son_eklenen_gorev_silinince_id_tekrar_kullanilmaz():
    # Hazırla: iki görev oluştur (id 1 ve 2), sonra EN SON ekleneni (2) sil.
    # test_silmeden_sonra_eklenen_gorev_yeni_bir_id_alir 1'i siliyordu.
    # Bu test, en büyük id silindiğinde ne olduğunu kontrol ediyor.
    client.post("/todos", json={"title": "Süt al"})
    client.post("/todos", json={"title": "Ekmek al"})
    client.delete("/todos/2")

    # Yap: yeni bir görev ekle.
    response = client.post("/todos", json={"title": "Çay al"})

    # Kontrol et: 2 daha önce silinmiş bir görevin id'siydi, tekrar verilmemeli.
    assert response.json() == {"id": 3, "title": "Çay al", "completed": False}


# parametrize: aynı testi farklı girdilerle birden fazla kez çalıştırır.
# Burada GET, PUT ve DELETE için ayrı ayrı çalışır (3 test olarak sayılır).
@pytest.mark.parametrize(
    "metod, govde",
    [
        ("GET", None),
        ("PUT", {"title": "Ekmek al", "completed": True}),
        ("DELETE", None),
    ],
)
def test_sqlite_sinirindan_buyuk_id_422_doner(metod, govde):
    # SQLite tamsayıları 64 bitte saklar: en büyük değer 2**63 - 1.
    # Bundan büyük bir id sunucuyu çökertmemeli (500), "geçersiz istek"
    # olarak reddedilmeli (422).
    response = client.request(metod, f"/todos/{2**63}", json=govde)

    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Aşama 4: Doğrulama
#
# Başlık kuralları hem oluştururken (POST) hem güncellerken (PUT) geçerli.
# Her kuralı iki metod için ayrı ayrı yazmak yerine, testleri
# parametrize ile iki metod için de çalıştırıyoruz.
# ---------------------------------------------------------------------------


def gorev_gonder(metod, govde):
    # POST: yeni bir görev oluşturmaya çalışır.
    # PUT: önce geçerli bir görev oluşturur, sonra onu güncellemeye çalışır.
    #      PUT'ta completed da zorunlu olduğu için, govde'de yoksa False ekler.
    if metod == "POST":
        return client.post("/todos", json=govde)
    client.post("/todos", json={"title": "Süt al"})
    return client.put("/todos/1", json={"completed": False, **govde})


@pytest.mark.parametrize("metod", ["POST", "PUT"])
def test_bos_baslik_422_doner(metod):
    response = gorev_gonder(metod, {"title": ""})

    # 422 Unprocessable Content: "isteğin biçimi doğru (geçerli JSON),
    # ama içeriği kurallara uymuyor."
    assert response.status_code == 422


@pytest.mark.parametrize("metod", ["POST", "PUT"])
def test_sadece_bosluktan_olusan_baslik_422_doner(metod):
    # Üç boşluk + bir sekme (\t): uzunluğu 4, ama içinde görünür bir şey yok.
    response = gorev_gonder(metod, {"title": "   \t"})

    assert response.status_code == 422


@pytest.mark.parametrize("metod", ["POST", "PUT"])
def test_basliktaki_kenar_bosluklari_kirpilir(metod):
    # Dikkat: PUT'ta gorev_gonder görevi önce "Süt al" ile oluşturuyor.
    # Burada da "Süt al" bekleseydik, PUT hiç çalışmasa bile test geçerdi.
    # Beklenen değer, başlangıç değerinden FARKLI olmalı.
    yanit = gorev_gonder(metod, {"title": "  Ekmek al  "})
    assert yanit.status_code in (200, 201)

    # Kaydedilen hali GET ile okuyoruz: kırpma hem yanıtta değil,
    # veritabanında da olmuş olmalı. Aradaki boşluk ("Ekmek al") kalmalı.
    response = client.get("/todos/1")

    assert response.json()["title"] == "Ekmek al"


@pytest.mark.parametrize("metod", ["POST", "PUT"])
def test_200_karakterden_uzun_baslik_422_doner(metod):
    # "a" * 201: 201 tane "a" harfinden oluşan bir metin.
    response = gorev_gonder(metod, {"title": "a" * 201})

    assert response.status_code == 422


@pytest.mark.parametrize("metod", ["POST", "PUT"])
def test_tam_200_karakterlik_baslik_kabul_edilir(metod):
    # Sınırın kendisi: 200 karakter hâlâ geçerli olmalı ("en fazla 200").
    response = gorev_gonder(metod, {"title": "a" * 200})

    # 2xx: POST için 201, PUT için 200. İkisi de "başarılı" demek.
    assert response.status_code in (200, 201)
    assert response.json()["title"] == "a" * 200


# Bu sefer parametrize iki değer alıyor: metod ve gövde.
# Her satır bir test: ("POST", {...}) bir test, ("PUT", {...}) bir test.
@pytest.mark.parametrize(
    "metod, govde",
    [
        # Modelde olmayan bir alan: istemci bir "öncelik" ayarladığını sanıyor.
        ("POST", {"title": "Süt al", "priority": 1}),
        # Code-review'da bulunan açık: istemci id'yi değiştirdiğini sanıyor.
        ("PUT", {"title": "Süt al", "id": 5}),
    ],
)
def test_bilinmeyen_alan_422_doner(metod, govde):
    response = gorev_gonder(metod, govde)

    # Sessizce yok saymak yerine reddediyoruz: istemci gönderdiği
    # bir alanın işe yaramadığını hemen öğrenmeli.
    assert response.status_code == 422


# İki parametrize üst üste: pytest tüm kombinasyonları dener.
# 3 metod x 2 id = 6 test (GET/0, GET/-5, PUT/0, PUT/-5, DELETE/0, DELETE/-5).
@pytest.mark.parametrize("todo_id", [0, -5])
@pytest.mark.parametrize(
    "metod, govde",
    [
        ("GET", None),
        ("PUT", {"title": "Ekmek al", "completed": True}),
        ("DELETE", None),
    ],
)
def test_sifir_veya_negatif_id_422_doner(metod, govde, todo_id):
    # id'ler 1'den başlar: 0 veya negatif bir id hiçbir zaman var olamaz.
    # Bu "görev bulunamadı" (404) değil, "geçersiz istek" (422).
    response = client.request(metod, f"/todos/{todo_id}", json=govde)

    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Aşama 6: Arayüz
#
# Arayüzün kendisi (düğmeler, liste) tarayıcıda çalışan JavaScript, onu
# pytest ile test etmiyoruz. Burada test ettiğimiz şey sunucunun sözü:
# ana sayfada arayüzü, /static/ altında da onun dosyalarını sunması.
# ---------------------------------------------------------------------------


def test_ana_sayfa_html_arayuzu_doner():
    response = client.get("/")

    assert response.status_code == 200
    # Content-Type: yanıtın türünü söyleyen başlık (header).
    # Tarayıcı bunu "text/html" görünce gövdeyi bir sayfa olarak çizer.
    # "application/json" görseydi JSON metni olarak gösterirdi.
    assert response.headers["content-type"].startswith("text/html")


def test_arayuzun_javascript_dosyasi_sunulur():
    response = client.get("/static/app.js")

    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]


# ---------------------------------------------------------------------------
# PATCH: kısmi güncelleme
#
# PUT "tamamını değiştir" demek: title'ı da göndermek zorunda. Arayüz
# sadece bir kutucuğu işaretlerken, ekrandaki (belki eskimiş) başlığı da
# geri yazıyordu. PATCH ise sadece gönderilen alanı değiştirir.
# ---------------------------------------------------------------------------


def test_patch_sadece_tamamlandi_durumunu_degistirir():
    client.post("/todos", json={"title": "Süt al"})
    # Başka biri (başka bir sekme) başlığı değiştiriyor...
    client.put("/todos/1", json={"title": "Laktozsuz süt al", "completed": False})

    # ...ve biz sadece "tamamlandı" bilgisini gönderiyoruz.
    response = client.patch("/todos/1", json={"completed": True})

    assert response.status_code == 200
    # Başlık, PUT'tan gelen YENİ haliyle kalmalı: PATCH ona dokunmaz.
    beklenen = {"id": 1, "title": "Laktozsuz süt al", "completed": True}
    assert response.json() == beklenen
    assert client.get("/todos/1").json() == beklenen


def test_olmayan_gorev_patch_edilince_404_doner():
    response = client.patch("/todos/999", json={"completed": True})

    assert response.status_code == 404
    assert response.json() == {"detail": "Görev bulunamadı"}


def test_patch_bilinmeyen_alan_422_doner():
    client.post("/todos", json={"title": "Süt al"})

    # PATCH sadece "completed" alır. Başlık değiştirmek PUT'un işi.
    response = client.patch("/todos/1", json={"completed": True, "title": "X"})

    assert response.status_code == 422
