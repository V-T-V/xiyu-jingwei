/* ═══════════ 西域经纬 · 配置（展示层） ═══════════
   数据在 data/route_data.js（管线生成）；本文件为展示层配置。 */

const XYJ_CONF = {
  /* 拖拽边界（软约束 viscosity .55）：印度洋—天山—长安，四周留余量——须容得下全线取景后的整幅视窗，
     且容器矮宽时（如断言页 340px 高）取景级更低、视窗更宽：纬向界若比视窗还窄，Leaflet 的居中钳制会把视窗顶出界 */
  bounds: [[-12, 15], [60, 150]],
  version: "v1",
  port: 10010,   // 本地开发端口（文档口径；前端不监听；10000 被百度网盘常驻占用）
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
