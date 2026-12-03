/* ═══════════ 西域经纬 · Service Worker ═══════════
   三级缓存（承方舆/霞客经纬）：SHELL 外壳预存 · TEXTS 全文懒存
   （首开后十二卷离线）· TILES 瓦片限额存（stale-while-revalidate）
   VERSION 与 index.html 的 ?v 同步递增（bump 时两处同改；tools/offline_check.py 从本行读取）。
   全文/阅读分片的请求 URL 带 ?v=<XYJ_CONF.version>（恒 v1，仅作标识）：换版靠缓存名 xyj-<VERSION>-* 整体轮换。 */

const VERSION = "v11";
const SHELL = `xyj-${VERSION}-shell`;
const TEXTS = `xyj-${VERSION}-texts`;
const TILES = `xyj-${VERSION}-tiles`;
const TILE_CAP = 1200;

const SHELL_FILES = [
  "./", "./index.html", "./3d.html", "./manifest.json",
  "./css/main.css?v=11",
  "./vendor/maplibre-gl.js?v=11", "./vendor/maplibre-gl.css?v=11",
  "./data/stats.js?v=11",
  "./data/xref_qg.js?v=11", "./data/xref_xk.js?v=11",
  "./js/xref.js?v=11",
  "./vendor/leaflet.js", "./vendor/leaflet.css",
  "./data/route_data.js?v=11",
  "./icons/icon-192.png", "./icons/icon-512.png",
  "./js/config.js?v=11", "./js/map.js?v=11", "./js/rail.js?v=11",
  "./js/reader.js?v=11", "./js/search.js?v=11",
  "./js/stats.js?v=11", "./js/bookmarks.js?v=11",
  "./js/app.js?v=11", "./js/ftworker.js",
];

self.addEventListener("install", e => {
  e.waitUntil(
    caches.open(SHELL).then(c => c.addAll(SHELL_FILES)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", e => {
  e.waitUntil(
    caches.keys().then(keys =>
      Promise.all(keys.filter(k =>
        ![SHELL, TEXTS, TILES].includes(k)).map(k => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET") return;
  /* 瓦片：限额 stale-while-revalidate */
  if (/arcgisonline\.com$/.test(url.hostname)) {
    e.respondWith(
      caches.open(TILES).then(async c => {
        const hit = await c.match(e.request);
        const net = fetch(e.request).then(async r => {
          if (r.ok && (await c.keys()).length < TILE_CAP) {
            c.put(e.request, r.clone());
          }
          return r;
        }).catch(() => hit);
        return hit || net;
      })
    );
    return;
  }
  /* 全文分片 / 阅读层 / 检索层：懒存 */
  if (url.pathname.includes("/data/read/") || url.pathname.includes("/data/text/")) {
    e.respondWith(
      caches.open(TEXTS).then(async c => {
        const hit = await c.match(e.request);
        if (hit) return hit;
        const r = await fetch(e.request);
        if (r.ok) c.put(e.request, r.clone());
        return r;
      })
    );
    return;
  }
  /* 外壳：缓存优先 + 后台更新 */
  if (url.origin === location.origin) {
    e.respondWith(
      caches.open(SHELL).then(async c => {
        const hit = await c.match(e.request, { ignoreSearch: true });
        const net = fetch(e.request).then(r => {
          if (r.ok) c.put(e.request, r.clone());
          return r;
        }).catch(() => hit);
        return hit || net;
      })
    );
  }
});
