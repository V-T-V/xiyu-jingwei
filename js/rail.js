/* ═══════════ 西域经纬 · 卷国纲目（左栏） ═══════════ */

const XJRAIL = (() => {
  function build() {
    const el = document.getElementById("raillist");
    el.innerHTML = "";
    const byVol = {};
    XYJ.seq.forEach(a => {
      (byVol[a.vol] = byVol[a.vol] || []).push(a);
    });
    for (let v = 1; v <= 12; v++) {
      const items = byVol[v] || [];
      const sec = document.createElement("div");
      sec.className = "volsec";
      const h = document.createElement("div");
      h.className = "volhead";
      h.textContent = `卷${"一二三四五六七八九十"[v - 1] || v}${v >= 12 ? "·归程" : v === 1 ? "·西域" : v >= 2 && v <= 7 ? "·印度" : ""}`;
      sec.appendChild(h);
      items.forEach(a => {
        const it = document.createElement("div");
        it.className = "ritem" + (a.kind !== "国" ? " land" : "");
        it.dataset.g = a.name;
        const li = a.li ? `<i>${a.legs && a.legs[0] && a.legs[0].dir ? a.legs[0].dir + "行" : ""}${a.li}里</i>` : "";
        it.innerHTML = `<span>${a.name.replace("国", "")}</span>${li}`;
        it.addEventListener("click", () => XJAPP.openAnchor(a, false));
        sec.appendChild(it);
      });
      el.appendChild(sec);
    }
  }

  function highlight(name) {
    document.querySelectorAll("#raillist .ritem").forEach(el =>
      el.classList.toggle("on", el.dataset.g === name));
    const on = document.querySelector('#raillist .ritem.on');
    if (on) on.scrollIntoView({ block: "nearest" });
  }

  return { build, highlight };
})();
window.XJRAIL = XJRAIL;
