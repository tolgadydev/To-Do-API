# test_crud.py — Görevleri oluşturma, okuma, güncelleme, silme (CRUD)
#
# client ve geçici veritabanı conftest.py'den geliyor.


# --- Oluşturma ve okuma (POST, GET) ---


def test_hic_gorev_yokken_liste_bos_doner(client):
    # Hiç görev eklenmemişken GET /todos boş bir liste dönmeli.
    response = client.get("/todos")              # GET /todos isteği at

    assert response.status_code == 200         # 200, 404 gibi durum kodu
    assert response.json() == []               # JSON gövdeyi Python nesnesine çevir → []


def test_yeni_gorev_olusturulunca_201_ve_gorevi_doner(client):
    # POST /todos isteğinin gövdesine (body) JSON olarak görev başlığını koyuyoruz.
    response = client.post("/todos", json={"title": "Süt al"})

    # 201 Created: "isteğin başarılı oldu VE yeni bir kaynak oluşturuldu."
    assert response.status_code == 201
    # Sunucu oluşturduğu görevi geri döner: kendi verdiği id ve
    # varsayılan olarak "tamamlanmadı" (completed=False) bilgisiyle.
    assert response.json() == {"id": 1, "title": "Süt al", "completed": False}


def test_olusturulan_gorev_listede_gorunur(client):
    # Oluşturma gerçekten kaydedildi mi? Bunu GET ile tekrar okuyarak anlarız.
    client.post("/todos", json={"title": "Süt al"})

    response = client.get("/todos")

    assert response.json() == [{"id": 1, "title": "Süt al", "completed": False}]


def test_tek_gorev_id_ile_okunur(client):
    client.post("/todos", json={"title": "Süt al"})

    # {todo_id} yerine 1 yazıyoruz: /todos/1 → "id'si 1 olan görev"
    response = client.get("/todos/1")

    assert response.status_code == 200
    assert response.json() == {"id": 1, "title": "Süt al", "completed": False}


def test_olmayan_gorev_okununca_404_doner(client):
    # Liste boş, yani id'si 999 olan bir görev yok.
    response = client.get("/todos/999")

    assert response.status_code == 404
    # Sadece 404'e bakmak yetmez: FastAPI tanımadığı her adres için
    # zaten 404 döner. Hata mesajını da kontrol ederek bu 404'ün
    # BİZİM kodumuzdan geldiğinden emin oluyoruz.
    assert response.json() == {"detail": "Görev bulunamadı"}


# --- Tam güncelleme (PUT) ---


def test_gorev_put_ile_guncellenir(client):
    client.post("/todos", json={"title": "Süt al"})

    # PUT ile görevin YENİ halini bütün olarak gönderiyoruz.
    response = client.put("/todos/1", json={"title": "Ekmek al", "completed": True})

    assert response.status_code == 200
    # id aynı kalır, değişen alanlar yeni değerlerini alır.
    assert response.json() == {"id": 1, "title": "Ekmek al", "completed": True}


def test_guncellenen_gorev_okununca_yeni_hali_doner(client):
    # Güncelleme sadece yanıtta değil, gerçekten kayıtta da olmuş mu?
    client.post("/todos", json={"title": "Süt al"})
    client.put("/todos/1", json={"title": "Ekmek al", "completed": True})

    response = client.get("/todos/1")

    assert response.json() == {"id": 1, "title": "Ekmek al", "completed": True}


def test_olmayan_gorev_guncellenince_404_doner(client):
    response = client.put("/todos/999", json={"title": "Ekmek al", "completed": True})

    assert response.status_code == 404
    assert response.json() == {"detail": "Görev bulunamadı"}


# --- Kısmi güncelleme (PATCH) ---
#
# PUT "tamamını değiştir" demek: title'ı da göndermek zorunda. Arayüz
# sadece bir kutucuğu işaretlerken, ekrandaki (belki eskimiş) başlığı da
# geri yazıyordu. PATCH ise sadece gönderilen alanı değiştirir.


def test_patch_sadece_tamamlandi_durumunu_degistirir(client):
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


def test_olmayan_gorev_patch_edilince_404_doner(client):
    response = client.patch("/todos/999", json={"completed": True})

    assert response.status_code == 404
    assert response.json() == {"detail": "Görev bulunamadı"}


def test_patch_bilinmeyen_alan_422_doner(client):
    client.post("/todos", json={"title": "Süt al"})

    # PATCH sadece "completed" alır. Başlık değiştirmek PUT'un işi.
    response = client.patch("/todos/1", json={"completed": True, "title": "X"})

    assert response.status_code == 422


# --- Silme (DELETE) ---


def test_gorev_silinince_204_doner(client):
    client.post("/todos", json={"title": "Süt al"})

    response = client.delete("/todos/1")

    # 204 No Content: "başarılı, ama sana geri gönderecek bir şeyim yok."
    assert response.status_code == 204
    # Gövde gerçekten boş mu? response.content ham baytları verir.
    assert response.content == b""


def test_silinen_gorev_artik_okunamaz(client):
    # Silme gerçekten kayıttan da kaldırdı mı?
    client.post("/todos", json={"title": "Süt al"})
    client.delete("/todos/1")

    response = client.get("/todos/1")

    assert response.status_code == 404


def test_olmayan_gorev_silinince_404_doner(client):
    response = client.delete("/todos/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Görev bulunamadı"}


def test_silmeden_sonra_eklenen_gorev_yeni_bir_id_alir(client):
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
