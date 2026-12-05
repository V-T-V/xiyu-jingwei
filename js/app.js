/* ═══════════ 西域经纬 · 应用装配（boot / 模式 / 深链 / PWA） ═══════════ */

const XJAPP = (() => {
  let mode = "map";
  const MODE_NOTE = {
    map: "百三十八国 · 万里取经路见于图",
    read: "循行而读 · 逐国展卷，图随文动",
    stats: "西行计量 · 国数 / 里程 / 四述",
    about: "关于 · 数据与方法",
  };

  function boot() {
    XJMAP.init();
    XJMAP.onDotClick = onAnchorClick;
    XJMAP.onSelect = () => {};
    XJMAP.render();
    XJMAP.fitAll();                    /* 入图即全线取景（此前只在底栏「全图」按钮里调，默认视图一直是建图写死的 center/zoom 4） */
    XJRAIL.build();
    XJSEARCH.init();
    XJREADER.onEntry = (v, i, a) => {
      XJMAP.mark(a, false);
      XJRAIL.highlight(a.name);
      document.getElementById("rprog").textContent =
        `卷${"一二三四五六七八九十"[v - 1] || v} · ${a.name}`;
      XJBM.updateStar();
    };
    bindUI();
    const bootOff = () => {
      document.getElementById("boot").classList.add("off");
      setTimeout(() => {
        const b = document.getElementById("boot");
        if (b) b.remove();
      }, 700);
    };
    document.querySelector("#boot .go").addEventListener("click", bootOff);
    if (location.search.includes("shot=")) setTimeout(bootOff, 60);  // 截图/断言直入
    document.getElementById("bookstat").textContent =
      `${XYJ.meta.countries} 国 · ${XYJ.meta.liKm.toLocaleString()} km`;
    applyHash();
    window.addEventListener("hashchange", applyHash);
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("sw.js").then(() => {
        const el = document.getElementById("swstate");
        el.style.display = ""; el.textContent = "离线就绪";
      }).catch(() => {});
    }
  }

  function bindUI() {
    document.querySelectorAll("#modes .mode").forEach(b =>
      b.addEventListener("click", () => act(b.dataset.mode)));
    document.getElementById("pclose").addEventListener("click", closePanel);
    document.getElementById("statslink").addEventListener("click", () => XJSTATS.open());
    document.getElementById("tdlink").addEventListener("click", () => {
      location.href = "3d.html?v=" + XYJ_CONF.version.slice(1);
    });
    document.getElementById("bmhome").addEventListener("click", () => XJBM.openPanel());
    document.getElementById("fitlink").addEventListener("click", () => {
      XJMAP.fitAll(); setMode("map");
    });
    document.getElementById("tilelink").addEventListener("click", () => {
      const next = document.body.dataset.tile === "img" ? "physical" : "imagery";
      document.body.dataset.tile = next === "imagery" ? "img" : "";
      XJMAP.setBasemap(next);
    });
    document.getElementById("rtts").addEventListener("click", () => XJREADER.ttsToggle());
    document.getElementById("rbm").addEventListener("click", () => {
      if (XJREADER.vol == null) return;
      const it = window.XYJ_READ[XJREADER.vol].items[XJREADER.idx];
      XJBM.toggle(XJREADER.vol, XJREADER.idx, {
        title: it.name, where: XYJ.seq.find(a => a.ei === it.ei)?.today || "",
      });
      XJBM.updateStar(); XJBM.updateBadge();
    });
    XJBM.updateBadge();
    const nightBtn = document.getElementById("nightlink");
    const nightApply = on => {
      document.body.classList.toggle("night", on);
      nightBtn.textContent = on ? "☀ 昼" : "☾ 夜读";
      try { localStorage.setItem("xyjNight", on ? "1" : ""); } catch (e) {}
    };
    nightBtn.addEventListener("click", () =>
      nightApply(!document.body.classList.contains("night")));
    try { if (localStorage.getItem("xyjNight")) nightApply(true); } catch (e) {}
    document.getElementById("rprev").addEventListener("click", () =>
      XJREADER.gotoIdx(XJREADER.idx - 1, true));
    document.getElementById("rnext").addEventListener("click", () =>
      XJREADER.gotoIdx(XJREADER.idx + 1, true));
    window.addEventListener("keydown", e => {
      if (e.key === "Escape") closePanel();
      if ((e.key === "ArrowDown" || e.key === "ArrowUp") && XJREADER.vol != null && e.altKey) {
        e.preventDefault();
        XJREADER.gotoIdx(XJREADER.idx + (e.key === "ArrowDown" ? 1 : -1), true);
      }
    });
    document.getElementById("panel").addEventListener("scroll",
      () => XJREADER.scrollHook());
    const searchEl = document.getElementById("search");
    let timer = null;
    searchEl.addEventListener("input", () => {
      clearTimeout(timer);
      timer = setTimeout(() => doSearch(searchEl.value.trim()), 220);
    });
    /* 循读栏让位：栏显示着时把高度记到 --rbh、给 body 加 .rb-on，面板底沿随之让开，栏贴在面板正下方（规则见样式表响应式段）。
       用 ResizeObserver 盯栏的盒子：显示 / 隐去、折行数变了都会触发，不必在各处开合栏的地方逐个补 */
    const rbEl = document.getElementById("readerbar");
    if (rbEl && typeof ResizeObserver === "function") {
      const rbSync = () => {
        const on = !rbEl.classList.contains("hidden") && rbEl.getBoundingClientRect().width > 0;
        document.body.classList.toggle("rb-on", on);
        document.documentElement.style.setProperty("--rbh", (on ? Math.round(rbEl.getBoundingClientRect().height) : 0) + "px");
      };
      new ResizeObserver(rbSync).observe(rbEl);
    }
    /* 手机：纲目抽屉开关（学旗舰站 app.js 的 #railtoggle）。再点、点抽屉外、选中条目（哈希变）都收起 */
    const rt = document.getElementById("railtoggle"), railEl = document.getElementById("rail");
    if (rt && railEl) {
      const railClose = () => document.body.classList.remove("rail-open");
      rt.addEventListener("click", e => { e.stopPropagation(); document.body.classList.toggle("rail-open"); });
      document.addEventListener("click", e => { if (!railEl.contains(e.target)) railClose(); });
      window.addEventListener("hashchange", railClose);
      /* 面板一开抽屉就收：本站各处各自给 #panel 加 .open，逐处补一句不如盯着它的类名（学旗舰站 panels.js 的收起） */
      new MutationObserver(railClose).observe(document.getElementById("panel"), { attributes: true, attributeFilter: ["class"] });
    }
  }

  function doSearch(q) {
    const box = document.getElementById("sresults");
    if (!q) { box.innerHTML = ""; box.classList.remove("open"); return; }
    XJSEARCH.search(q, hits => {
      if (!hits.length) {
        box.innerHTML = `<div class="sr none">未见于十二卷</div>`;
      } else {
        box.innerHTML = `<div class="sr cap">十二卷 · ${hits.length} 处</div>` +
          hits.slice(0, 40).map(h => {
            const ei = entryAt(h.vol, h.pos);
            return `<div class="sr" data-v="${h.vol}" data-i="${ei ? ei.ord : 0}">
              <b>${ei ? ei.name : "卷" + h.vol}</b><span class="ctx">${h.ctx}</span></div>`;
          }).join("");
        box.querySelectorAll(".sr[data-v]").forEach(el =>
          el.addEventListener("click", () => {
            const v = +el.dataset.v;
            const ord = +el.dataset.i;
            box.classList.remove("open");
            XJREADER.open(v, ord).then(() =>
              XJAPP.writeHash(`r=${v}.${ord}`));
          }));
      }
      box.classList.add("open");
    });
  }

  /* 卷内条目定位：检索命中位（卷净文坐标）→ 覆盖它的条目与卷内序 */
  function entryAt(vol, pos) {
    let best = null, ord = -1;
    XYJ.entries.forEach(e => {
      if (e.vol !== vol) return;
      ord++;
      if (e.head <= pos) best = e;
    });
    if (!best) return null;
    return { name: best.name, ord: XYJ.entries.filter(
      (e, i) => e.vol === vol && i <= XYJ.entries.indexOf(best)).length - 1 };
  }

  function setMode(m) {
    mode = m;
    document.querySelectorAll("#modes .mode").forEach(b =>
      b.classList.toggle("active", b.dataset.mode === m));
    document.getElementById("modelabel").textContent =
      document.querySelector(`#modes .mode[data-mode="${m}"]`).textContent;
    document.getElementById("modenote").textContent = MODE_NOTE[m] || "";
  }

  function act(m) {
    if (m === "stats") return XJSTATS.open();
    if (m === "qg") return XJXREF.openQG();
    if (m === "xk") return XJXREF.openXK();
    if (m === "about") return openAbout();
    setMode(m);
    if (m === "map") closePanel();
  }

  /* ── 国卡 ───────────────────────────────────────── */
  function onAnchorClick(a) {
    if (mode === "map") openAnchor(a, false);
    XJRAIL.highlight(a.name);
  }

  function openAnchor(a, read = false) {
    if (read) {
      const vol = a.vol;
      const ord = volOrder(a);
      XJREADER.open(vol, ord);
      return;
    }
    XJMAP.select(a, { fly: true });
    XJRAIL.highlight(a.name);
    showCard(a);
  }

  function volOrder(a) {
    /* 锚点条目在其卷阅读层内的序号（同卷此前条目数） */
    if (a.ei == null) return 0;
    let ord = 0;
    for (let i = 0; i < a.ei; i++) {
      if (XYJ.entries[i].vol === a.vol) ord++;
    }
    return ord;
  }

  function showCard(a) {
    setMode("map");
    document.getElementById("vname").textContent = a.name;
    document.getElementById("vseal").textContent = a.kind === "国" ? "国" : "程";
    const e = a.ei != null ? XYJ.entries[a.ei] : null;
    const meta = [];
    if (e && e.old) meta.push(`旧曰 ${e.old}`);
    if (e && e.tang) meta.push(`唐言 ${e.tang}`);
    if (e && e.region) meta.push(e.region);
    if (e) meta.push(`卷${"一二三四五六七八九十"[e.vol - 1] || e.vol}`);
    meta.push(a.conf === "确" ? "考订·确" : "考订·推");
    document.getElementById("pmeta").innerHTML =
      meta.map(x => `<span>${x}</span>`).join("");
    const body = document.getElementById("pbody");
    const li = a.li
      ? `<p class="kv"><b>${dirOf(a)}行 ${a.li} 里</b>（≈${Math.round(a.li * XYJ.meta.li2km)} km）</p>`
      : "";
    body.className = "";
    body.innerHTML = `
<div class="sect"><h3>今地</h3><p class="kv">${a.today}<br>
<span class="small">${a.basis || ""}</span><br>
<span class="small">坐标 ${a.pos[0].toFixed(2)}, ${a.pos[1].toFixed(2)} · src=derived · conf=${a.conf}</span></p></div>
${li ? `<div class="sect"><h3>入程</h3>${li}${a.trans ? `<p class="quote">「${a.trans}」</p>` : ""}</div>` : ""}
${excerptHtml(a)}
${e ? `<div class="sect"><h3>本条</h3><p class="kv">${e.chars.toLocaleString()} 字（净文）${a.jump ? " · ⚠传闻跳段" : ""}</p></div>` : ""}
<button class="ftool" id="goread" style="margin-top:6px">▸ 循行而读</button>`;
    const gr = body.querySelector("#goread");
    if (gr) gr.addEventListener("click", () => openAnchor(a, true));
    document.getElementById("panel").classList.add("open");
    document.getElementById("readerbar").classList.add("hidden");
    location.hash = "#g=" + encodeURIComponent(a.name);
  }

  function dirOf(a) {
    if (!a.legs || !a.legs.length) return "";
    return a.legs[0].dir || a.legs.map(l => l.dir).find(x => x) || "";
  }

  /* 条目摘句：风俗 / 佛教 / 物产（关键词条目句，脚本截取同口径） */
  function excerptHtml(a) {
    if (a.ei == null) return "";
    const data = window.XYJ_READ[a.vol];
    if (!data) {
      /* 阅读层未载：先补载再展（点击体验优先简版） */
      return "";
    }
    const it = data.items.find(x => x.ei === a.ei);
    if (!it) return "";
    const text = it.paras.join("");
    const pick = kws => {
      for (const k of kws) {
        const i = text.indexOf(k);
        if (i >= 0) return text.slice(Math.max(0, i - 6), i + 44);
      }
      return null;
    };
    const rows = [
      ["佛教", pick(KW.buddhist)], ["风俗", pick(KW.custom)], ["物产", pick(KW.product)],
    ].filter(r => r[1]);
    if (!rows.length) return "";
    return `<div class="sect"><h3>节引</h3>` + rows.map(([k, v]) =>
      `<p class="quote"><b>${k}</b>·${v}……</p>`).join("") + `</div>`;
  }

  /* ── 深链 ───────────────────────────────────────── */
  function writeHash(h) {
    if (location.hash.slice(1) === h) return;
    location.hash = h;
  }

  function applyHash() {
    const segs = location.hash.split("#").filter(Boolean).map(s => s.split("="));
    const get = k => {
      const s = segs.find(x => x[0] === k);
      return s ? s[1] : null;
    };
    const g = get("g"), r = get("r"), m = get("m");
    if (g) {
      const dec = decodeURIComponent(g);
      const a = XYJ.seq.find(x => x.name === dec) ||
                XYJ.seq.find(x => x.name.startsWith(dec));
      if (a) { openAnchor(a, false); return; }
    }
    if (r) {
      const [v, i] = r.split(".");
      const vol = Math.max(1, Math.min(12, +v || 1));
      const ord = Math.max(0, +i || 0);
      if (XJREADER.vol === vol && XJREADER.idx === ord) return;
      XJREADER.open(vol, ord);
      return;
    }
    if (m === "stats") return XJSTATS.open();
    if (m === "qg") return XJXREF.openQG();
    if (m === "xk") return XJXREF.openXK();
    if (m === "bm") return XJBM.openPanel();
    if (m === "about") return openAbout();
    setMode(m && MODE_NOTE[m] ? m : "map");
  }

  function openAbout() {
    const mt = XYJ.meta;
    setMode("about");
    document.getElementById("vname").textContent = "关于";
    document.getElementById("vseal").textContent = "叙";
    document.getElementById("pmeta").innerHTML = `<span>数据管线 · 方法与边界</span>`;
    const body = document.getElementById("pbody");
    body.className = "";
    body.innerHTML = `
<div class="sect"><h3>西域经纬</h3><p class="kv">唐·玄奘译述、辩机撰《大唐西域记》数字人文平台。
以<b>线（玄奘路线）+ 时序（百三十八国条目）</b>为空间范式：出高昌故地，逾凌山度热海，
循素叶·飒秣建而入北印度，遍历五印抵那烂陀，学成西归，越葱岭出流沙，贞观十九年春正月达于京邑。</p></div>
<div class="sect"><h3>数据与方法</h3><p class="kv">
· 底本：文渊阁四库全书本（kanripo KR2k0137，mandoku 格式，十二卷全）<br>
· 净文 ${mt.chars.toLocaleString()} 字（简体化呈现，异体字归一，缺字以 □ 存疑）；
双行小字音义注 ${mt.notes} 条分层不入统计<br>
· 国条目 ${mt.countries} 国（卷首名册 139 条，摩揭陀分卷八上/九下），
「方位·行·里数」过渡句解析 ${mt.legsParsed} 段，合计 ${mt.liParsed.toLocaleString()} 里 ≈ ${mt.liKm.toLocaleString()} km（1 里 = ${mt.li2km} km，约）<br>
· 坐标全量 src=derived：季羡林《大唐西域记校注》通行考订 + 地文学常识整编，
置信 确 ${mt.confQu} / 推 ${mt.confTui}，逐条含依据字段；传闻之国（僧伽罗/波剌斯等）如实画点不连线<br>
· 跳段（直线 &gt; 600km）虚线呈现，不计里程<br>
· 全文检索：Worker 懒加载 12 分片；四库本无句读，检索以连续净文为准</p></div>
<div class="sect"><h3>姊妹站</h3><p class="kv">
方舆经纬（点·府治）· 水道经纬（线·水道）· 霞客经纬（线·游程）· 伽蓝经纬（点·伽蓝）·
元和经纬（点·州县）· 寰宇经纬（点·州县）· 汇综经纬 · 三国经纬 —— 本站为系列第九站</p></div>
<div class="sect"><h3>版本风险</h3><p class="kv">四库本有馆臣讳改与删节；卷内音注为底本原有分层。
简体化为展示口径，原始 mandoku 文存档 data_raw（不随库分发）。</p></div>`;
    document.getElementById("panel").classList.add("open");
    location.hash = "#m=about";
  }

  function closePanel() {
    document.getElementById("panel").classList.remove("open");
    if (XJREADER.vol != null) XJREADER.close();
    location.hash = "#m=map";
  }

  document.addEventListener("DOMContentLoaded", boot);
  return { openAnchor, setMode, writeHash, get mode() { return mode; } };
})();
window.XJAPP = XJAPP;
