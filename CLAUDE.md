# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Projenin amacı

Bu bir öğrenme projesi: FastAPI ile yazılan bir To-Do REST API'si. Kullanıcı REST mantığını, HTTP metodlarını ve veritabanı bağlantısını aşama aşama öğrenmek istiyor. Kullanıcıyla Türkçe konuşulur ve her adımda ne yapıldığı ve neden yapıldığı açıklanır. Koddaki yorumlar da Türkçedir.

Planlanan aşamalar (1., 2. ve 3. aşama tamamlandı):
1. Kurulum: venv ve FastAPI "merhaba" sunucusu (`main.py`)
2. REST/HTTP temelleri ve bellekteki bir liste üzerinde CRUD
3. Veriyi SQLite'a taşımak
4. Doğrulama ve hata yönetimi
5. Test etmek

Her aşama küçük tutulur ve bir sonrakine geçmeden önce açıklanır. Kullanıcı bir adımı kendisi yapmak istediğinde (örneğin venv kurulumu veya git komutları), komutları çalıştırmak yerine açıklamalı olarak verilir.

## Kullanılacak skill'ler

Kullanıcı bu projede aşağıdaki skill'lerin kullanılmasını istiyor:

- **test-driven-development:** Aşama 2'den itibaren her yeni endpoint veya davranış önce bir testle yazılır. Önce testin başarısız olduğu gösterilir (kırmızı), sonra en az kodla test geçirilir (yeşil), sonra gerekirse kod sadeleştirilir. Kullanıcıya her döngüde ne olduğu açıklanır.
- **systematic-debugging:** Bir test başarısız olduğunda veya beklenmedik bir hata çıktığında, düzeltme önermeden önce kök neden bulunur.
- **code-review:** Her aşamanın sonunda, commit'lemeden önce o aşamanın değişiklikleri incelenir. Bulgular kullanıcıya açıklanır.
- **graphify:** Mimariyi ve dosyalar arası ilişkileri görmek için kullanılır. Çıktısı (`graphify-out/`) Aşama 3'te üretilip kullanıcının isteğiyle silindi. Dokümanlar koddan geri kalırsa grafik eskimiş düğümler üretir, bu yüzden önce CLAUDE.md güncel olmalı.

## Komutlar (Windows / PowerShell)

```powershell
python -m venv .venv                      # ortamı oluştur (bir kez)
.\.venv\Scripts\Activate.ps1              # aktifleştir (her yeni terminalde)
pip install -r requirements.txt           # sabitlenmiş paketleri kur
uvicorn main:app --reload                 # geliştirme sunucusu: http://127.0.0.1:8000
```

Endpoint'leri denemek için etkileşimli dokümantasyon: http://127.0.0.1:8000/docs

Ortamı aktifleştirmeden çalıştırmak için venv'in Python'u doğrudan çağrılır: `.\.venv\Scripts\python.exe -m uvicorn main:app --reload`

Testler pytest ile `test_todos.py` içinde yazılır ve FastAPI `TestClient` kullanır. Starlette `TestClient` için `httpx` değil `httpx2` gerekir, aksi halde deprecation uyarısı verir. Henüz linter yok.

```powershell
python -m pytest -q                                          # tüm testler
python -m pytest -q test_todos.py::test_hic_gorev_yokken_liste_bos_doner   # tek test
```

## Yapı

Veri, Python'un kendi `sqlite3` modülüyle ve ham SQL ile SQLite'ta saklanır (ORM yok, bu kullanıcının bilinçli tercihi).

- `main.py`: FastAPI `app` ve CRUD endpoint'leri. Her endpoint `Depends(get_db)` ile istek başına bir bağlantı alır. PUT ve DELETE önce arayıp sonra değiştirmez, tek bir SQL ifadesi çalıştırır ve `rowcount == 0` ise 404 döner. `TodoId` path parametresini 2**63-1 ile sınırlar, çünkü daha büyük bir değer sqlite3'te `OverflowError` (500) üretir. `lifespan` açılışta `init_db()` çağırır.
- `database.py`: `DB_PATH` (dosyanın konumuna göre mutlak yol, `todos.db`), `init_db()` (`CREATE TABLE IF NOT EXISTS`, `id INTEGER PRIMARY KEY AUTOINCREMENT`, böylece silinen id'ler tekrar kullanılmaz) ve `get_db()` (yield'li dependency, `row_factory = sqlite3.Row`, `check_same_thread=False`).
- `models.py`: Pydantic istek modelleri (`TodoCreate`, `TodoUpdate`). Bunlar tablo değil, API'nin kabul ettiği JSON'un şablonu.
- `test_todos.py`: Autouse `gecici_veritabani` fixture'ı `monkeypatch` ile `database.DB_PATH`'i her test için `tmp_path` içindeki yeni bir dosyaya yönlendirir ve `init_db()` çağırır. Gerçek `todos.db`'ye dokunulmaz.
- `requirements.txt`: Paketler `==` ile sabitlenmiştir. Yeni bir paket eklendiğinde bu dosya da güncellenir.
- `.venv/`, `__pycache__/`, `.claude/` ve `todos.db` Git'e eklenmez. `.venv` kopyalanmaz veya commit'lenmez, `requirements.txt` ile yeniden oluşturulur.

Bilinen sınırlamalar ve ertelenen konular:
- **Şema değişikliği:** `CREATE TABLE IF NOT EXISTS` var olan tabloyu güncellemez. Tablo tanımı değişirse geliştirme ortamındaki `todos.db` silinmeli. Migration aracı yok.
- **Eşzamanlılık:** Aşama 2'deki "bul, sonra listeden çıkar" yarışı SQLite'a geçişle ortadan kalktı. id'yi SQLite üretiyor, UPDATE ve DELETE tek ifade.
- **Aşama 4 için:** Boş başlık kabul ediliyor. PUT gövdesindeki bilinmeyen alanlar sessizce yok sayılıyor.

## Git

Uzak repo (`origin`): https://github.com/tolgadydev/To-Do-API, dal: `main`. Tamamlanan her aşama ayrı bir commit olarak kaydedilir.
