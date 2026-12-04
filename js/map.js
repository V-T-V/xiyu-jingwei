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
      flyFocus(a.pos, Math.max(map.getZoom(), 6), { duration: 1.0 });
    }
  }

  /* 阅读锚朱点（循行而读联动） */
  function mark(a, fly = true) {
    select(a, { fly: false });
    if (a && fly && map.getSize().x > 0) {
      map.stop();
      flyFocus(a.pos, Math.max(map.getZoom(), 6), { duration: .9 });
    }
  }

  /* 面板遮挡下的可视留白（旗舰站 viewInsets 同构——建站时未抄全，此前点目标一律按整窗居中：
     面板开着时目标挤在可视地图区右侧，离面板左缘只有百余像素）。
     open：true = 随后必开面板（本站点飞行无不如此——openAnchor 先 flyTo 后给 #panel 加 .open）。
     面板按布局盒量（offsetLeft / offsetTop），不受滑入动画进度影响。
     窄屏面板若在底部成抽屉（布局盒上缘落在容器下段）→ 让下；否则是右侧卷宗 → 让右。面板横跨整幅时无可让之位，不让。
     基础留白 l/t/r/b = 左栏余量 / 顶栏（页签+检索框实测底缘 85+6）/ 面板余量 / 底栏（实测高 44+6）。 */
  function viewInsets(open) {
    const sz = map.getSize(), ins = { l: 24, t: 91, r: 12, b: 50 };
    const rr = document.getElementById("rail"), pn = document.getElementById("panel");
    const tg = document.getElementById("railtoggle");
    /* 手机抽屉态（「纲目」按钮显示着）：本站取景都传 open:true——面板随后必开，抽屉随即收起、按钮隐去，左栏不必让位。
       不能量矩形：屏外的左栏宽度照旧 >0，滑动途中还量到半截 */
    if (tg && getComputedStyle(tg).display !== "none") { /* 不让 */ }
    else if (rr && rr.getBoundingClientRect().width > 0) ins.l = Math.max(ins.l, rr.getBoundingClientRect().right + 24);
    /* 显示与否看 getClientRects（display:none 即 0）——fixed 定位的元素 offsetParent 恒为 null，拿它判断会把面板整段跳过 */
    if (pn && pn.getClientRects().length && (open === true || pn.classList.contains("open"))){
      /* 抽屉还是卷宗看布局盒上缘：抽屉贴底（上缘落在容器下段），卷宗自顶栏下沿起。不能问计算样式 top 是否为 auto——
         定位元素的 top 解析值是用值（像素），抽屉也返回 "248px" */
      if (pn.offsetTop > sz.y * .25) ins.b = Math.max(ins.b, sz.y - pn.offsetTop + 12);
      else ins.r = Math.max(ins.r, sz.x - pn.offsetLeft + 12);
    }
    /* 留白不按比例收（旗舰的 .58/.6 收缩在这里反而不利）：窗口越窄，收剩的偏移越把目标推向面板边线、把取景挤到面板底下
       （梦华实测：1100 宽落点偏离带正中 47px；390 手机全屏卷宗下落点 x=95，正中应为 201）。只在面板横跨整幅（窄屏全屏卷宗，左右无可让之位）或竖跨整幅时不让——
       关掉面板后目标仍在正中 */
    if (ins.l + ins.r >= sz.x) ins.r = 12;
    if (ins.t + ins.b >= sz.y) ins.b = 50;
    return ins;
  }

  /* 点目标飞行：视心 = 目标 + (r−l)/2, (b−t)/2，目标即落在未被遮挡区的中心。
     按飞行收尾的那一级投影（旗舰 safeFlyTo 同口径）：动画态 flyTo 收尾不经 _limitZoom、不吸附缩放，传入级数原样生效；
     仅 animate:false / 无 3D 变换（flyTo 转交 setView、会吸附）才按吸附后的级别投影 */
  function flyFocus(pos, zoom, opts) {
    const i = viewInsets(true), any3d = L.Browser.any3d, snap = any3d ? map.options.zoomSnap : 1;
    const z = (any3d && !(opts && opts.animate === false)) || !snap ? zoom
      : Math.max(map.getMinZoom(), Math.min(map.getMaxZoom(), Math.round(zoom / snap) * snap));
    const p = map.project(pos, z);
    p.x += (i.r - i.l) / 2; p.y += (i.b - i.t) / 2;
    map.flyTo(map.unproject(p, z), zoom, opts);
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
