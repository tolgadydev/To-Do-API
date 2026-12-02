# test_arayuz.py — Sunucunun arayüz dosyalarını sunması
#
# Arayüzün kendisi (düğmeler, liste) tarayıcıda çalışan JavaScript, onu
# pytest ile test etmiyoruz. Burada test ettiğimiz şey sunucunun sözü:
# ana sayfada arayüzü, /static/ altında da onun dosyalarını sunması.
#
# client conftest.py'den geliyor.


def test_ana_sayfa_html_arayuzu_doner(client):
    response = client.get("/")

    assert response.status_code == 200
    # Content-Type: yanıtın türünü söyleyen başlık (header).
    # Tarayıcı bunu "text/html" görünce gövdeyi bir sayfa olarak çizer.
    # "application/json" görseydi JSON metni olarak gösterirdi.
    assert response.headers["content-type"].startswith("text/html")


def test_arayuzun_javascript_dosyasi_sunulur(client):
    response = client.get("/static/app.js")

    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]
