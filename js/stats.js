/* ═══════════ 西域经纬 · 西行计量（凡数字出自 tools/build_stats.py） ═══════════
   P0 面板展示 stats.js 注入的 XYJSTATS；P1 扩展四述分布与寺塔频次。 */

const XJSTATS = (() => {
  function open() {
    const s = window.XYJSTATS || XYJ.meta;      // stats.js 未载时退化 meta
    XJAPP.setMode("stats");
    document.getElementById("vname").textContent = "西行计量";
    document.getElementById("vseal").textContent = "量";
    document.getElementById("pmeta").innerHTML = `<span>凡数字出自脚本</span>`;
    const body = document.getElementById("pbody");
    body.className = "";
    body.innerHTML = `
<div class="sect"><h3>全书</h3><p class="kv">
· 十二卷 · <b>${XYJ.meta.countries}</b> 国条目（四库本卷首名册 139 条，摩揭陀分卷八上/卷九下）<br>
· 净文 <b>${XYJ.meta.chars.toLocaleString()}</b> 字 · 双行小字音义注 <b>${XYJ.meta.notes}</b> 条<br>
· 路线锚点 <b>${XYJ.meta.anchors}</b>（国 ${XYJ.meta.countries} + 地标 ${XYJ.meta.anchors - XYJ.meta.countries}）</p></div>
<div class="sect"><h3>里程</h3><p class="kv">
· 文中「方位·行·里数」过渡句可解析 <b>${XYJ.meta.legsParsed}</b> 段<br>
· 合计 <b>${XYJ.meta.liParsed.toLocaleString()}</b> 里 ≈ <b>${XYJ.meta.liKm.toLocaleString()}</b> km（唐里取 ${XYJ.meta.li2km} km/里）<br>
· 跳段（直线 &gt;600km，虚线不计里程）<b>${XYJ.meta.jumps}</b> 处</p></div>
<div class="sect"><h3>今地考订</h3><p class="kv">
· 全部坐标 src=derived（季羡林《校注》通行定位 + 地文学常识整编）<br>
· 置信 确 <b>${XYJ.meta.confQu}</b> / 推 <b>${XYJ.meta.confTui}</b><br>
· 跳段多在传闻国链（僧伽罗海国、波剌斯波斯等），如实标虚线</p></div>
${window.XYJSTATS && s.four ? `
<div class="sect"><h3>四述分布</h3><p class="kv">
· 疆里（尺寸/城郭）<b>${s.four.dim}</b> 字 · 风俗 <b>${s.four.custom}</b> 字 ·
佛教 <b>${s.four.buddhist}</b> 字 · 物产 <b>${s.four.product}</b> 字（关键词条目句归类）</p></div>` : ""}
${window.XYJSTATS && s.temple ? `
<div class="sect"><h3>释门名物</h3><p class="kv">
· 伽蓝 <b>${s.temple.qielan}</b> 见 · 窣堵波 <b>${s.temple.stupa}</b> 见 ·
僧徒 <b>${s.temple.sengtu}</b> 见 · 天祠 <b>${s.temple.tiansi}</b> 见（全文计数）</p></div>` : ""}`;
    document.getElementById("panel").classList.add("open");
    location.hash = "#m=stats";
  }

  return { open };
})();
window.XJSTATS = XJSTATS;
