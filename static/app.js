// app.js — Arayüzün davranışı
//
// Bu dosya tarayıcıda çalışır. API'ye fetch ile istek atar ve gelen
// yanıta göre sayfayı günceller. /docs sayfasında elle yaptığın her şeyi
// (GET, POST, PUT, DELETE) burada kod yapıyor.
//
// Genel strateji: Her değişiklikten (ekleme, işaretleme, silme) sonra
// listeyi sunucudan baştan çekiyoruz. Böylece ekranda görünen her zaman
// veritabanındakiyle aynı olur. "Doğru bilgi sunucuda" ilkesi.

// --- Sayfadaki öğeleri id'leriyle bul (index.html'deki id'ler) ---
const form = document.getElementById("gorev-formu");
const baslikKutusu = document.getElementById("baslik-kutusu");
const ekleDugmesi = form.querySelector("button[type=submit]");
const liste = document.getElementById("gorev-listesi");
const hataKutusu = document.getElementById("hata-mesaji");
const sayac = document.getElementById("sayac");
const bosListe = document.getElementById("bos-liste");

// --- 422 hatalarını Türkçe mesajlara çevirme ---
// Aşama 4'te gördüğümüz gibi 422 gövdesindeki "type" alanı sabit bir kod.
// İngilizce "msg"ye değil, bu koda bakıyoruz.
const HATA_MESAJLARI = {
  string_too_short: "Başlık boş olamaz.",
  string_too_long: "Başlık en fazla 200 karakter olabilir.",
  missing: "Başlık gerekli.",
};

// API'den başarısız bir yanıt gelince fırlattığımız hata türü.
// Normal bir Error'dan tek farkı, HTTP durum kodunu da taşıması.
class ApiHatasi extends Error {
  constructor(mesaj, durum) {
    super(mesaj);
    this.durum = durum;
  }
}

// Başarısız bir yanıtı kullanıcının anlayacağı bir mesaja çevirir.
async function hataMesajiUret(yanit) {
  if (yanit.status === 404) {
    return "Bu görev artık yok. Başka bir yerden silinmiş olabilir.";
  }
  if (yanit.status === 422) {
    const govde = await yanit.json();
    // detail bir liste, ilk hatayı gösteriyoruz.
    const ilkHata = govde.detail[0];
    // ?? : "soldaki değer yoksa (undefined) sağdakini kullan."
    return HATA_MESAJLARI[ilkHata.type] ?? "Gönderilen bilgi geçersiz.";
  }
  return `Beklenmeyen bir hata oluştu (${yanit.status}).`;
}

// --- API'ye istek atan tek yardımcı fonksiyon ---
// Bütün istekler buradan geçiyor: JSON'a çevirme, başlıklar ve hata
// kontrolü tek bir yerde.
//
// async/await: fetch sonucu hemen gelmez, ağdan beklenir. "await",
// "yanıt gelene kadar bekle, sonra devam et" demek. Beklerken sayfa
// donmaz, tarayıcı başka işlere devam eder.
async function istek(metod, adres, govde) {
  const ayarlar = { method: metod, headers: {} };
  if (govde !== undefined) {
    // Sunucuya "gövdede JSON var" diyoruz. Bu başlık olmazsa FastAPI
    // gövdeyi JSON olarak okumaz ve 422 döner.
    ayarlar.headers["Content-Type"] = "application/json";
    // JSON.stringify: JavaScript nesnesini JSON metnine çevirir.
    ayarlar.body = JSON.stringify(govde);
  }

  const yanit = await fetch(adres, ayarlar);

  // ok: durum kodu 200-299 arasındaysa true. 404 veya 422 gibi kodlarda
  // fetch hata FIRLATMAZ, bunu bizim kontrol etmemiz gerekir.
  if (!yanit.ok) {
    throw new ApiHatasi(await hataMesajiUret(yanit), yanit.status);
  }
  // 204 No Content: gövde yok, okumaya çalışırsak hata alırız.
  return yanit.status === 204 ? null : yanit.json();
}

// --- Hata gösterme ---
function hatayiGoster(mesaj) {
  // textContent boşken (""), style.css'teki :empty kuralı kutuyu gizler.
  hataKutusu.textContent = mesaj;
}

// Bir işi çalıştırır, hata olursa kullanıcıya gösterir.
// Her düğme ve form bu sarmalayıcıyı kullanıyor, böylece hata yakalama
// kodunu her yerde tekrar yazmıyoruz.
// hataOlursa (isteğe bağlı): iş başarısız olursa ekranı eski haline
// döndürmek için çağrılır. Örneğin işaretlenen bir kutucuğu geri almak.
async function guvenleCalistir(is, hataOlursa) {
  hatayiGoster("");
  try {
    await is();
  } catch (hata) {
    if (hataOlursa) hataOlursa();
    if (hata instanceof ApiHatasi) {
      hatayiGoster(hata.message);
      // 404: ekrandaki liste eskimiş demektir, sunucudan tazele.
      // Tazeleme de başarısız olabilir (sunucu tam o an kapandıysa).
      // O durumda gösterdiğimiz hata mesajı zaten yeterli, sessizce geç.
      if (hata.durum === 404) await listeyiYenile().catch(() => {});
    } else {
      // fetch'in kendisi patladı: sunucu kapalı ya da ağ yok.
      hatayiGoster("Sunucuya ulaşılamadı. Sunucu çalışıyor mu?");
    }
  }
}

// --- Listeyi çizme ---

// Tek bir görevi bir <li> öğesine çevirir. Yapı style.css'teki yorumla aynı.
function goreviCiz(gorev) {
  const satir = document.createElement("li");
  satir.className = gorev.completed ? "gorev tamam" : "gorev";

  const kutucuk = document.createElement("input");
  kutucuk.type = "checkbox";
  kutucuk.checked = gorev.completed;
  kutucuk.setAttribute("aria-label", "Tamamlandı");
  kutucuk.addEventListener("change", () =>
    guvenleCalistir(
      () => tamamlandiDegistir(gorev.id, kutucuk.checked),
      // Tarayıcı kutucuğu tıklanır tıklanmaz işaretler, istek ondan sonra
      // gider. İstek başarısız olursa kutucuğu sunucudaki haline geri al,
      // yoksa ekran sunucuyla çelişir.
      () => { kutucuk.checked = gorev.completed; }
    )
  );

  const baslik = document.createElement("span");
  baslik.className = "gorev-baslik";
  // textContent: metni DÜZ METİN olarak koyar. innerHTML kullansaydık,
  // başlığı "<img src=x onerror=...>" olan bir görev tarayıcıda kod
  // çalıştırabilirdi (XSS saldırısı). SQL injection'ın tarayıcıdaki kardeşi.
  baslik.textContent = gorev.title;

  const silDugmesi = document.createElement("button");
  silDugmesi.className = "sil";
  silDugmesi.textContent = "×";
  silDugmesi.setAttribute("aria-label", `"${gorev.title}" görevini sil`);
  silDugmesi.addEventListener("click", () =>
    guvenleCalistir(() => goreviSil(gorev.id))
  );

  satir.append(kutucuk, baslik, silDugmesi);
  return satir;
}

function listeyiCiz(gorevler) {
  // replaceChildren: listenin eski içeriğini silip yenisini koyar.
  liste.replaceChildren(...gorevler.map(goreviCiz));

  const kalan = gorevler.filter((gorev) => !gorev.completed).length;
  if (gorevler.length === 0) {
    sayac.textContent = "";
  } else if (kalan === 0) {
    sayac.textContent = "Hepsi tamam 🎉";
  } else {
    sayac.textContent = `${kalan} görev kaldı`;
  }

  // Liste boşsa "Henüz görev yok" mesajını göster, değilse gizle.
  bosListe.classList.toggle("gizli", gorevler.length > 0);
}

// --- API işlemleri (CRUD) ---

// R: GET /todos
async function listeyiYenile() {
  const gorevler = await istek("GET", "/todos");
  listeyiCiz(gorevler);
}

// C: POST /todos
async function goreviEkle(baslik) {
  // Başlığı burada kırpmıyor ya da kontrol etmiyoruz: kurallar sunucuda
  // (models.py). Boş başlık gönderilirse sunucu 422 döner ve
  // hataMesajiUret onu "Başlık boş olamaz." mesajına çevirir.
  await istek("POST", "/todos", { title: baslik });
  baslikKutusu.value = "";
  await listeyiYenile();
}

// U: PATCH /todos/{id}
async function tamamlandiDegistir(id, tamamlandi) {
  // PATCH "sadece gönderdiğimi değiştir" demek: başlığı göndermiyoruz.
  // PUT kullansaydık başlığı da göndermek zorunda kalırdık. Ekrandaki
  // başlık eskimişse (başka bir sekmede değiştirildiyse) onu ezerdik.
  await istek("PATCH", `/todos/${id}`, { completed: tamamlandi });
  await listeyiYenile();
}

// D: DELETE /todos/{id}
async function goreviSil(id) {
  await istek("DELETE", `/todos/${id}`);
  await listeyiYenile();
}

// --- Olayları bağla ve başla ---

form.addEventListener("submit", async (olay) => {
  // Formun varsayılan davranışını (sayfayı yeniden yüklemek) durdur.
  // Az önce yazdığın üç görevin kaybolmasının sebebi buydu.
  olay.preventDefault();

  // İstek sürerken düğmeyi kapat. Yoksa çift tıklama, kutu henüz
  // temizlenmeden ikinci bir POST gönderir ve aynı görev iki kez eklenir.
  if (ekleDugmesi.disabled) return;
  ekleDugmesi.disabled = true;
  try {
    await guvenleCalistir(() => goreviEkle(baslikKutusu.value));
  } finally {
    // finally: başarılı da olsa hata da olsa çalışır.
    ekleDugmesi.disabled = false;
  }
});

// Sayfa açılınca listeyi sunucudan çek.
guvenleCalistir(listeyiYenile);
