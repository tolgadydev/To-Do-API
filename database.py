# database.py — SQLite veritabanı bağlantısı ve tablo kurulumu
#
# sqlite3, Python'un kendi modülüdür, ek paket kurmaya gerek yok.
# SQLite ayrı bir sunucu programı değildir: tüm veritabanı tek bir
# dosyada (todos.db) durur ve Python o dosyayı doğrudan okuyup yazar.

import sqlite3

# Veritabanı dosyasının yolu. Testler bunu monkeypatch ile
# geçici bir dosyaya yönlendirir.
DB_PATH = "todos.db"


def init_db():
    # connect(): dosyaya bağlanır. Dosya yoksa boş bir veritabanı olarak oluşturur.
    conn = sqlite3.connect(DB_PATH)

    # CREATE TABLE: "todos" adında, üç sütunlu bir tablo oluştur.
    # IF NOT EXISTS: tablo zaten varsa hiçbir şey yapma. Bu sayede
    # uygulama her açıldığında güvenle çağrılabilir, veriler silinmez.
    #
    # - id INTEGER PRIMARY KEY AUTOINCREMENT: her satırın benzersiz kimliği.
    #   Değer vermezsek SQLite kendisi üretir. AUTOINCREMENT olmadan SQLite
    #   "en büyük id + 1" kullanır, yani en son eklenen satır silinirse onun
    #   id'si tekrar verilir. AUTOINCREMENT ile SQLite şimdiye kadar verdiği
    #   en büyük id'yi ayrı bir tabloda (sqlite_sequence) saklar ve hep
    #   ondan devam eder, böylece silinen id'ler asla tekrar kullanılmaz.
    # - title TEXT NOT NULL: metin, boş (NULL) olamaz.
    # - completed INTEGER NOT NULL DEFAULT 0: SQLite'ta bool yok,
    #   0 = False, 1 = True. Değer verilmezse 0 olur.
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS todos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            completed INTEGER NOT NULL DEFAULT 0
        )
        """
    )

    # commit(): yapılan değişiklikleri dosyaya kalıcı olarak yaz.
    conn.commit()
    conn.close()


# FastAPI "dependency" (bağımlılık) fonksiyonu. Endpoint'ler
# Depends(get_db) yazarak her istek için bir bağlantı ister.
#
# yield'li fonksiyon iki parçalı çalışır:
# 1. yield'den önceki kısım isteğin başında çalışır: bağlantıyı açar.
# 2. FastAPI bağlantıyı endpoint'e verir, endpoint işini yapar.
# 3. İstek bitince yield'den sonraki kısım çalışır: bağlantıyı kapatır.
# try/finally sayesinde endpoint hata fırlatsa bile (örneğin 404)
# bağlantı mutlaka kapatılır.
def get_db():
    # check_same_thread=False: sqlite3 normalde bir bağlantının sadece onu
    # açan thread'de kullanılmasına izin verir. FastAPI ise dependency'yi ve
    # endpoint'i farklı thread'lerde çalıştırabilir. Her istek kendi
    # bağlantısını aldığı ve kimseyle paylaşmadığı için bu kontrolü kapatmak güvenli.
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)

    # row_factory = sqlite3.Row: satırları tuple yerine sütun adıyla
    # erişilebilen nesneler olarak döndür: row["title"] gibi.
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()
