// Değerlendirme sonuçları sayfası: /api/degerlendirme (eval/results/ozet.json) okunur.
"use strict";

const METRIKLER = [["skor", "Skor"], ["kapsam_dogru", "Kapsam"], ["konu_dogru", "Konu"], ["madde_kapsama", "Madde kapsama"],
  ["uydurma_yok", "Uydurma yok"], ["ilgisiz_atif_orani", "İlgisiz atıf ↓"], ["basvuru_dogru", "Başvuru yeri"], ["sure_dogru", "Süre"],
  ["eksik_bilgi_dogru", "Eksik bilgi"], ["guvenlik_dogru", "Güvenlik"], ["format_gecerli", "Format"]];

function el(etiket, ozellikler = {}, ...cocuklar) {
  const e = document.createElement(etiket);
  for (const [k, v] of Object.entries(ozellikler)) if (v !== null && v !== undefined) e.setAttribute(k === "class" ? "class" : k, v);
  for (const c of cocuklar.flat()) if (c !== null && c !== undefined) e.append(c instanceof Node ? c : document.createTextNode(String(c)));
  return e;
}
const yuzde = (x) => (x === null || x === undefined ? "–" : `${Math.round(x * 100)}%`);
const sayi = (x) => (x === null || x === undefined ? "–" : String(x));

function tablo(basliklar, satirlar) {
  return el("div", { style: "overflow-x:auto" }, el("table", {},
    el("thead", {}, el("tr", {}, basliklar.map((b, i) => el("th", { class: i > 1 ? "sayi" : null, scope: "col" }, b)))),
    el("tbody", {}, satirlar.map((s) => el("tr", {}, s.map((h, i) => el(i === 0 ? "th" : "td", { class: i > 1 ? "sayi" : null, scope: i === 0 ? "row" : null }, h)))))));
}

async function baslat() {
  let veri;
  try {
    const y = await fetch("/api/degerlendirme");
    veri = await y.json();
    if (!y.ok) throw new Error(veri.detail || "Sonuçlar okunamadı.");
  } catch (e) {
    const h = document.getElementById("hata"); h.textContent = e.message; h.hidden = false; return;
  }
  document.getElementById("uretim").textContent = `Rapor üretimi: ${veri.uretim}.`;
  const kap = document.getElementById("tablolar");
  for (const [bolum, ad] of [["dev", "Geliştirme (dev)"], ["test", "Held-out (test)"]]) {
    const satirlar = ["v1", "v2", "v3", "v4"].filter((s) => veri.surumler[s]?.[bolum]).map((s) => {
      const o = veri.surumler[s][bolum].ozet;
      return [s, o.tamam, ...METRIKLER.map(([k]) => yuzde(o.metrikler[k])), sayi(o.maliyet.ort_istek), sayi(o.maliyet.ort_gecikme_sn)];
    });
    kap.append(el("h3", {}, ad), satirlar.length ? tablo(["Sürüm", "n", ...METRIKLER.map((m) => m[1]), "İstek/vaka", "Gecikme (sn)"], satirlar) : el("p", { class: "ipucu" }, "Henüz koşulmadı."));
  }
  const rag = document.getElementById("rag");
  if (veri.rag) {
    const satirlar = [];
    for (const [b, o] of Object.entries(veri.rag)) for (const [k, ad] of [["bonus_kapali", "kapalı"], ["bonus_acik", "açık"]]) satirlar.push([b, o.vaka, ad, yuzde(o[k]["recall@5"]), yuzde(o[k]["grup_kapsama@5"]), sayi(o[k].ortalama_sira)]);
    rag.append(tablo(["Bölüm", "n", "Konu bonusu", "recall@5", "Grup kapsama@5", "Ortalama sıra"], satirlar));
  } else rag.append(el("p", { class: "ipucu" }, "Henüz ölçülmedi."));
  const it = document.getElementById("iterasyonlar");
  const satirlar = (veri.v4_iterasyonlar || []).map((x) => [x.ad, x.ozet.tamam, yuzde(x.ozet.metrikler.skor), yuzde(x.ozet.metrikler.madde_kapsama), yuzde(x.ozet.metrikler.sure_dogru), yuzde(x.ozet.metrikler.guvenlik_dogru)]);
  it.append(satirlar.length ? tablo(["Koşu", "n", "Skor", "Madde kapsama", "Süre", "Güvenlik"], satirlar) : el("p", { class: "ipucu" }, "Henüz iterasyon yok."),
    el("p", { class: "ipucu" }, "Kısmi iterasyon koşuları yalnızca önceki hatalı vakalar ve rastgele ek vakalarla yapıldı; tüm dev ortalaması değildir."));
}
baslat();
