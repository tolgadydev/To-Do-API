TestClient, API'ni gerçek bir sunucu başlatmadan test etmeni sağlayan sahte bir HTTP istemcisi. Bir tarayıcı veya curl gibi istek gönderir, ama istekler ağa hiç çıkmaz.

Normalde bir istek nasıl gider?
Tarayıcı ──(ağ, port 8000)──► Uvicorn ──► FastAPI app ──► list_todos()

TestClient ile
TestClient ──(doğrudan, bellekte)──► FastAPI app ──► list_todos()

TestClient ağı ve Uvicorn'u atlar, isteği doğrudan app nesnesine verir. Ama istek yine FastAPI'nin içinden tam olarak geçer: URL eşleştirme, veri doğrulama, JSON'a çevirme, durum kodları... Hepsi gerçekte olduğu gibi çalışır. Yani sahte olan sadece "ağ" kısmı, senin kodun gerçekten çalışıyor.

Özetle: TestClient = gerçek sunucu açmadan, API'ne gerçek gibi HTTP istekleri gönderen hızlı bir test aracı.