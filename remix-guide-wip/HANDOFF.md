# 交接文档：The Story of Red Cloud 0.16.4 重构版 离线攻略地图

> 用途：交给下一个接手的 AI / 会话继续维护 `remix-guide-wip`。
> 整理时间：2027-01-01（数据构建时间见 `remix-guide-wip/data/world.js` 的 `built` 字段）。
> 旧测试版 `redcloud-guide` 仅作参考与 app.js 来源，**不要改它的数据/导出文件**；其完整文档见 `redcloud-guide/HANDOFF.md`。

---

## 0. 接手红线（必须遵守）

1. **不要触发未经用户点击的下载 / 保存窗口**：导出只显示结果面板，必须用户亲手点「保存 PNG」；自动化验证不要点 `#shotSave` / `#shotOpen`。
2. **不主动公网发布**（不要调用 website_deploy 等）；目前只有本地文件和 `export/redcloud-guide-0164-single.html`。
3. **不做用户没要求的扩张**；对用户说结论前必须有实际验证证据，未验证的步骤要如实说明。
4. 与用户交流用中文；代码、命令、标识符保持英文原样。
5. **中英切换已直接写进 `remix-guide-wip/js/app.js`（i18n 模块 + 数据本地化 + 语言按钮）**。`_port_old_site.py` 仍是从新站 app.js 复制再打补丁的旧脚本，现在对它加了保护：目标 `remix-guide-wip/js/app.js` 已含 `redcloud-guide-0164-lang-v1` 时会拒绝覆盖（除非设置环境变量 `REDCLOUD_FORCE_PORT=1`，但那会抹掉翻译，需重新打补丁）。改旧站 app.js 时请直接改它并同步更新本文件。
6. 词典与译文来源：`redcloud-guide/tools/build_i18n_0164.py` 读取旧站 data + `redcloud-guide/content/i18n_en.json`（共用文本）+ `redcloud-guide/content/i18n_en_0164.json`（旧站专用人工译文），生成 `remix-guide-wip/data/i18n.js`（约 122 KB），**不要手改 data/i18n.js**。
7. 删除文件用回收站脚本：`<本地删除工具> "<绝对路径>"`，不要用 Remove-Item 硬删。
8. PowerShell 5.1：不支持 `&&`；中文文件读取/搜索用 read/grep 工具或指定 UTF-8；无头 Edge 每次用全新 `--user-data-dir`；测试完停本地服务、清理临时文件。
9. 当前不是 git 仓库。

---

## 1. 路径与文件清单

- 工作目录：`<Terraria 游戏目录>`
- 0.16.4 站点：`remix-guide-wip\`
  ```
  index.html              4.4 KB  入口（内联流程：必须保留 <link href="css/style.css"> 与脚本顺序；
                                  包含 <script src="data/basemap_0164.js"></script>，在世界数据前）
  css/style.css           来自旧站
  js/app.js               旧站 2026-12-30 11:51 版 + 0.16.4 补丁 + 中英切换 i18n 模块（直接维护；_port_old_site.py 默认拒绝覆盖）
  data/
    basemap_0164.js       无损 WebP data URI 底图（~1.78 MB，file:// 下 canvas 不污染）
    world.js              GUIDE_WORLD（w=8400 h=2000，threshold=64，tiers，stats，built）
    items.js              1057 个物品（含 165 水矢、1006 叶绿锭等）
    chests.js             757 非空宝箱（总 903，空 146；★ 514；starGroups 863）
    stands.js             42 个盔甲架
    secrets.js            soulSkulls 15、hanging 7、specialTreasures 1（书架水矢书）
    bosses.js             83 个 Boss/事件圈，其中 39 个带六件重要掉落物来源声明
    routes.js             59 台传送机、30 对、singles 0（shared: t=11 参与 2 对）
    places.js             59 个地名（含英文 en 字段，旧数据中 32 个缺失已补齐）
    i18n.js               GUIDE_I18N_EN：中→英词典（约 1881 条）+ bossNames 映射，由 tools/build_i18n_0164.py 生成
    regions.js / hints.js 空（regions 空、hints 空）
  assets/basemap_0164.png  8400×2000 干净底图（terramap 从重构.wld 渲染，不含社区美术/地名）
  export/
    redcloud-guide-0164-single.html   单文件离线版（2,442,406 bytes ≈ 2.33 MB，含 i18n，2027-01-01 重建）
  ```
- 旧测试版：`redcloud-guide\`（`HANDOFF.md`、`USER_REQUESTS.md` 在里面，含早期踩坑记录）
- 0.16.4 相关脚本/中间数据全部在 `redcloud-guide\tools\`：
  - 数据构建：`_parse_chests_0164.py`、`_parse_entities_0164.py`、`_parse_tiles_full_0164.py`、`_build_secrets_0164.py`、`_treasure_0164.py`、`_circuits_routes_0164.py`、`_boss_drops_0164.py`
  - 站点合成：`_port_old_site.py`、`_basemap_embed_0164.py`、`export_single_0164.py`
  - 中英切换：`build_i18n_0164.py`（生成 `remix-guide-wip/data/i18n.js`），人工译文 `redcloud-guide/content/i18n_en_0164.json`
  - 中间产物：`chonggou.wld`、`chests_raw_0164.json`、`entities_raw_0164.json`、`secrets_raw_0164.json`、`tiles_frames_0164.npz`、`circuits_raw_0164.npz`、`bossmap_0164.json`、`decisions_0164.json`、`boss_drops_0164.json`、`basemap_0164.png`、`BOSS_TABLE_0164.md`、`ERA_TABLE_0164.md`
  - 外部只读数据源：`event-map-overlay/`（`map_style.py` 等）；mod 源码 `tsorcRevamp-0.16.4` / `tsorcRevamp-1.4.4-tracked`

---

## 2. 数据口径与统计（当前）

- 世界：8400×2000，重构.wld（Tsorc REMIX 1.8，0.16.4），坐标 1 格 = 1 px。
- 宝箱：解析 903，非空 757，合并重复 1；★ 标记 514；★ 分组 863；含矿锭箱 142；上锁暗金 21 / 上锁暗影 38 / 上锁生态 11（types: hallowed1, jungle2, crimson4, frozen2, corruption1, desert1）；普通暗影箱 33。
- 隐藏要素：灵魂奖励骷髅 15（其中空奖励 2 处：(4073,713)、(6941,1583)）、悬挂骷髅 7、书架水矢书 1。
- 水矢书：写入 `secrets.js` 的 `specialTreasures`（不是 chests）：
  `{id:'book5321_1389',x:5321,y:1389,name:'书架上的水矢书',item:165,itemName:'水矢',itemEn:'Water Bolt',label:'水矢（Water Bolt）',note:'…' ,lc:[240,240,240],sc:[0,0,0]}`
  0.16.4 世界中 Books 瓦片 frameX=90 位于 (5321,1389)（旧测试版在 y=1589，勿混用）。
- 重要掉落物绑定（39 圈）：崇高骨尘 / 元素瓶碎片 / 耐力容器 / 灵魂容器 / 英雄证章 / 世界符文；口径：专家 + 失火者/受诅咒（SoulsMode）。三鸟各自掉落（愤怒 7000,1845 耐力容器；悲伤 8216.5,1630 元素瓶碎片；猎手 296,1560 崇高骨尘），三鸟混战 (3858,1420) 用 EXCLUDE 排除；世界符文：火把神 (3006,1050)×1、红骑士事件 (3897,1219)×4；英雄证章来自 DeathBag。
- 传送机视图：59 台 30 对；当前只画配对圆圈 + 同色示意直线，不画真实电线走线。
- 电线原始数据（`circuits_raw_0164.npz`）：红 55,235 / 蓝 31,357 / 绿 14,840 / 黄 23,333 格，去重 122,646 格；其中仅约 28,385 格（22.8%）与传送机连通，其余是陷阱/灯具/压力板等电路。制动器标志位 `b & 2`（解析对齐已验证，全图约 257k 格），目前未单独提取成站点数据。

---

## 3. 重建 / 导出命令（PowerShell 5.1，按顺序）

只改了词典/译文（中英切换相关）时：

```powershell
python "redcloud-guide\tools\build_i18n_0164.py"
python "redcloud-guide\tools\export_single_0164.py"
```

只改了 `_port_old_site.py` 或旧站 app.js 时（注意会覆盖 app.js 上的 i18n 补丁）：

```powershell
python "redcloud-guide\tools\_port_old_site.py"
python "redcloud-guide\tools\_basemap_embed_0164.py"
python "redcloud-guide\tools\export_single_0164.py"
```

只改宝藏数据时：

```powershell
python "redcloud-guide\tools\_treasure_0164.py"
python "redcloud-guide\tools\_basemap_embed_0164.py"
python "redcloud-guide\tools\export_single_0164.py"
```

从原始 wld 全量重建的依赖顺序（一般不需要）：

1. `_parse_chests_0164.py` / `_parse_entities_0164.py` / `_parse_tiles_full_0164.py` → 原始 json/npz
2. `_build_secrets_0164.py` → secrets_raw_0164.json
3. `_boss_drops_0164.py` → boss_drops_0164.json
4. `_circuits_routes_0164.py` → data/routes.js（会覆盖 routes.js）
5. `_treasure_0164.py` → items/chests/stands/secrets/world（含水矢书 specialTreasures 与 stats）
6. `_port_old_site.py`（默认拒绝覆盖已含 i18n 的 app.js）→ index.html / js/app.js / bosses.js / places.js / world.js(built, bosses 数)；不会覆盖已有 chests/stands/secrets/hints/regions/items/routes.js
7. `_basemap_embed_0164.py` → data/basemap_0164.js
8. `export_single_0164.py` → export/redcloud-guide-0164-single.html

注意：
- `_port_old_site.py` 的打印输出中若有 `WARN: ...` 表示某个旧站 app.js 代码模式没匹配上，必须逐条处理后再发版。
- `_port_old_site.py` 给旧站 app.js 打的补丁（改旧站 app.js 后要检查这些字符串是否还在）：
  1) `var VIEW_MODE = 'treasure'` → `'flow'`；localStorage key 加 `redcloud-guide-0164-` 前缀
  2) 图例「Boss 掉落物」行 → 0.16.4 进度说明；删除 Ember 图层/图例相关块
  3) `basemap.src = W.basemap;` 前加 `window.GUIDE_BASEMAP ||`（配合 data/basemap_0164.js）
  4) 骷髅/悬挂骷髅战利品标签：黑框 `#000000`（fill rgba(3,10,6,.82)，线宽 1.4/2.8，文字仍 `#eaffec`）+ 候选位置扩充（左右各 11 档 + 上下各 5 档）+ `placeLabelBest`
  5) 修复箱标签循环里 `var oy` 覆盖外层 `oy` → 改名 `candY`（否则骷髅战利品标签整体错位被丢弃）
- index.html 中必须保留 `<script src="data/basemap_0164.js"></script>` 在 world.js 之前，否则单文件导出与 file:// 下 toBlob 会报 Tainted canvas。

---

## 4. 已完成功能与修复（截至 2026-12-30）

- 0.16.4 全 Boss/事件圈 83 个（含四柱、撒旦军团、火把神、血肉之墙等），坐标与底图对齐；`BOSS_TABLE_0164.md` 为表。
- 宝藏视图：757 非空箱、514 ★、42 盔甲架、15 灵魂骷髅（黑色边框标签）、7 悬挂骷髅、水矢书（`specialTreasures` 走蓝色书本图标 + 搜索）；骷髅/悬挂骷髅 20 条非空战利品文字全部自动显示（验证：合并导出 `secret:circle 22 / secret:rect 20`，空奖励 2 处无文字）。
- 六件重要掉落物来源绑定 39/39 圈，图例/导出标题/搜索均可查。
- 单文件 HTML 导出：`_basemap_embed_0164.py` 将底图转无损 WebP data URI 写 `data/basemap_0164.js`；`export_single_0164.py` 内联 CSS/全部 data/app.js 输出 `export/redcloud-guide-0164-single.html`。file:// 下曾修复 `Failed to execute 'toBlob' … Tainted canvases`；此前实测 SMALL_OK / FULL_RENDER hits=166 / FULL_TOBLOB blob=6379957。
- 搜索截断 bug（旧测试版 2026-12-30 11:51 修复）已同步：每物品最多 24 箱、物品总行 120、结果总上限 160、盔甲架 24；旧版是 5 箱 / 42 / 80。0.16.4 实测搜「叶绿锭」列出全部 16 箱（含第 11 项 (4845,1145) 上锁暗影宝箱 ×16；旧测试版该箱为 (4845,1345) 且共 11 箱），点击详情正常显示「叶绿锭×16」。
- 默认视图为流程视图；单层圈与描边用 `pick_stroke`；中文标签；导出 PNG 只显示结果面板，由用户手动点保存。

---

## 5. 验证方法（改动后按需）

1. 语法检查：`node --check remix-guide-wip\js\app.js`（app.js 为 ES5 IIFE）
2. 多文件服务（后台）：
   `python -m http.server 8805 --bind 127.0.0.1 --directory "remix-guide-wip"`
   访问 `http://127.0.0.1:8805/index.html`；测完停掉任务。
3. 无头 Edge dump-dom 验证模式（每个测试页放在站点根目录临时文件，跑完用 mavis-trash 清理）：
   ```powershell
   $edge='C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
   $ud = Join-Path $env:TEMP ('edge_shot_' + [guid]::NewGuid().ToString('N'))
   & $edge --headless=new --disable-gpu --no-first-run --user-data-dir="$ud" --virtual-time-budget=30000 --dump-dom "<url>" 2>$null | Out-File -Encoding utf8 "<out.html>"
   ```
   - 导出统计：`window.__guide.getExportSummary('combo')` 或 `_renderExportCanvas` + 临时页 monkeypatch `CanvasRenderingContext2D.prototype.fillText` 记录标签；注意 summary 的 hits 在 finally 清空。
   - 单文件搜索测试：复制单文件 HTML 在 `</body>` 前注入测试脚本，用 `file:///` URL 跑 `--dump-dom`。
   - 无头环境 rAF 飞行动画可能不推进：点击搜索结果后可验证右侧详情面板/选中态，但相机 flyTo 到 105% 缩放的动画在无头里可能测不到（真实浏览器交互逻辑相同；上一次就已如实说明此点）。
4. 打包后人工检查：单文件大小不应暴涨（当前 2.20 MB），里面应能看到 `ITEM_CHEST_CAP = 24`、`var candY`、`window.GUIDE_BASEMAP` 等补丁。

---

## 6. 已知风险 / 待确认事项

1. **旧测试版 app.js 已再次更新（2026-12-31 18:51，164,877 bytes）**，比 0164 当前基于的 12-30 11:51 版新。新特性包括：精确物品名模式（`exactMode` / `ITEM_CHEST_CAP = exactMode ? Infinity : 24`）、点击点「最近距离」目标面板、地图版本切换（1.6.87 / 1.7.11）等（详见旧站 `HANDOFF.md` 第 9–11 节）。**0164 尚未重新 port 这批更新**；如要同步，需先跑 `_port_old_site.py` 看是否有 WARN，并确认这些新 UI/数据契约与 0164 的 `world.js`（只有单世界、无 versions 数据、h=2000）兼容，再跑 `export_single_0164.py` 并重新验证搜索/导出/标签。
2. 旧站 `HANDOFF.md` 第 11 节提到旧站 1.7.11 底图补回电线；**0.16.4 底图仍是 terramap 干净底图、不含电线**。之前讨论过“只在传送机视图叠加全部电线/制动器 + 压暗底图”的设计建议，用户尚未拍板，**未实现**；若要做，记得干净底图不变、暗幕只作用于纯传送机视图、合并导出不压暗、默认只显示与传送机连通的 22.8% 电线（可选开关显示其它电路/制动器），并把修改写进 `_port_old_site.py` 与导出逻辑。
3. 旧测试版与 0.16.4 是两套世界，同名物品的宝箱坐标/数量不同（例如叶绿锭目标箱：旧版 (4845,1345) 共 11 箱；0164 是 (4845,1145) 共 16 箱）；不要跨站套用坐标。
4. `_port_old_site.py` 会覆盖 `index.html`/`js/app.js`/`bosses.js`/`places.js`/`world.js`（保留其 stats 仅更新 built 与 bosses 数）；不要手改这些生成物作为最终方案。
5. 浏览器窗口/弹窗敏感：尽量一次脚本完成测试，别频繁开窗口；测试后停 http server、清临时文件。

---

## 7. 当前临时文件与后台任务

- 已清理：`remix-guide-wip/_view_test.html`、`_hits_test.html`、`_search_test.html`（export 下），tools 下 `_view_skull*.png`、`_dom_hits.html`、`_dom_search.html`、`_wire_chk*.py`、`_act_chk.py`、`_mk_search_test.py`、`_search_chk.py` 均已移入回收站。
- 本地 http.server 8805 后台任务已停。
- 单文件交付物：`remix-guide-wip\export\redcloud-guide-0164-single.html`（2,442,406 bytes，含 i18n）。


---

## 6. 中英切换（2027-01-01 新增）

- 入口按钮：顶栏 `#langBtn`（zh 显示 `EN`，en 显示 `ZH`），localStorage 键 `redcloud-guide-0164-lang-v1`，同时支持 URL `?lang=en` / `?lang=zh`；切换后刷新页面。
- 改到的文件：
  - `index.html`：加入 `#langBtn` 按钮（`.lang-wrap`）与 `<script src="data/i18n.js"></script>`（在 `js/app.js` 之前）、静态 title/placeholder 等由运行时翻译。
  - `css/style.css`：加入 `.lang-wrap/.lang-btn` 样式。
  - `js/app.js`：`FONT` 后注入 i18n 模块（`LANG/IS_EN/EN_DICT/T()/installI18nRuntime/translateStaticDom/localizeData/enExact/pfxEnFromZh/setupLangUI`）；`itemInfo` 在 EN 下直接显示英文名（`it.n`），`prefixText` 用 `pfxEn`，`fmtValue` 输出 Platinum/Gold/Silver/Copper；init 里调用 `localizeData(); translateStaticDom(); setupLangUI();`。
  - `data/i18n.js`：由 `redcloud-guide/tools/build_i18n_0164.py` 生成；人工译文在 `redcloud-guide/content/i18n_en_0164.json`（UI 缺失串 86+、Boss 缺失名 21、Boss 备注 21、掉落物/来源/how、盔甲架套装、奖励名、地名 32、水矢书说明等）。
- 数据本地化：EN 启动时 `localizeData()` 把 Boss 名/掉落物/地名/盔甲架/宝箱标签/奖励/分类/时代等数据字段替换为英文（并保留 `_zh/_zhSrc` 供英文模式下中文搜索），`T()` 负责 UI 字符串与模板中的中文片段（正则按 key 长度排序，忽略单字 key 以免误替换）。
- 导出：`export_single_0164.py` 路径已改为 `redcloud/remix-guide-wip`，单文件内联 13 个脚本（含 `data/i18n.js`）。
- 已验证：EN 模式下 DOM/属性/悬浮提示/详情面板/搜索/各视图 Canvas 绘制文本/导出预览均无可见中文残留；`?lang=zh` 保持原中文，点按钮后写入 localStorage 并带 `?lang=en` 刷新；单文件 `export/redcloud-guide-0164-single.html` 在 file:// 下中英文均正常显示。
- 备注：新增/修改 old-site 数据后需重跑 `python -X utf8 redcloud/redcloud-guide/tools/build_i18n_0164.py` 再 `export_single_0164.py`。
