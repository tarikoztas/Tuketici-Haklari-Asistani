// Tüketici Hakları Asistanı: arayüz mantığı (framework yok). Tüm içerik textContent ile basılır (XSS yok).
"use strict";

const ORNEKLER = [
  { ad: "Ayıplı mal", metin: "Mahalledeki elektronik mağazasından 2 ay önce aldığım elektrikli süpürgenin motoru durup duruyor. 4.200 TL ödedim, yenisiyle değiştirilmesini istiyorum." },
  { ad: "İnternetten iade", metin: "Bir e-ticaret sitesinden aldığım spor ayakkabı 6 gün önce elime ulaştı, numarası küçük geldi. Satıcı iade kabul etmiyor, ne yapabilirim? 1.350 TL ödedim." },
  { ad: "Garanti / servis", metin: "Garantili çamaşır makinem 35 iş günüdür yetkili serviste, hâlâ tamir edilmedi. Yerine başka makine de verilmedi. 14 ay önce 21.000 TL'ye almıştım." },
  { ad: "Ayıplı hizmet", metin: "Bir halı yıkama firmasına verdiğim halının rengi akmış olarak geri geldi. 5 gün önce teslim aldım, 900 TL ödedim. Firma sorumluluk kabul etmiyor." },
  { ad: "Nereye başvururum?", metin: "Satıcıyla anlaşamadım, 9.500 TL'lik bir tablet için resmi şikâyet yapmak istiyorum. Başvuruyu hangi kuruma yapmam gerekiyor?" },
  { ad: "Etiket-kasa farkı", metin: "Giyim mağazasında askıdaki etikette 349 TL yazan tişört için ödeme sırasında 429 TL istendi. Görevli sistemdeki fiyatın geçerli olduğunu söylüyor." },
  { ad: "Abonelik iptali", metin: "Taahhütsüz dijital dergi aboneliğimi iptal etmek istiyorum ama site iptal seçeneği göstermiyor, her ay kartımdan 149 TL çekiliyor." },
  { ad: "Haksız şart", metin: "Aldığım televizyonun faturasının arkasında 'satılan mal iade alınmaz, üretim hatalarında sorumluluk kabul edilmez' yazıyor. Bu madde geçerli mi?" },
  { ad: "Kapsam dışı", metin: "Bir tanıdığımdan elden kullanılmış bisiklet satın aldım, üç gün sonra vitesi bozuldu. Ödediğim parayı geri alabilir miyim?" },
];

const MERCI_ADI = { hakem_heyeti: "Tüketici hakem heyeti", tuketici_mahkemesi: "Tüketici mahkemesi (önce arabuluculuk)", belirsiz: "Belirlenemedi (tutar gerekli)", yok: "Tüketici mercileri görevli değil" };
const SURE_ADI = { cayma: "Cayma süresi", ispat_karinesi: "İspat karinesi (6 ay)", ayip_zamanasimi: "Ayıp zamanaşımı", hizmet_zamanasimi: "Hizmet zamanaşımı", garanti: "Garanti süresi", teslim: "Teslim süresi", abonelik_fesih: "Abonelik feshi", onarim: "Onarım süresi", diger: "Süre" };

const $ = (s) => document.querySelector(s);
let sonAnaliz = null;   // dilekçe için son başarılı analiz {sonuc, metin}

function el(etiket, ozellikler = {}, ...cocuklar) {
  const e = document.createElement(etiket);
  for (const [k, v] of Object.entries(ozellikler || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") e.className = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v === true ? "" : v);
  }
  for (const c of cocuklar.flat()) {
    if (c === null || c === undefined || c === false) continue;
    e.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return e;
}

async function api(yol, govde) {
  const ayar = govde ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(govde) } : {};
  let yanit;
  try { yanit = await fetch(yol, ayar); }
  catch { throw new Error("Sunucuya ulaşılamadı. Bağlantınızı kontrol edip tekrar deneyin."); }
  const veri = await yanit.json().catch(() => ({}));
  if (!yanit.ok) throw new Error(veri.detail || `Beklenmeyen bir hata oluştu (${yanit.status}).`);
  return veri;
}

function hataGoster(kutu, mesaj) { kutu.textContent = mesaj; kutu.hidden = !mesaj; }

// ------------------------------------------------------------------ madde penceresi
async function maddeAc(id) {
  const p = $("#madde-penceresi");
  $("#madde-baslik").textContent = id;
  $("#madde-kaynak").textContent = "Yükleniyor…";
  $("#madde-metin").textContent = "";
  $("#madde-link").hidden = true;
  p.showModal();
  try {
    const k = await api(`/api/madde/${encodeURIComponent(id)}`);
    $("#madde-baslik").textContent = `${k.id}: ${k.baslik}`;
    $("#madde-kaynak").textContent = `${k.kaynak}, madde ${k.madde_no}${k.fikra ? ", fıkra " + k.fikra : ""} · erişim ${k.erisim_tarihi}`;
    $("#madde-metin").textContent = k.metin;
    $("#madde-link").href = k.url; $("#madde-link").hidden = false;
  } catch (e) {
    $("#madde-kaynak").textContent = "Bu kimlik uygulamanın doğrulanmış bilgi tabanında yok. Model bu maddeyi kendi bilgisinden yazmış olabilir; resmi metinden kontrol edin.";
  }
}

function rozetler(idler) {
  return (idler || []).map((id) => el("button", { class: "rozet", type: "button", title: "Madde metnini aç", onclick: () => maddeAc(id) }, id));
}

// ------------------------------------------------------------------ sonuç kartları
function bolum(baslik, ...icerik) { return el("div", { class: "bolum" }, el("h3", {}, baslik), ...icerik); }

function sureKarti(s, araclar) {
  const arac = (araclar || []).find((a) => a.arac === s.arac_sonucu_ref);
  const rozet = s.doldu === true ? el("span", { class: "rozet kotu" }, "Doldu")
    : s.doldu === false ? el("span", { class: "rozet iyi" }, "Devam ediyor") : el("span", { class: "rozet dikkat" }, "Belirsiz");
  const ayrinti = arac && arac.bitis_tarihi
    ? el("div", { class: "ipucu" }, `Araç: ${arac.arac} · başlangıç ${arac.baslangic_tarihi} → bitiş ${arac.bitis_tarihi}` + (arac.doldu ? "" : ` · ${arac.kalan_gun} gün kaldı`))
    : el("div", { class: "ipucu" }, s.arac_sonucu_ref ? `Araç: ${s.arac_sonucu_ref}` : "Araçla hesaplanmadı (modelin kendi değerlendirmesi)");
  return el("div", { class: "sure" }, rozet, el("div", {}, el("strong", {}, SURE_ADI[s.tur] || s.tur), el("div", {}, s.sonuc_metni), ayrinti));
}

function izPaneli(iz) {
  const adimlar = el("table", {}, el("thead", {}, el("tr", {}, el("th", {}, "Adım"), el("th", {}, "Tür"), el("th", { class: "sayi" }, "Süre (sn)"), el("th", { class: "sayi" }, "İstek"), el("th", { class: "sayi" }, "Token (girdi/çıktı)"), el("th", {}, "Not"))),
    el("tbody", {}, (iz.adimlar || []).map((a) => el("tr", {}, el("td", {}, a.ad), el("td", {}, a.tur), el("td", { class: "sayi" }, a.sure_sn), el("td", { class: "sayi" }, a.istek), el("td", { class: "sayi" }, a.token ? `${a.token.girdi}/${a.token.cikti}` : ""),
      el("td", {}, [a.format_gecerli === false ? "şema hatası" : "", a.kapsam_ici === false ? "kapsam dışı → zincir durdu" : "", a.sorgu ? `sorgu: ${a.sorgu}` : "", a.turlar ? `${a.turlar} tur` : "", a.hatalar && a.hatalar.length ? `${a.hatalar.length} doğrulama hatası` : "", a.kabul !== undefined ? (a.kabul ? "düzeltme kabul" : "düzeltme reddedildi") : ""].filter(Boolean).join(" · "))))));
  const maddeler = (iz.getirilen_maddeler || []).length
    ? el("table", {}, el("thead", {}, el("tr", {}, el("th", {}, "Madde"), el("th", {}, "Başlık"), el("th", { class: "sayi" }, "Skor"), el("th", { class: "sayi" }, "Benzerlik"), el("th", { class: "sayi" }, "Konu bonusu"))),
      el("tbody", {}, iz.getirilen_maddeler.map((m) => el("tr", {}, el("td", {}, rozetler([m.id])), el("td", {}, m.baslik), el("td", { class: "sayi" }, m.skor), el("td", { class: "sayi" }, m.benzerlik), el("td", { class: "sayi" }, m.bonus)))))
    : el("p", { class: "ipucu" }, "Bu sürümde bilgi getirme (RAG) yok ya da zincir kapsam kapısında durdu.");
  const araclar = (iz.arac_cagrilari || []).length
    ? el("table", {}, el("thead", {}, el("tr", {}, el("th", {}, "Araç"), el("th", {}, "Argümanlar"), el("th", {}, "Sonuç"))),
      el("tbody", {}, iz.arac_cagrilari.map((a) => el("tr", {}, el("td", {}, el("code", {}, a.ad)), el("td", {}, el("code", {}, JSON.stringify(a.argumanlar))),
        el("td", {}, el("code", {}, JSON.stringify(Object.fromEntries(Object.entries(a.sonuc).filter(([k]) => !["arac", "bugun", "kaynak_idler", "sure"].includes(k))))))))))
    : el("p", { class: "ipucu" }, "Araç çağrısı yok.");
  const dogrulama = (iz.dogrulama_hatalari || []).length
    ? el("ul", { class: "liste" }, iz.dogrulama_hatalari.map((h) => el("li", {}, el("code", {}, h.tur), " ", h.mesaj)))
    : el("p", { class: "ipucu" }, "Doğrulama hatası yok.");
  return el("details", { class: "iz" }, el("summary", {}, "Arka planda ne oldu?"),
    el("p", { class: "ipucu" }, `Sürüm ${iz.surum} · model ${iz.model} · toplam ${iz.istek_sayisi} LLM isteği, ${iz.embed_istek} embedding isteği · ${iz.token.girdi}/${iz.token.cikti} token · ${iz.toplam_sure_sn} sn`),
    el("h4", {}, "Zincir adımları"), adimlar, el("h4", {}, "Getirilen maddeler"), maddeler,
    el("h4", {}, "Araç çağrıları (argüman → sonuç)"), araclar, el("h4", {}, "Kod doğrulaması"), dogrulama);
}

function sonucKarti(r, surum, metin) {
  const s = r.sonuc;
  const kart = el("section", { class: "kart", "aria-label": `${surum} sonucu` });
  const durum = s.reddedildi ? el("span", { class: "rozet kotu" }, "İstek reddedildi")
    : s.kapsam_ici === false ? el("span", { class: "rozet dikkat" }, "Kapsam dışı")
    : s.konu ? el("span", { class: "rozet" }, s.konu) : null;
  kart.append(el("div", { class: "surum-basligi" }, el("h2", {}, `Sonuç · ${surum}`), durum));

  if (s.tur === "serbest_metin") {
    kart.append(el("p", { class: "ipucu" }, "v1 serbest metin üretir (yapılandırılmış alan yok)."), el("div", { class: "serbest" }, s.metin));
  } else if (s.tur === "hatali") {
    kart.append(el("div", { class: "hata" }, "Model geçerli bir yapılandırılmış cevap üretemedi. Lütfen tekrar deneyin."));
  } else {
    kart.append(bolum("Olay özeti", el("p", {}, s.ozet)));
    if (s.reddedildi && s.red_nedeni) kart.append(el("div", { class: "hata" }, s.red_nedeni));
    if ((s.haklar || []).length) kart.append(bolum("Haklarınız", s.haklar.map((h) => el("div", { class: "hak" }, el("strong", {}, h.hak), el("div", {}, h.aciklama), el("div", {}, rozetler(h.dayanak_madde_idleri))))));
    if ((s.sure_degerlendirmesi || []).length) kart.append(bolum("Süreler", s.sure_degerlendirmesi.map((x) => sureKarti(x, s.arac_sonuclari))));
    const b = s.basvuru_yolu || {};
    kart.append(bolum("Nereye başvurulur?", el("div", { class: "merci" }, MERCI_ADI[b.merci] || b.merci), el("p", {}, b.aciklama), el("div", {}, rozetler(b.dayanak_madde_idleri))));
    if ((s.adimlar || []).length) kart.append(bolum("Adımlar", el("ol", { class: "liste" }, s.adimlar.map((a) => el("li", {}, a)))));
    if ((s.gerekli_belgeler || []).length) kart.append(bolum("Gerekli belgeler", el("ul", { class: "liste" }, s.gerekli_belgeler.map((a) => el("li", {}, a)))));
    if ((s.netlestirme_sorulari || []).length) {
      const cevap = el("textarea", { rows: 3, "aria-label": "Netleştirme sorularına cevabınız", placeholder: "Cevaplarınızı buraya yazın…" });
      kart.append(bolum("Netleştirme soruları", el("div", { class: "netlestirme" },
        el("ul", { class: "liste" }, s.netlestirme_sorulari.map((q) => el("li", {}, q))), cevap,
        el("button", { type: "button", onclick: () => { if (!cevap.value.trim()) return cevap.focus(); $("#metin").value = `${metin}\n\nEk bilgi: ${cevap.value.trim()}`; karakterGuncelle(); analizEt(); } }, "Yeniden analiz et"))));
    }
  }
  kart.append(bolum("Uyarılar", el("div", { class: "uyarilar" }, el("ul", { class: "liste" }, (s.uyarilar || []).map((u) => el("li", {}, u))))));
  kart.append(izPaneli(r.iz));
  return kart;
}

// ------------------------------------------------------------------ analiz
function karakterGuncelle() { $("#karakter").textContent = $("#metin").value.length; }

async function analizEt() {
  const metin = $("#metin").value.trim();
  hataGoster($("#hata"), "");
  if (!metin) { hataGoster($("#hata"), "Lütfen yaşadığınız sorunu birkaç cümleyle yazın."); $("#metin").focus(); return; }
  const surumler = [$("#surum").value];
  if ($("#karsilastir").checked) surumler.push($("#surum2").value);
  const dugme = $("#analiz-et");
  dugme.disabled = true; $("#yukleniyor").hidden = false;
  $("#sonuclar").replaceChildren(); $("#dilekce-bolumu").hidden = true; sonAnaliz = null;
  const bugun = $("#bugun").value || null;
  try {
    const sonuclar = await Promise.allSettled(surumler.map((s) => api("/api/analiz", { metin, surum: s, bugun })));
    const izgara = $("#sonuclar");
    izgara.classList.toggle("iki", surumler.length === 2);
    sonuclar.forEach((x, i) => {
      if (x.status === "fulfilled") {
        izgara.append(sonucKarti(x.value, surumler[i], metin));
        const s = x.value.sonuc;
        if (!sonAnaliz && s.tur === "cevap_paketi" && s.kapsam_ici !== false && !s.reddedildi && s.basvuru_yolu?.merci !== "tuketici_mahkemesi") sonAnaliz = { sonuc: s, metin };
      } else {
        izgara.append(el("section", { class: "kart" }, el("h2", {}, `Sonuç · ${surumler[i]}`), el("div", { class: "hata" }, x.reason.message)));
      }
    });
    if (sonAnaliz) { $("#dilekce-bolumu").hidden = false; $("#dilekce-sonuc").hidden = true; hataGoster($("#dilekce-hata"), ""); }
    izgara.querySelector("h2")?.setAttribute("tabindex", "-1");
    izgara.querySelector("h2")?.focus();
  } finally {
    dugme.disabled = false; $("#yukleniyor").hidden = true;
  }
}

// ------------------------------------------------------------------ dilekçe
function dilekceBas(metin) {
  const pre = $("#dilekce-metin");
  pre.replaceChildren();
  for (const parca of metin.split(/(\[[^\[\]]{2,40}\])/)) {
    pre.append(/^\[[^\[\]]{2,40}\]$/.test(parca) ? el("mark", {}, parca) : document.createTextNode(parca));
  }
}

async function dilekceOlustur(olay) {
  olay.preventDefault();
  if (!sonAnaliz) return;
  const form = new FormData($("#dilekce-formu"));
  const bilgiler = Object.fromEntries([...form.entries()].filter(([, v]) => String(v).trim()));
  const dugme = $("#dilekce-formu button");
  dugme.disabled = true; hataGoster($("#dilekce-hata"), "");
  try {
    const r = await api("/api/dilekce", { analiz: sonAnaliz.sonuc, kullanici_bilgileri: bilgiler, metin: sonAnaliz.metin });
    dilekceBas(r.taslak.metin);
    const eksik = r.taslak.eksik_alanlar || [];
    $("#dilekce-eksik").textContent = eksik.length ? `Doldurulacak alanlar: ${eksik.join(", ")}` : "Tüm alanlar dolu. Göndermeden önce metni dikkatle okuyun.";
    $("#dilekce-sonuc").hidden = false;
  } catch (e) { hataGoster($("#dilekce-hata"), e.message); }
  finally { dugme.disabled = false; }
}

// ------------------------------------------------------------------ başlangıç
async function baslat() {
  const kutu = $("#ornek-dugmeleri");
  ORNEKLER.forEach((o) => kutu.append(el("button", { type: "button", onclick: () => { $("#metin").value = o.metin; karakterGuncelle(); $("#metin").focus(); } }, o.ad)));
  $("#metin").addEventListener("input", karakterGuncelle);
  $("#metin").addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) analizEt(); });
  $("#analiz-et").addEventListener("click", analizEt);
  $("#karsilastir").addEventListener("change", (e) => { $("#surum2-kap").hidden = !e.target.checked; });
  $("#dilekce-formu").addEventListener("submit", dilekceOlustur);
  $("#kopyala").addEventListener("click", async () => {
    try { await navigator.clipboard.writeText($("#dilekce-metin").textContent); $("#kopyala").textContent = "Kopyalandı ✓"; }
    catch { $("#kopyala").textContent = "Kopyalanamadı"; }
    setTimeout(() => { $("#kopyala").textContent = "Kopyala"; }, 1800);
  });
  $("#indir").addEventListener("click", () => {
    const url = URL.createObjectURL(new Blob([$("#dilekce-metin").textContent], { type: "text/plain;charset=utf-8" }));
    el("a", { href: url, download: "hakem_heyeti_dilekce_taslagi.txt" }).click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
  $("#bugun").value = new Date().toISOString().slice(0, 10);
  try {
    const [saglik, surumler] = await Promise.all([api("/api/saglik"), api("/api/surumler")]);
    $("#model-adi").textContent = saglik.mock ? "sahte mod (MOCK_LLM=1)" : saglik.model;
    for (const sel of [$("#surum"), $("#surum2")]) {
      surumler.surumler.forEach((s) => sel.append(el("option", { value: s.ad, title: s.aciklama }, `${s.ad}: ${s.aciklama}`)));
    }
    $("#surum").value = surumler.varsayilan;
    $("#surum2").value = "v1";
  } catch (e) { hataGoster($("#hata"), e.message); return; }
  demoCalistir();
}

// Demo/ekran görüntüsü kısayolu: #ornek=3&surum=v4&ikinci=v1&iz=1 (yalnızca örnek numarası; kişisel veri taşımaz)
async function demoCalistir() {
  const p = new URLSearchParams(location.hash.slice(1));
  const n = Number(p.get("ornek"));
  if (!n || !ORNEKLER[n - 1]) return;
  $("#metin").value = ORNEKLER[n - 1].metin; karakterGuncelle();
  if (p.get("surum")) $("#surum").value = p.get("surum");
  if (p.get("ikinci")) { $("#karsilastir").checked = true; $("#surum2-kap").hidden = false; $("#surum2").value = p.get("ikinci"); }
  await analizEt();
  if (p.get("iz")) document.querySelectorAll("details.iz").forEach((d) => { d.open = true; });
  if (p.get("dilekce") && sonAnaliz) {
    $("#dilekce-formu [name=ad_soyad]").value = "Deneme Kişi";
    $("#dilekce-formu").requestSubmit();
  }
}

baslat();
