/* ═══════════ 西域经纬 · 循行而读（卷→国滚动联动） ═══════════
   懒加载 data/read/vNN.js · 滚动定位当前国 → 舆图朱点随行
   深链 #r=vol.idx（idx=条目序）· TTS 循行听书 */

const XJREADER = (() => {
  /* 数据层路径以本脚本位置为锚（tests/ 断言页同源可用，Pages 子路径亦通） */
  const DATA_BASE = new URL("../data/", document.currentScript.src).href;
  const loaded = {};
  let curVol = null;
  let curIdx = -1;
  let ttsOn = false;
  let onEntry = null;          // (vol, idx, anchor) 滚动联动回调

  function ensure(vol) {
    if (loaded[vol]) return Promise.resolve();
    return new Promise((res, rej) => {
      const s = document.createElement("script");
      s.src = `${DATA_BASE}read/v${String(vol).padStart(2, "0")}.js?v=${XYJ_CONF.version}`;
      s.onload = () => { loaded[vol] = true; res(); };
      s.onerror = () => rej(new Error("卷" + vol + " 加载失败"));
      document.head.appendChild(s);
    });
  }

  function open(vol, idx = 0) {
    return ensure(vol).then(() => {
      curVol = vol;
      const data = window.XYJ_READ[vol];
      const body = document.getElementById("pbody");
      document.getElementById("vname").textContent = `卷${"一二三四五六七八九十"[vol - 1] || vol} · 循行而读`;
      document.getElementById("vseal").textContent = "行";
      document.getElementById("pmeta").innerHTML =
        `<span>${data.items.length} 条目</span><span>逐国而读 · 图随文动</span>`;
      body.className = "reader";
      body.innerHTML = data.items.map((it, i) => {
        const a = anchorOf(vol, it.ei);
        const head = [
          `<div class="ehead" data-i="${i}">`,
          `<span class="ename">${it.name}</span>`,
          a && a.li ? `<span class="eli">${a.legs && a.legs[0] && a.legs[0].dir ? a.legs[0].dir + "行" : ""}${a.li}里</span>` : "",
          a && a.today ? `<span class="ewhere">${a.today}</span>` : "",
          `</div>`,
        ].join("");
        const paras = it.paras.map(p =>
          `<p>${p.replace(/〔(.+?)〕/g, '<i class="note">$1</i>')}</p>`).join("");
        return `<div class="entry" data-i="${i}" id="ent-${vol}-${i}">${head}${paras}</div>`;
      }).join("");
      document.getElementById("panel").classList.add("open");
      document.getElementById("readerbar").classList.remove("hidden");
      gotoIdx(idx, false, true);
    });
  }

  function anchorOf(vol, ei) {
    const direct = XYJ.seq.find(a => a.vol === vol && a.ei === ei) ||
                   XYJ.seq.find(a => a.ei === ei);
    if (direct) return direct;
    /* 续卷条目（摩揭陀卷九）无独立锚——按名回溯 */
    const nm = XYJ.entries[ei] && XYJ.entries[ei].name;
    return nm ? XYJ.seq.find(a => a.name === nm) : undefined;
  }

  function gotoIdx(i, scroll = true, instant = false) {
    const data = window.XYJ_READ[curVol];
    if (!data) return;
    i = Math.max(0, Math.min(data.items.length - 1, i));
    curIdx = i;
    const it = data.items[i];
    document.querySelectorAll("#pbody .entry").forEach(el =>
      el.classList.toggle("cur", +el.dataset.i === i));
    if (scroll) {
      const el = document.getElementById(`ent-${curVol}-${i}`);
      if (el) el.scrollIntoView({ block: "start", behavior: instant ? "auto" : "smooth" });
    }
    const a = anchorOf(curVol, it.ei);
    if (a && onEntry) onEntry(curVol, i, a);
    if (ttsOn) speakCurrent();
  }

  function scrollHook() {
    const body = document.getElementById("pbody");
    if (!body.classList.contains("reader") || curVol == null) return;
    const entries = body.querySelectorAll(".entry");
    const top = body.getBoundingClientRect().top + 120;
    let best = curIdx;
    entries.forEach(el => {
      if (el.getBoundingClientRect().top <= top) best = +el.dataset.i;
    });
    if (best !== curIdx) {
      curIdx = best;
      entries.forEach(el => el.classList.toggle("cur", +el.dataset.i === best));
      const it = window.XYJ_READ[curVol].items[best];
      const a = anchorOf(curVol, it.ei);
      if (a && onEntry) onEntry(curVol, best, a);
      XJAPP.writeHash(`r=${curVol}.${best}`);
    }
  }

  /* ── TTS 循行听书 ─────────────────────────────── */
  function speakCurrent() {
    if (!("speechSynthesis" in window)) return;
    const it = window.XYJ_READ[curVol] && window.XYJ_READ[curVol].items[curIdx];
    if (!it) return;
    speechSynthesis.cancel();
    const paras = it.paras.map(p => p.replace(/〔.*?〕/g, ""));
    let pi = 0;
    const utter = () => {
      if (!ttsOn || pi >= paras.length) return;
      const u = new SpeechSynthesisUtterance(paras[pi]);
      u.lang = "zh-CN";
      u.rate = 0.9;
      u.onend = () => { pi += 1; utter(); };
      speechSynthesis.speak(u);
    };
    utter();
  }

  function ttsToggle() {
    ttsOn = !ttsOn;
    const b = document.getElementById("rtts");
    b.textContent = ttsOn ? "■ 停" : "▷ 朗读";
    if (!ttsOn && "speechSynthesis" in window) speechSynthesis.cancel();
    else speakCurrent();
  }

  function close() {
    if ("speechSynthesis" in window) speechSynthesis.cancel();
    ttsOn = false;
    const b = document.getElementById("rtts");
    if (b) b.textContent = "▷ 朗读";
    curVol = null;
    curIdx = -1;
  }

  return {
    open, ensure, gotoIdx, scrollHook, ttsToggle, close,
    set onEntry(fn) { onEntry = fn; },
    get vol() { return curVol; },
    get idx() { return curIdx; },
  };
})();
window.XJREADER = XJREADER;
