/* ═══════════ 西域经纬 · 舆图（玄奘路线渲染器） ═══════════
   148 锚点（138 国 + 10 地标）· 方位里数边 · 去程/归程双色
   跳段虚线 · 悬停边卡（方位+里数）· 点击国卡 · 阅读锚朱点高亮 */

const XJMAP = (() => {
  let map, tileLayer = null, tileMode = "physical", tileErrs = 0;
  const lineLayer = L.layerGroup();
  const dotLayer = L.layerGroup();
  const curLayer = L.layerGroup();
  let curName = null;
  let onSelect = null;
  let onDotClick = null;

  function init() {
    map = L.map("map", {
      attributionControl: false, zoomControl: true,
      center: [33, 74], zoom: 4,
      maxBounds: XYJ_CONF.bounds, maxBoundsViscosity: .55,
      worldCopyJump: false,
    });
    setBasemap("physical");
    lineLayer.addTo(map);
    dotLayer.addTo(map);
    curLayer.addTo(map);
  }

  function setBasemap(mode) {
    if (tileLayer) map.removeLayer(tileLayer);
    tileMode = mode; tileErrs = 0;
    const conf = BASEMAPS[mode];
    tileLayer = L.tileLayer(conf.url, {
      maxZoom: conf.maxZoom, maxNativeZoom: conf.maxNative,
    }).addTo(map);
    tileLayer.on("tileerror", () => {
      if (++tileErrs > 6 && tileMode !== "physical") setBasemap("physical");
    });
  }

  function dirLabel(legs) {
    if (!legs || !legs.length) return "";
    const d = legs[0].dir || legs.map(l => l.dir).find(x => x) || "";
    return d ? d + "行" : "";
  }

  /* ── 折线：按 seg 分色；跳段断线 ─────────────────── */
  function render() {
    lineLayer.clearLayers(); dotLayer.clearLayers();
    const pts = XYJ.seq.filter(a => a.pos);
    for (const [color, seg] of [[SEG_COLOR[1], 1], [SEG_COLOR[2], 2]]) {
      let run = [];
      let prev = null;
      for (const a of pts) {
        if (a.seg !== seg) continue;
        if (prev && !a.jump) run.push(a.pos);
        else {
          if (run.length > 1) drawRun(run, color, seg, prev);
          run = [a.pos];
        }
        prev = a;
      }
      if (run.length > 1) drawRun(run, color, seg, prev);
    }
    /* 锚点：国=大点，城/程/迹=小点；确=实心 推=描边 */
    pts.forEach(a => {
      const big = a.kind === "国";
      const dot = L.circleMarker(a.pos, {
        radius: big ? 4.6 : 3.2,
        color: a.conf === "确" ? "#5a4a35" : "#a08a6a",
        weight: 1.4,
        fillColor: a.name === curName ? "#b23a2e" : (big ? "#e8dcc0" : "#c9ba9c"),
        fillOpacity: a.conf === "确" ? .95 : .55,
      });
      const li = a.li ? `${dirLabel(a.legs)}${a.li}里 · ` : "";
      dot.bindTooltip(
        `${a.name}<br><span style="opacity:.8">${li}${a.today || ""}${a.conf === "推" ? "（推）" : ""}</span>`,
        { direction: "top", opacity: .95, className: "ftip" });
      dot.on("click", () => onDotClick && onDotClick(a));
      dot.addTo(dotLayer);
    });
  }

  function drawRun(run, color, seg, lastAnchor) {
    const line = L.polyline(run, {
      className: "routeline", smoothFactor: .5,
      color, weight: 3.2, opacity: .8,
    });
    const nm = SEG_NAME[seg];
    line.bindTooltip(`${nm} · ${run.length} 锚`, { direction: "top", opacity: .9 });
    line.on("click", () => onSelect && onSelect(seg));
    line.addTo(lineLayer);
  }

  /* ── 选中：飞至 + 高亮 ─────────────────────────── */
  function select(a, opt = {}) {
    curName = a ? a.name : null;
    render();
    if (!a) return;
    curLayer.clearLayers();
    L.circleMarker(a.pos, {
      radius: 8.5, color: "#b23a2e", weight: 3,
      fillColor: "#b23a2e", fillOpacity: .3,
    }).addTo(curLayer);
    if (opt.fly !== false && map.getSize().x > 0) {
      map.stop();
      map.flyTo(a.pos, Math.max(map.getZoom(), 6), { duration: 1.0 });
    }
  }

  /* 阅读锚朱点（循行而读联动） */
  function mark(a, fly = true) {
    select(a, { fly: false });
    if (a && fly && map.getSize().x > 0) {
      map.stop();
      map.flyTo(a.pos, Math.max(map.getZoom(), 6), { duration: .9 });
    }
  }

  function fitAll() {
    const pts = XYJ.seq.filter(a => a.pos).map(a => a.pos);
    if (pts.length) map.fitBounds(L.latLngBounds(pts).pad(.12), { animate: false });
  }

  return {
    init, render, select, mark, fitAll, setBasemap,
    get map() { return map; },
    set onSelect(fn) { onSelect = fn; },
    set onDotClick(fn) { onDotClick = fn; },
    get selected() { return curName; },
  };
})();
window.XJMAP = XJMAP;
