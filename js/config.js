/* ═══════════ 西域经纬 · 配置（展示层） ═══════════
   数据在 data/route_data.js（管线生成）；本文件为展示层配置。 */

const XYJ_CONF = {
  bounds: [[3, 35], [47, 108]],      // 印度洋—天山—长安
  version: "v1",
  port: 10000,
};

/* 底图：绢面地形 ↔ 卫星影像 */
const BASEMAPS = {
  physical: {
    name: "地形",
    url: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Physical_Map/MapServer/tile/{z}/{y}/{x}",
    maxNative: 8, maxZoom: 12,
  },
  imagery: {
    name: "影像",
    url: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    maxNative: 12, maxZoom: 12,
  },
};

/* 段配色：去程（卷一至十一）青蓝 · 归程（卷十二）绛红 */
const SEG_COLOR = { 1: "#2f5d70", 2: "#8e2b22" };
const SEG_NAME = { 1: "去程·环五印", 2: "归程·越葱岭" };

/* 条目四述关键词（摘句展示，凡例见 about） */
const KW = {
  buddhist: ["伽蓝", "僧徒", "佛法", "说法", "如来", "菩萨", "窣堵波", "菩提", "寂灭", "天祠"],
  custom: ["气序", "风俗", "人性", "文字", "法度", "法律", "刚", "淳", "俗"],
  product: ["土宜", "土产", "宜糜", "宜稻", "出", "金银", "铜", "铁", "蒲萄", "果", "花"],
};

/* 深链语法：
   #g=屈支国        国卡定位
   #r=1.2           循行而读（卷1 第2条目）
   #m=map|stats|about   模式
*/
