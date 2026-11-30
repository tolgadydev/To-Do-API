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

    # GEÇİCİ: main.py hâlâ bellekteki listeyi kullanıyor. Endpoint'ler
    # SQL'e geçince bu iki satır silinecek.
    main.todos.clear()
    main.next_id = 1