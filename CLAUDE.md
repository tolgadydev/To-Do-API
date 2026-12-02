# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Projenin amacı

Bu bir öğrenme projesi: FastAPI ile yazılan bir To-Do REST API'si. Kullanıcı REST mantığını, HTTP metodlarını ve veritabanı bağlantısını aşama aşama öğrenmek istiyor. Kullanıcıyla Türkçe konuşulur ve her adımda ne yapıldığı ve neden yapıldığı açıklanır. Koddaki yorumlar da Türkçedir.

Planlanan aşamaların hepsi (1–6) tamamlandı:
1. Kurulum: venv ve FastAPI "merhaba" sunucusu (`main.py`)
2. REST/HTTP temelleri ve bellekteki bir liste üzerinde CRUD
3. Veriyi SQLite'a taşımak
4. Doğrulama ve hata yönetimi
5. Test etmek
6. Basit arayüz: düz HTML + JavaScript `fetch`, framework ve build aracı yok. FastAPI tarafından sunulur (aynı origin, CORS gerekmez). Hata mesajlarını 422 gövdesindeki `type` ve `loc` alanlarına göre gösterir, İngilizce `msg`'ye göre değil. 5. aşamayla sırası esnek.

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

Arayüz: http://127.0.0.1:8000/ — Endpoint'leri denemek için etkileşimli dokümantasyon: http://127.0.0.1:8000/docs

Claude'un tarayıcı paneli için `.claude/launch.json`'da `todo-api` adında bir yapılandırma var. Kullanıcının kendi sunucusuyla çakışmasın diye 8001 portunu kullanır. İki sunucu da aynı `todos.db`'yi kullanır (`DB_PATH` mutlak).

Ortamı aktifleştirmeden çalıştırmak için venv'in Python'u doğrudan çağrılır: `.\.venv\Scripts\python.exe -m uvicorn main:app --reload`

Testler pytest ile `tests/` klasöründe yazılır ve FastAPI `TestClient` kullanır. Starlette `TestClient` için `httpx` değil `httpx2` gerekir, aksi halde deprecation uyarısı verir. `pytest.ini` testleri `tests/` altında arar ve proje klasörünü `pythonpath`'e ekler (testler `import main` yapabilsin diye). Henüz linter yok.

```powershell
python -m pytest -q                                                     # tüm testler
python -m pytest -q tests/test_crud.py                                  # tek dosya
python -m pytest -q tests/test_crud.py::test_hic_gorev_yokken_liste_bos_doner   # tek test
python -m pytest -q --cov=main --cov=database --cov=models --cov-branch --cov-report=term-missing   # kapsam raporu
```

Kapsam şu an %100 (satır ve dal). Yeni kod eklenince bu raporla test edilmeyen satırlara bakılır. Ama yüksek kapsam tek başına yeterli değil: bir testin gerçekten bir hatayı yakalayabildiğini görmek için kod geçici olarak bozulup (mutasyon) testin kırmızıya döndüğü kontrol edilir.

## Yapı

Veri, Python'un kendi `sqlite3` modülüyle ve ham SQL ile SQLite'ta saklanır (ORM yok, bu kullanıcının bilinçli tercihi).

- `main.py`: FastAPI `app` ve CRUD endpoint'leri. Her endpoint `Depends(get_db)` ile istek başına bir bağlantı alır. PUT ve DELETE önce arayıp sonra değiştirmez, tek bir SQL ifadesi çalıştırır ve `rowcount == 0` ise 404 döner. PATCH sadece `completed`'ı değiştirir ve `UPDATE ... RETURNING` ile güncellenen satırı tek ifadede geri alır. `GET /` arayüzü (`static/index.html`) döndürür, `/static` adresi `StaticFiles` ile `static/` klasörüne bağlıdır (`STATIC_DIR` mutlak yol). `TodoId` path parametresini 1 ile 2**63-1 arasında sınırlar (`ge=1`, `le=2**63 - 1`): 0 ve negatifler hiç var olamayacağı için, büyük değerler ise sqlite3'te `OverflowError` (500) ürettiği için 422 döner. Bu aralıkta olup bulunamayan id 404 döner. `lifespan` açılışta `init_db()` çağırır.
- `database.py`: `DB_PATH` (dosyanın konumuna göre mutlak yol, `todos.db`), `init_db()` (`CREATE TABLE IF NOT EXISTS`, `id INTEGER PRIMARY KEY AUTOINCREMENT`, böylece silinen id'ler tekrar kullanılmaz) ve `get_db()` (yield'li dependency, `row_factory = sqlite3.Row`, `check_same_thread=False`).
- `models.py`: Pydantic istek modelleri (`TodoCreate`, `TodoUpdate`, PATCH için sadece `completed` içeren `TodoDurum`). Bunlar tablo değil, API'nin kabul ettiği JSON'un şablonu. Ortak `Baslik` tipi: `strip_whitespace=True`, `min_length=1`, `max_length=200` (önce kırpar, sonra uzunluğa bakar). İki modelde de `extra="forbid"`, yani bilinmeyen alanlar 422. Doğrulama hataları FastAPI'nin varsayılan 422 formatıyla döner, özel exception handler yok (kullanıcının kararı).
- `tests/`: Test paketi, konulara göre bölünmüş: `test_crud.py` (GET/POST/PUT/PATCH/DELETE), `test_veritabani.py` (dosyaya kayıt, `lifespan`, `AUTOINCREMENT`), `test_dogrulama.py` (422 kuralları), `test_arayuz.py` (`/` ve `/static`).
  - `conftest.py`: Tüm dosyalara otomatik sunulan fixture'lar. Autouse `gecici_veritabani` fixture'ı `monkeypatch` ile `database.DB_PATH`'i her test için `tmp_path` içindeki yeni bir dosyaya yönlendirir ve `init_db()` çağırır, böylece gerçek `todos.db`'ye dokunulmaz. `client` fixture'ı bir `TestClient(app)` verir. Testler onu parametre olarak alır.
  - `client` fixture'ı `with` olmadan oluşturulduğu için `lifespan` çalışmaz. `lifespan`'i test eden tek test (`test_uygulama_acilinca_tablo_olusturulur`) kendi `with TestClient(app)`'ini kullanır.
  - `test_dogrulama.py`'deki `gorev_gonder(client, metod, govde)` yardımcısı ve `parametrize` her kuralı POST ve PUT için birlikte test eder. PUT'ta yardımcı önce "Süt al" başlıklı bir görev oluşturur, bu yüzden PUT sonrası beklenen değer "Süt al" olmamalı (yoksa PUT başarısız olsa da test geçer).
- `static/`: Arayüz. `index.html` (iskelet, öğeleri `id` ile), `style.css` (renkler en üstte CSS değişkenlerinde, `prefers-color-scheme` ile koyu tema), `app.js` (davranış). `app.js`'teki ilkeler:
  - Tüm istekler tek bir `istek()` fonksiyonundan geçer. `fetch` 404/422'de hata fırlatmadığı için `!yanit.ok` kontrolü orada yapılır.
  - Doğru bilgi sunucuda: her değişiklikten sonra liste `GET /todos` ile baştan çekilir. Bir istek başarısız olursa ekran eski haline döndürülür (örneğin kutucuk geri alınır).
  - Doğrulama kuralları sadece sunucuda (`models.py`). Arayüz başlığı kontrol etmez, `maxlength` de kullanmaz. 422'deki `type` alanını Türkçe mesaja çevirir (`HATA_MESAJLARI`).
  - Kullanıcı metni her zaman `textContent` ile yazılır, asla `innerHTML` ile (XSS).
  - "Ekle" düğmesi istek sürerken kapalıdır (çift gönderim olmasın). İşaretleme PUT değil PATCH kullanır.
  - JavaScript pytest ile test edilmez. Arayüz değişiklikleri tarayıcıda denenerek doğrulanır.
- `requirements.txt`: Paketler `==` ile sabitlenmiştir. Yeni bir paket eklendiğinde bu dosya da güncellenir.
- `.venv/`, `__pycache__/`, `.claude/`, `todos.db`, `.coverage` ve `htmlcov/` Git'e eklenmez. `.venv` kopyalanmaz veya commit'lenmez, `requirements.txt` ile yeniden oluşturulur.

Bilinen sınırlamalar ve ertelenen konular:
- **Şema değişikliği:** `CREATE TABLE IF NOT EXISTS` var olan tabloyu güncellemez. Tablo tanımı değişirse geliştirme ortamındaki `todos.db` silinmeli. Migration aracı yok.
- **Eşzamanlılık:** Aşama 2'deki "bul, sonra listeden çıkar" yarışı SQLite'a geçişle ortadan kalktı. id'yi SQLite üretiyor, UPDATE ve DELETE tek ifade. Arayüzde işaretleme için PUT yerine PATCH kullanıldığı için, başka bir sekmede değiştirilen başlık artık ezilmiyor. Ama PUT ile iki sekme aynı anda başlığı değiştirirse son yazan kazanır (sürüm/ETag kontrolü yok).
- **Gevşek tip dönüşümü:** `completed` Pydantic'in varsayılan (lax) modunda olduğu için `"true"`, `"false"`, `1`, `0` gibi değerleri de bool'a çevirir. Sadece JSON `true`/`false` istenirse `StrictBool` kullanılabilir. Bilerek bırakıldı.
- **Dolaylı bağımlılıklar sabit değil:** `requirements.txt` sadece doğrudan kurulan paketleri `==` ile sabitler. Onların bağımlılıkları (`pydantic`, `starlette`, `coverage` gibi) sabit değil, temiz bir kurulumda o günün en yeni uyumlu sürümleri gelir. Tam tekrarlanabilirlik gerekirse `pip freeze` ya da `pip-tools`/`uv` gibi bir kilit dosyası kullanılabilir. Küçük bir öğrenme projesi olduğu için bilerek bırakıldı.
- **Görünmez karakterler:** `strip_whitespace` sadece boşlukları kırpar. Sıfır genişlikte boşluk (`​`) gibi görünmez karakterlerden oluşan ya da ortasında satır sonu olan başlıklar kabul edilir. Bilerek bırakıldı.

## Git

Uzak repo (`origin`): https://github.com/tolgadydev/To-Do-API, dal: `main`. Tamamlanan her aşama ayrı bir commit olarak kaydedilir.
