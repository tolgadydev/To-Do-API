# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Projenin amacı

Bu bir öğrenme projesi: FastAPI ile yazılan bir To-Do REST API'si. Kullanıcı REST mantığını, HTTP metodlarını ve veritabanı bağlantısını aşama aşama öğrenmek istiyor. Kullanıcıyla Türkçe konuşulur ve her adımda ne yapıldığı ve neden yapıldığı açıklanır. Koddaki yorumlar da Türkçedir.

Planlanan aşamalar (1. ve 2. aşama tamamlandı):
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
- **graphify:** Proje birden fazla dosyaya bölündüğünde (Aşama 3, SQLite ile) mimariyi ve dosyalar arası ilişkileri görmek için kullanılır. Tek dosyalı haldeyken pek anlam taşımaz.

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

- `main.py`: FastAPI `app` nesnesi ve tüm endpoint'ler (şimdilik tek dosya). Görevler bellekte `todos` listesinde, id'ler hiç azalmayan `next_id` sayacıyla üretilir. `find_todo` yardımcı fonksiyonu görevi bulur ya da 404 fırlatır, GET/PUT/DELETE bunu kullanır.
- `test_todos.py`: Autouse fixture her testten önce `todos` listesini ve `next_id` sayacını sıfırlar. Bellekte yeni bir durum eklenirse o da burada sıfırlanmalı.

Ertelenen konular:
- **Eşzamanlılık:** `next_id` okuma/artırma ve `find_todo` + `remove` kilitsiz. Python 3.13 (GIL açık) bu kodda bu adımlar arasında thread geçişi yapmadığı için yarış pratikte oluşmuyor. Bu deneyle doğrulandı. Ancak araya bir Python fonksiyon çağrısı eklenirse yarış ortaya çıkar. Aşama 3'te id üretimi ve silme SQLite'a geçince yeniden değerlendirilecek.
- **Aşama 4 için:** Boş başlık kabul ediliyor. PUT gövdesindeki bilinmeyen alanlar sessizce yok sayılıyor.
- `requirements.txt`: Paketler `==` ile sabitlenmiştir. Yeni bir paket eklendiğinde bu dosya da güncellenir.
- `.venv/`, `__pycache__/` ve `.claude/` Git'e eklenmez. `.venv` kopyalanmaz veya commit'lenmez, `requirements.txt` ile yeniden oluşturulur.

## Git

Uzak repo (`origin`): https://github.com/tolgadydev/To-Do-API, dal: `main`. Tamamlanan her aşama ayrı bir commit olarak kaydedilir.
