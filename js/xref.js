/* ═══════════ 西域经纬 · 站际互查桥（宋云西行 × 霞客文体） ═══════════
   a) 伽蓝宋云桥（主桥）：玄奘路线 × 宋云路线 同域国对照 + 双行记对读
      深链 ../LYGL/#m=west（实读 LYGL app.js 验证）
   b) 霞客文体桥：行记对读 4 组（国别体 × 日记体）
      深链 ../XXK/#trip=tXX&d=0（实读 XXK app.js 验证） */

const XJXREF = (() => {
  function openQG() {
    const X = window.XYJ_QG;
    if (!X) return;
    XJAPP.setMode("qg");
    document.getElementById("vname").textContent = "宋云互查";
    document.getElementById("vseal").textContent = "桥";
    document.getElementById("pmeta").innerHTML =
      `<span>${X.meta.syStops} 站 × ${X.meta.pairs} 配对</span><span>${X.meta.gap}</span>`;
    const body = document.getElementById("pbody");
    body.className = "";
    let html = `<div class="sect"><h3>两条西行路</h3><p class="kv">
      · <b>宋云</b>：${X.meta.sy}<br>· <b>玄奘</b>：${X.meta.xz}<br>
      · 相距约 110 年，同经西域—吐火罗—犍陀罗：葱岭两侧的佛国记忆，两条行记互为印证</p></div>`;
    html += `<div class="sect"><h3>同域对照（${X.pairs.length}）</h3><p class="kv">` +
      X.pairs.map(p =>
        `<span class="pl" data-g="${p.xz.name}">${p.xz.name}</span>）` +
        `${p.sy.name}${p.concept ? "〔概念对〕" : ""}` +
        `<span class="small"> ${p.dist != null ? p.dist + "km" : ""}` +
        `${p.note ? " · " + p.note : ""}</span>`).join("<br>") +
      `</p><p class="small">宋云未配 ${X.unmatched.length} 站（${X.unmatched.map(u => u.name).join("·")}）
      ——吐谷浑道（青海道）与玄奘伊吾道本不同路，如实不配。</p></div>`;
    html += `<div class="sect"><h3>双行记对读（人选题）</h3>` +
      X.examples.map(e => `
        <p class="quote"><b>${e.title}</b><br>
        宋云·${e.sy.name}：「${e.sy.quote}」<br>
        玄奘·${e.xz.name}：「${e.xz.quote}」</p>
        <p class="kv small"><a href="${e.xz.href}">本站循行 ↗</a> ·
        <a href="${e.sy.href}">伽蓝经纬 · 宋云西行 ↗</a></p>`).join("") +
      `</div>`;
    html += `<div class="sect"><h3>方法</h3><p class="kv small">
      对照 = 坐标 haversine &lt;150km 自动配对 + 概念对手工注记；
      引文两边皆脚本截取验真（tools/build_xref_qg.py，LYGL 只读零写入）。</p></div>`;
    body.innerHTML = html;
    body.querySelectorAll(".pl").forEach(el =>
      el.addEventListener("click", () => {
        const a = XYJ.seq.find(x => x.name === el.dataset.g);
        if (a) XJAPP.openAnchor(a, false);
      }));
    document.getElementById("panel").classList.add("open");
    location.hash = "#m=qg";
  }

  function openXK() {
    const X = window.XYJ_XK;
    if (!X) return;
    XJAPP.setMode("xk");
    document.getElementById("vname").textContent = "霞客对读";
    document.getElementById("vseal").textContent = "文";
    document.getElementById("pmeta").innerHTML =
      `<span>${X.meta.pairs} 组母题对读</span>`;
    const body = document.getElementById("pbody");
    body.className = "";
    body.innerHTML = `
<div class="sect"><h3>行记文体桥</h3><p class="kv">
· <b>${X.meta.xz}</b><br>· <b>${X.meta.xk}</b><br>
· 同一母题，两种笔法：玄奘以国为纲（疆里—风俗—伽蓝—物产四述），
霞客以日为纲（程途—地貌—食宿琐细）——中国行记传统的两极。</p></div>
<div class="sect"><h3>对读</h3>` +
      X.pairs.map(p => `
  <p class="quote"><b>${p.title}</b> <span class="small">${p.xk.piece}</span><br>
  玄奘：「${p.xz.quote}」<br>霞客：「${p.xk.quote}」</p>
  <p class="kv small"><a href="${p.xk.href}">霞客经纬 · ${p.xk.piece} ↗</a></p>`).join("") +
      `</div>
<div class="sect"><h3>方法</h3><p class="kv small">
母题引文两边语料脚本检索截取（tools/build_xref_xk.py，XXK 只读零写入）；
深链语法实读 XXK app.js（#trip=tXX&d=N）。</p></div>`;
    document.getElementById("panel").classList.add("open");
    location.hash = "#m=xk";
  }

  return { openQG, openXK };
})();
window.XJXREF = XJXREF;
