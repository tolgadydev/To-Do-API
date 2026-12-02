# test_dogrulama.py — Hatalı girdilerin reddedilmesi (422)
#
# Başlık kuralları hem oluştururken (POST) hem güncellerken (PUT) geçerli.
# Her kuralı iki metod için ayrı ayrı yazmak yerine, testleri
# parametrize ile iki metod için de çalıştırıyoruz.
#
# client ve geçici veritabanı conftest.py'den geliyor.

import pytest


def gorev_gonder(client, metod, govde):
    # POST: yeni bir görev oluşturmaya çalışır.
    # PUT: önce geçerli bir görev oluşturur, sonra onu güncellemeye çalışır.
    #      PUT'ta completed da zorunlu olduğu için, govde'de yoksa False ekler.
    if metod == "POST":
        return client.post("/todos", json=govde)
    client.post("/todos", json={"title": "Süt al"})
    return client.put("/todos/1", json={"completed": False, **govde})


# --- Başlık kuralları ---


@pytest.mark.parametrize("metod", ["POST", "PUT"])
def test_bos_baslik_422_doner(client, metod):
    response = gorev_gonder(client, metod, {"title": ""})

    # 422 Unprocessable Content: "isteğin biçimi doğru (geçerli JSON),
    # ama içeriği kurallara uymuyor."
    assert response.status_code == 422


@pytest.mark.parametrize("metod", ["POST", "PUT"])
def test_sadece_bosluktan_olusan_baslik_422_doner(client, metod):
    # Üç boşluk + bir sekme (\t): uzunluğu 4, ama içinde görünür bir şey yok.
    response = gorev_gonder(client, metod, {"title": "   \t"})

    assert response.status_code == 422


@pytest.mark.parametrize("metod", ["POST", "PUT"])
def test_basliktaki_kenar_bosluklari_kirpilir(client, metod):
    # Dikkat: PUT'ta gorev_gonder görevi önce "Süt al" ile oluşturuyor.
    # Burada da "Süt al" bekleseydik, PUT hiç çalışmasa bile test geçerdi.
    # Beklenen değer, başlangıç değerinden FARKLI olmalı.
    yanit = gorev_gonder(client, metod, {"title": "  Ekmek al  "})
    assert yanit.status_code in (200, 201)

    # Kaydedilen hali GET ile okuyoruz: kırpma hem yanıtta değil,
    # veritabanında da olmuş olmalı. Aradaki boşluk ("Ekmek al") kalmalı.
    response = client.get("/todos/1")

    assert response.json()["title"] == "Ekmek al"


@pytest.mark.parametrize("metod", ["POST", "PUT"])
def test_200_karakterden_uzun_baslik_422_doner(client, metod):
    # "a" * 201: 201 tane "a" harfinden oluşan bir metin.
    response = gorev_gonder(client, metod, {"title": "a" * 201})

    assert response.status_code == 422


@pytest.mark.parametrize("metod", ["POST", "PUT"])
def test_tam_200_karakterlik_baslik_kabul_edilir(client, metod):
    # Sınırın kendisi: 200 karakter hâlâ geçerli olmalı ("en fazla 200").
    response = gorev_gonder(client, metod, {"title": "a" * 200})

    # 2xx: POST için 201, PUT için 200. İkisi de "başarılı" demek.
    assert response.status_code in (200, 201)
    assert response.json()["title"] == "a" * 200


# --- Bilinmeyen alanlar ---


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
def test_bilinmeyen_alan_422_doner(client, metod, govde):
    response = gorev_gonder(client, metod, govde)

    # Sessizce yok saymak yerine reddediyoruz: istemci gönderdiği
    # bir alanın işe yaramadığını hemen öğrenmeli.
    assert response.status_code == 422


# --- id sınırları: 1 ile 2**63 - 1 arası ---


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
def test_sqlite_sinirindan_buyuk_id_422_doner(client, metod, govde):
    # SQLite tamsayıları 64 bitte saklar: en büyük değer 2**63 - 1.
    # Bundan büyük bir id sunucuyu çökertmemeli (500), "geçersiz istek"
    # olarak reddedilmeli (422).
    response = client.request(metod, f"/todos/{2**63}", json=govde)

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
def test_sifir_veya_negatif_id_422_doner(client, metod, govde, todo_id):
    # id'ler 1'den başlar: 0 veya negatif bir id hiçbir zaman var olamaz.
    # Bu "görev bulunamadı" (404) değil, "geçersiz istek" (422).
    response = client.request(metod, f"/todos/{todo_id}", json=govde)

    assert response.status_code == 422
