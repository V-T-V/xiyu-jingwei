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
      /* 缩放步进 0.25：整数级时全线取景只能落 4 级，路线（52.9–108.9°E）仅占画面四成（主会话亲验） */
      zoomSnap: 0.25, zoomDelta: 0.5,
      maxBounds: XYJ_CONF.bounds, maxBoundsViscosity: .55,
      worldCopyJump: false,
    });
    setBasemap("physical");
    lineLayer.addTo(map);
    dotLayer.addTo(map);
    curLayer.addTo(map);
    /* 用户尚未动图时，窗口尺寸变化重新取景；动过则尊重用户 */
    map.on("zoomstart movestart", () => { if (!fitting) userMoved = true; });
    map.on("resize", () => {
      if (userMoved || !map) return;
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(() => fitAll(), 160);
    });
  }

  let userMoved = false, fitting = false, resizeTimer = 0;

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

  /* ── 折线：逐边（相邻锚点一对一边），边标方位里数；跳段断线 ── */
  function render() {
    lineLayer.clearLayers(); dotLayer.clearLayers();
    const pts = XYJ.seq.filter(a => a.pos);
    let prev = null;
    for (const a of pts) {
      if (prev && !a.jump && prev.seg === a.seg) drawEdge(prev, a);
      prev = a;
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

  function drawEdge(p, a) {
    const line = L.polyline([p.pos, a.pos], {
      className: "routeline", smoothFactor: 0,
      color: SEG_COLOR[a.seg], weight: 3.2, opacity: .8,
    });
    /* 边标里程：本边即 a 的入程（方位·行·里数）；原文句全文见国卡 */
    const d = dirLabel(a.legs);
    const li = a.li
      ? `${d}${a.li}里 ≈ ${Math.round(a.li * XYJ.meta.li2km)}km`
      : "原文未记里数（连程）";
    line.bindTooltip(
      `${p.name} → ${a.name}<br><span style="opacity:.85">${li}</span>`,
      { direction: "top", opacity: .95, className: "ftip" });
    line.on("click", () => onDotClick && onDotClick(a));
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

  /* 界面遮挡区 → fitBounds 内边距：地图通栏 fixed，左栏/顶栏/底栏压在上面，取景须避开（按实际 DOM 量，不手填） */
  function uiInsets() {
    const edge = (sel, k) => {
      const e = document.querySelector(sel);
      return e ? Math.round(e.getBoundingClientRect()[k]) : 0;
    };
    const railRight = Math.min(Math.max(0, edge("#rail", "right")), window.innerWidth * .3);
    const top = Math.max(edge("#modes", "bottom"), edge("#searchwrap", "bottom"), 0);
    const fbarTop = edge("#fbar", "top");
    const bottom = fbarTop > 0 ? Math.max(0, window.innerHeight - fbarTop) : 0;   // 无底栏（断言页简化 DOM）即 0，否则底边距=整屏高、可用高度为负
    return { paddingTopLeft: [railRight + 24, top + 6], paddingBottomRight: [12, bottom + 6] };
  }

  /* 全线取景：148 锚点实界，避开界面遮挡区（原先整数级 + 无内边距：路线只占画面四成，长江西缘压在栏下）。
     纬向各留地理语境：北抵天山（约 44°N）、南含僧伽罗（约 6°N）——assert_route「全图边界覆盖天山—僧伽罗」即此意 */
  function fitAll() {
    const pts = XYJ.seq.filter(a => a.pos).map(a => a.pos);
    if (!pts.length || !map) return;
    const b = L.latLngBounds(pts), midLng = b.getCenter().lng;
    b.extend([44.2, midLng]);
    b.extend([6.4, midLng]);
    fitting = true;
    try {
      map.fitBounds(b, Object.assign({ animate: false }, uiInsets()));
    } finally {
      fitting = false;
    }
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
