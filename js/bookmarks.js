/* ═══════════ 西域经纬 · 书签（本机持久化，上限 30） ═══════════ */

const XJBM = (() => {
  const KEY = "xyjBookmarks";
  const CAP = 30;

  function load() {
    try { return JSON.parse(localStorage.getItem(KEY)) || []; }
    catch (e) { return []; }
  }

  function save(list) {
    try { localStorage.setItem(KEY, JSON.stringify(list)); } catch (e) {}
  }

  function toggle(vol, idx, meta) {
    let list = load();
    const i = list.findIndex(b => b.vol === vol && b.idx === idx);
    if (i >= 0) list.splice(i, 1);
    else {
      list.unshift({ vol, idx, ...meta, t: Date.now() });
      if (list.length > CAP) list.pop();
    }
    save(list);
    return i < 0;
  }

  function updateStar() {
    const b = document.getElementById("rbm");
    if (!b) return;
    const on = load().some(x => x.vol === XJREADER.vol && x.idx === XJREADER.idx);
    b.textContent = on ? "★ 已藏" : "☆ 收藏";
  }

  function updateBadge() {
    const el = document.getElementById("bmcount");
    if (el) el.textContent = load().length ? ` ${load().length}` : "";
  }

  function openPanel() {
    const list = load();
    document.getElementById("vname").textContent = "书签";
    document.getElementById("vseal").textContent = "藏";
    document.getElementById("pmeta").innerHTML = `<span>${list.length} / ${CAP}</span>`;
    const body = document.getElementById("pbody");
    body.className = "";
    body.innerHTML = list.length ? list.map((b, i) =>
      `<div class="bmrow" data-i="${i}"><b>${b.title}</b>` +
      `<span class="where">${b.where || ""}</span>` +
      `<button class="del" data-i="${i}">✕</button></div>`).join("")
      : `<p class="kv">暂无书签——循行而读中点「☆ 收藏」。</p>`;
    body.querySelectorAll(".bmrow").forEach(el => {
      const b = list[+el.dataset.i];
      el.addEventListener("click", ev => {
        if (ev.target.classList.contains("del")) {
          list.splice(+el.dataset.i, 1); save(list);
          updateBadge(); updateStar(); openPanel();
          return;
        }
        XJREADER.open(b.vol, b.idx);
      });
    });
    document.getElementById("panel").classList.add("open");
    location.hash = "#m=bm";
  }

  return { toggle, updateStar, updateBadge, openPanel };
})();
window.XJBM = XJBM;
