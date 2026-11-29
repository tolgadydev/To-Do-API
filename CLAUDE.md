# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Projenin amacı

Bu bir öğrenme projesi: FastAPI ile yazılan bir To-Do REST API'si. Kullanıcı REST mantığını, HTTP metodlarını ve veritabanı bağlantısını aşama aşama öğrenmek istiyor. Kullanıcıyla Türkçe konuşulur ve her adımda ne yapıldığı ve neden yapıldığı açıklanır. Koddaki yorumlar da Türkçedir.

Planlanan aşamalar (1. aşama tamamlandı):
1. Kurulum: venv ve FastAPI "merhaba" sunucusu (`main.py`)
2. REST/HTTP temelleri ve bellekteki bir liste üzerinde CRUD
3. Veriyi SQLite'a taşımak
4. Doğrulama ve hata yönetimi
5. Test etmek

Her aşama küçük tutulur ve bir sonrakine geçmeden önce açıklanır. Kullanıcı bir adımı kendisi yapmak istediğinde (örneğin venv kurulumu veya git komutları), komutları çalıştırmak yerine açıklamalı olarak verilir.

## Komutlar (Windows / PowerShell)

```powershell
python -m venv .venv                      # ortamı oluştur (bir kez)
.\.venv\Scripts\Activate.ps1              # aktifleştir (her yeni terminalde)
pip install -r requirements.txt           # sabitlenmiş paketleri kur
uvicorn main:app --reload                 # geliştirme sunucusu: http://127.0.0.1:8000
```

Endpoint'leri denemek için etkileşimli dokümantasyon: http://127.0.0.1:8000/docs

Ortamı aktifleştirmeden çalıştırmak için venv'in Python'u doğrudan çağrılır: `.\.venv\Scripts\python.exe -m uvicorn main:app --reload`

Henüz test veya linter yok.

## Yapı

- `main.py`: FastAPI `app` nesnesi ve tüm endpoint'ler (şimdilik tek dosya).
- `requirements.txt`: Paketler `==` ile sabitlenmiştir. Yeni bir paket eklendiğinde bu dosya da güncellenir.
- `.venv/`, `__pycache__/` ve `.claude/` Git'e eklenmez. `.venv` kopyalanmaz veya commit'lenmez, `requirements.txt` ile yeniden oluşturulur.

## Git

Uzak repo (`origin`): https://github.com/tolgadydev/To-Do-API, dal: `main`. Tamamlanan her aşama ayrı bir commit olarak kaydedilir.
