/* ═══════════ 西域经纬 · 全文检索（懒加载分片 + Worker） ═══════════
   12 卷懒加载 data/text/pNN.js；Worker 纯文本扫描（无 DOM） */

const XJSEARCH = (() => {
  const DATA_BASE = new URL("../data/", document.currentScript.src).href;
  let worker = null;
  let seq = 0;
  const pending = new Map();
  const loadedVols = new Set();

  function init() {
    if (!("Worker" in window)) return;
    worker = new Worker("js/ftworker.js");
    worker.onmessage = e => {
      const { seq: s, hits } = e.data;
      const cb = pending.get(s);
      if (cb) { pending.delete(s); cb(hits); }
    };
  }

  function ensureVols() {
    const jobs = [];
    for (let v = 1; v <= 12; v++) {
      if (loadedVols.has(v)) continue;
      loadedVols.add(v);
      const s = document.createElement("script");
      s.src = `${DATA_BASE}text/p${String(v).padStart(2, "0")}.js?v=${XYJ_CONF.version}`;
      document.head.appendChild(s);
      jobs.push(new Promise(r => { s.onload = r; s.onerror = r; }));
    }
    return Promise.all(jobs);
  }

  function search(q, cb) {
    if (!q || q.length < 1) { cb([]); return; }
    ensureVols().then(() => {
      if (!worker) {                       // 无 Worker 退化（主线程）
        const hits = [];
        for (let v = 1; v <= 12; v++) {
          const t = window.XYJTEXT[v] && window.XYJTEXT[v].t;
          if (!t) continue;
          let i = t.indexOf(q);
          let n = 0;
          while (i >= 0 && n < 4) {
            hits.push({ vol: v, pos: i, ctx: t.slice(Math.max(0, i - 22), i + q.length + 30) });
            n++; i = t.indexOf(q, i + q.length);
          }
        }
        cb(hits); return;
      }
      const s = ++seq;
      pending.set(s, cb);
      worker.postMessage({ q, texts: window.XYJTEXT, seq: s });
    });
  }

  return { init, search };
})();
window.XJSEARCH = XJSEARCH;
