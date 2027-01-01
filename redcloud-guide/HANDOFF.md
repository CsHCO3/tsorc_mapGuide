# 交接文档：The Story of Red Cloud 1.7.11 离线地图攻略

> 用途：交给下一个接手的 AI / 会话，用于继续维护或对**重构版地图攻略**做二次开发。
> 整理时间：2026-12-29（当前数据构建时间见 `data/world.js` 的 `built` 字段）。本文件只描述现状与经验，不替代源码注释。
> 语言：与用户交流统一用中文；代码/命令/标识符保持英文原样。

---

## 0. 接手前必须知道的用户偏好（红线）

1. **不要触发任何未经用户点击的下载 / 保存窗口。** 此前导出功能在完成回调里自动 `a.click()`，在用户的浏览器里连续弹出下载窗口，严重打扰用户。现在导出只显示结果面板，必须由用户亲手点「保存 PNG」才会下载。**任何自动化验证都不要点 `#shotSave` / `#shotOpen`（会弹下载或新标签页）；预览/校验用调试接口 `__guide.exportPreview()`。**
2. **不主动公网发布。** `website_deploy` 一类操作必须先获得用户明确确认；目前只有本地文件和 `export/redcloud-guide-single.html`。
3. **不做用户没要求的扩张。** 用户多次明确：暂不新增其他 Boss 掉落物地图标记；机械骷髅王只做搜索资料不画圈；猪龙鱼公爵按指定位置 (500,1000) 手动标一个圈；两个「区域名」（灰烬峰村、沉没者地下墓穴）已要求删除，**别恢复**。
4. **不对用户说"已发送/已截图/已完成"之类没验证的话。** 浏览器截图是给你自己看的证据；截图/下载不要主动说成已发给用户。
5. **浏览器测试会占用用户的桌面/内置浏览器面板。** 尽量一次 script 完成、少空转；测完关 tab、停本地 server；不要频繁开关窗口。用户对弹窗很敏感。
6. **用户是做"重构版"的。** 数据口径、交互偏好、视觉要求要保留；实现可以重写，但请先读完本文件第 4–8 节。

---

## 1. 平台与路径

- 自建工作区（Windows PowerShell 5.1）：`redcloud/`（结构见工作区 README.md）
- 攻略项目根：`redcloud-guide`
- 游戏根目录（存档/模组，勿动）：`<Terraria 游戏目录>`
- 环境：Windows 11，PowerShell 5.1（**不支持 `&&`，用 `;` / `if ($LASTEXITCODE -ne 0)`**）；Python 3.12（有 numpy/PIL，**没有 scipy**）；Node 24；无 git 仓库。
- 外部数据源（只读，勿改）：
  - 底图 PNG：`redcloud-guide\tools\versions\1.7.11\basemap.png`（8400×2400，由 TerraMap 导出；`assets/basemap.png` 为构建拷贝）
  - mod 源码：`...\Terraria\redcloud\external\tsorcRevamp-1.4.4-tracked`
  - 事件圈渲染：`...\Terraria\redcloud\event-map-overlay`（只读 import：`render_event_map.py` / `map_style.py`）

### 文件清单（当前实际大小）

```
redcloud-guide/
  index.html              4.3 KB  唯一入口（保持 <link rel="stylesheet" href="css/style.css"> 原样！）
  css/style.css          17.3 KB
  js/app.js             143.9 KB  全部逻辑（IIFE、'use strict'、ES5 var 风格、零依赖）
  assets/basemap.png      5.75 MB
  content/               手写/整理数据（见第 4 节）
    boss_drops.json 19.7 KB（核心绑定 46 条）/ full_drops.json 147.9 KB（完整总表合并结果）
    full_drops_extra.json 55.4 KB（0.20.1 源码补录 36 条 + 里奥纳德追加 1 条）/ special_treasures.json 0.8 KB（书架水矢）
    places.json 6.7 KB / extra_events.json 2.0 KB
    hints.json 1.3 KB / curation.json 0.6 KB / mod_items.json 0.2 KB / regions.json（已空）
  data/                  由 tools 生成的 window.GUIDE_* = ... JS 数据
    world.js / items.js(91 KB) / chests.js(187 KB) / stands.js / secrets.js(5.6 KB) / bosses.js(170 KB，含完整掉落)
    regions.js（空 {"regions":[]}）/ hints.js / routes.js / places.js
  tools/                 抓取/解析/构建脚本 + 原始中间数据（chests_raw.json、tiles_*.npz 等）
    build_data.py 41.9 KB  主构建：world/items/chests/stands/secrets/bosses/regions/hints + basemap
    build_full_drops_extra.py 31.4 KB  按 tsorcRevamp 0.20.1 源码生成 content/full_drops_extra.json（补录 36 条 Boss/精英掉落 + append 追加）
    build_places.py       content/places.json -> data/places.js
    build_routes.py       tools/circuits_raw.npz -> data/routes.js（传送机对）
    build_secrets.py      隐藏要素处理
    export_single.py      内联生成 export/redcloud-guide-single.html
    import_full_drops.py  event-map-overlay/boss_drops.json + content/full_drops_extra.json -> content/full_drops.json（45 条显式地图映射 + 36 条补录目标 + append 快照条目追加）
    tools/ref/*.json      TerraMap 参考表（物品英文/中文/前缀等），不随页面发布
  export/
    redcloud-guide-single.html   单文件离线版（2.59 MB，内联 CSS/JS/data + 无损 WebP base64 底图）
    redcloud-flow-tele-*.png / redcloud-treasure-mats-*.png  ← 用户手动导出的成品，勿删！
```

---

## 2. 构建 / 导出 / 语法检查命令

在 `redcloud-guide` 目录下（PowerShell）：

```powershell
node --check js\app.js
python -X utf8 tools\build_full_drops_extra.py  # 仅当修改补录生成逻辑时重跑（读 0.20.1 源码 -> content/full_drops_extra.json）
python -X utf8 tools\import_full_drops.py       # 合并 boss_drops.json 快照 + full_drops_extra.json -> content/full_drops.json
python -X utf8 tools\build_data.py      # 重生成 world/items/chests/stands/secrets/bosses/regions/hints + basemap
python -X utf8 tools\build_places.py    # 改 content/places.json 后
python -X utf8 tools\build_routes.py    # 改传送机解析时
python -X utf8 tools\export_single.py   # 生成 export/redcloud-guide-single.html
```

- `build_data.py` 正常输出示例：`chests=732 / starred=480 / barChests=124`、`boss drop bindings=46/46 circles_with_drops=47`、`full drops: entries=81 targets_ok=82 circles=80 sources=1 drops=497 unmatched=[]`、`bosses=85`、`stands=35`、`specialTreasures=1`。
- `export_single.py` 把底图转**无损 WebP** 内联（约 1.97 MB base64），并**断言** `'src="' not in html and 'href="css' not in html`。所以：
  - `index.html` 里 `<link rel="stylesheet" href="css/style.css">` 和九个 `<script src="data/*.js">`、`<script src="js/app.js">` **必须保持原样**；
  - 新加的内联资源不能用 `src="..."`。
- **改了 app.js / style.css / index.html / data / content 之后，记得重跑 `export_single.py` 同步单文件版。** 单文件版也要在浏览器里验证（直接 http 服务 `/export/redcloud-guide-single.html` 或 file:// 打开）。
- 如果用 `tools\build_data.py` 之外的方式手改了 `data/*.js`，注意下次重跑 build 会覆盖。

---

## 3. 页面数据文件 schema（current）

所有数据脚本都是 `window.GUIDE_XXX={...};`，无模块系统。

- **GUIDE_WORLD**：`{title, subtitle, w:8400, h:2400, basemap:"assets/basemap.png", threshold:64, tiers:[[S,95],[A,80],[B,70],[C,64]], classZh, built, stats}`
  - `stats` 当前值：`chestsTotal 1284 / chestsNonEmpty 732 / chestsDupMerged 17 / chestsStarred 480 / chestsFallback 70 / starGroups 823 / items 887 / bosses 85 / stands 35 / soulSkulls 14 / hanging 8 / emberPale 30 / emberRadiant 25 / emberAstral 13 / embersTotal 68 / barChests 124 / lockedGold 22 / lockedShadow 37 / lockedBiome 12 / shadowPlain 33 / specialTreasures 1`
  - 单文件版由 `export_single.py` 往 GUIDE_WORLD 注入 `basemap="data:image/webp;base64,..."`
- **GUIDE_ITEMS**：`{items:{id:{n:中文名,z:?,t:type,r:稀有度,v:value,e:类别?,f:?...}}, prefixesEn[], prefixesZh{}, modItems{}, modFreq{}}`（items 887 个，其中 165 水矢 / Water Bolt 由 specialTreasures 补入；`itemInfo(id)` 在 app.js 中包装）
- **GUIDE_CHESTS**：`{threshold:64, total:1284, empty:552, chests:[732 个]}`
  - 每个宝箱：`{id:"c<x>_<y>", x, y, it:[[itemId,count]...]（全部物品）, ct?:"locked_gold"|"locked_shadow"|locked_<biome>?, sl:[[label,count]...] 星标文字, ss:[score,...], s:?, l:★标签文字数组, lc/sc:文字填充/描边色, bg:[[itemId,count]...] 大宝石, bars:[[itemId,count]...] 矿锭/普通宝石/水晶碎块等材料}`
  - `c.sl` 存在表示特殊上锁宝箱；大宝石集合在 app.js 的 `BIG_GEM_IDS`。
  - 前端启动时把 `SEC.specialTreasures` 作为伪宝箱（`book:1`，id `book5321_1589`，x 5321,y 1589，it `[[165,1,0]]`，sl/l 为「水矢（Water Bolt）」）追加进 `chests` 副本，因此地图/搜索/详情有 733 个对象；`stats.chestsNonEmpty/chestsStarred` 不变，图层计数显示时各 +specialTreasures，组合导出 `chest:circle` 为 733。
- **GUIDE_STANDS**：`{total:35, stands:[{x,y,it:..., l:"套装名 + 饰品", set:...}]}`
- **GUIDE_SECRETS**：`{soulSkulls:[{x,y,r:[{zh,en,n,p,v,g?}...]}...14], hanging:[...8], embers:{pale:[{x,y}...30], radiant:[...25], astral:[...13]}, emberDecor:[...], decorHanging:[...], specialTreasures:[{id,x,y,name,item,itemName,itemEn,label,note,lc,sc}]（1 条：书架水矢 book5321_1589）}`
  - 悬挂骷髅 (3541,1442) 已含耐力容器奖励；灵魂奖励骷髅已合并进 soulSkulls。
  - `r[].g` = `'weapon'` / `'accessory'`，仅标记绿色骷髅/悬挂骷髅里的武器与饰品奖励（`build_data.py` 的 `SECRET_REWARD_GEAR`，已对照 0.20.1 源码）：三发猎枪 Boomstick（原版枪械）、亚伦保护石 AaronsProtectionStone（`Item.accessory = true`）、法兰短箭 FarronDart（魔法武器）、火焰壶 Firebomb（`Items/Weapons/Classless`，伤害 100 的可堆叠消耗投掷武器，×7）。
- **GUIDE_BOSSES**：`{eras:{PreHardmode:{zh:"肉前",shape:"circle"}, Hardmode:{zh:"肉后",shape:"square"}, SuperHardmode:{zh:"卓后",shape:"triangle"}, Unknown:{zh:"未知",shape:"unknown"}}, bosses:[85 个], dropSources:[2 个], dropMeta:{article,scope,source,mechanics,totals}, fullMeta:{title,scope,generatedAt,repo,commit,modVersion,counts,viaLegend,categoryLegend,omitted,notes,sourceFile,importedAt}}`
  - Boss 项：`{n, x, y, r, era, sh, c:[r,g,b] 圈色, s:[r,g,b] 描边色, k:key, man?, note?, drops?:[{src,srcEn,item,itemEn,n,how}...], fullDrops?:[{id,zh,en,era,cat,aliases,bags,notes,drops:[{item,name,nameEn,qty:[min,max],chance,via,ck,cond,src,bag}]}]}`
  - 完整掉落：80 个 Boss 圈 + 1 个 dropSource（机械骷髅王）带 `fullDrops`（四柱、撒旦军团无全表）；同一圈可含多组（斯洛格拉+盖波、夺心魔王幻象+阿卓迪斯），大蟒蛇两圈各挂各自的 bag 子集，先祖之灵两处圈都挂；总 486 条按目标展开为 498 条。`fullMeta.counts` = `{bosses:81, PreHardmode:29, Hardmode:23, SuperHardmode:29, drops:486, items:254}`，`fullMeta.modVersion` = `v0.16.4 + 0.20.1 补录`。李奥纳德（LeonhardPhase1）含追加的破碎月光（`ShatteredMoonlight`，direct，击败时投掷弹体 OnKill 对每名在场玩家 1 把）。
  - 85 = overlay 事件圈/手动圈 77（含 map_overrides 的 6 个手动圈）+ `content/extra_events.json` 额外 8（撒旦军团、火把神、四柱、猪龙鱼公爵、双子世吞）；其中 47 个 Boss 圈带 `drops`（46 条绑定里 WyvernMageShadow 与 WyvernMage 各 1 圈；同名多圈如黑骑士/黯骑士各自按 x/y 绑定）。
  - `dropSources`（搜索资料，无圈）：机械骷髅王 `search:true`（「不存在于此地图」）、悬挂骷髅地窖 (3541,1442) `search:false`。双子世吞已从 dropSources 移出，改为事件圈绑定。机械骷髅王额外带 `fullDrops`（3 条：崇高骨尘/返回药水/钢铁之冠）。
- **GUIDE_ROUTES**：`{tele:[[x,y]...89], pairs:[{a:teleIdx,b:teleIdx,w:"red"|"blue"|"green"|"yellow"}...45], singles:[1], stats:{teleporters,pairs,singles,shared}, wireMeta:{red:{zh,color},...}}`
  - 传送机 = tile 235（3×1 格）；两机共享同色连通电线即一对（`build_routes.py`）。
- **GUIDE_PLACES**：`{places:[{x,y,en,zh}...66]}`，英文名取自 mod M 地图小字 locationName，中文为机翻/整理；坐标是世界格中心。
- **GUIDE_HINTS**：`{hints:[{id,title,x,y,lx?,ly?,text,color:[r,g,b]}...3]}`
- **GUIDE_REGIONS**：`{regions:[]}`（**已删除，保持为空**；代码里仍残留 regions 分支/图层 key，属死路径，重构可清掉）

### content/*.json（人工维护，build_data.py 读取）

- `full_drops.json`：由 `tools/import_full_drops.py` 合并 `event-map-overlay/boss_drops.json` 快照（45 条）与 `content/full_drops_extra.json`（36 条，0.20.1 源码补录）生成，`{meta, entries:[81 条 {id,zh,en,era,cat,targets,bags,notes,triggers,drops}]}`；`targets` 显式写地图圈 `{k,x?,y?,bags?}` 或 `{source:SkeletronPrime}`，由 `build_data.py` 挂到 `fullDrops`。合并时应用 `overrides`（Death 的 `HerosCrestItem` 中文名统一为「英雄证章」）与 `append`（向快照已有条目追加掉落：LeonhardPhase1 → 破碎月光，`full_drops_extra.json` 的 `append` 由 `build_full_drops_extra.py` 生成）、按条目数重算 `meta.counts`/`title`，并在 `meta.omitted` 记录武器强化余烬（Pale/Radiant/Astral Ember）不逐条收录。重新导入后再跑 build_data + export_single。
- `boss_drops.json`：`{meta, bindings:[46 条 {k, x?, y?, sources:[{zh,en,how,drops:[[item,itemEn,n]...]}]}], sources:[2 条]}`。核心永久强化：崇高骨尘 12、元素瓶碎片 9（+双子世吞 1）、耐力容器 29（+悬挂骷髅 1）、灵魂容器 2（WyvernMage 7192,564 + WyvernMageShadow 6432,396）、英雄证章 1（Death 288,227）、世界符文 5（TorchGod ×1 + BlackKnight 3897,1419 ×4）。`build_data.py` 在 bosses 排序后按 `k`（+可选 x/y）把 drops/sources 展平成每个 boss 的 `drops[]` 和顶层 `dropSources[]`。
- `extra_events.json`：额外 Boss/事件圈，含猪龙鱼公爵 `{label:'猪龙鱼公爵', key:'DukeFishron', x:500, y:1000, radius:40, era:'Hardmode', note:'约 (500,1000)…手动标记'}`、双子世吞 `{label:'双子世吞', key:'TwinEoWFight', x:3245, y:1404, radius:40, era:'PreHardmode'}`（动态事件数据里 Npcs 为空被旧流程跳过，掉落绑定在 boss_drops.json）。
- `places.json`：66 处地名（`build_places.py` → data/places.js）。
- `hints.json`：3 条额外提示（`water_bolt` 文案说明已在宝藏视图标出并可搜索/点击）。
- `special_treasures.json`：地图直接放置的特殊宝藏（水矢书），`{items:[{id:'book5321_1589',x:5321,y:1589,name:'书架上的水矢书',item:165,itemName:'水矢',itemEn:'Water Bolt',label:'水矢（Water Bolt）',note,lc,sc}]}`；`build_data.py` 写入 `GUIDE_SECRETS.specialTreasures` 与 `stats.specialTreasures`，前端当伪宝箱渲染（蓝色书本图标 `drawBookIcon` + ★ 标签，搜索分组「物品 → 书架水矢」，详情 chip「书架水矢（等同于宝藏）」）。
- `curation.json` / `mod_items.json`：物品中文名/类型修正补充。

---

## 4. 前端架构（js/app.js 单体 IIFE）

- 顶部读 `window.GUIDE_*`，缺关键数据时直接显示错误。全局工具：`clamp`、`esc`、`rgb/rgba`、`FONT`、`WIDTH=8400`、`HEIGHT=2400`。
- 状态：`cam{x,y,zoom}`、`viewW/viewH/dpr`、`layers`、`VIEW_MODE`、`state{selected,hover,clickPos,search}`；绘制时全局 `hits[]`（可点击区域）、`placed[]`（已占用文字包围盒）、`placeDrawn`。
- 视口坐标：`sx = worldX * z + ox`，`ox = viewW/2 - cam.x*z`（y 同理）；底图 `drawImage(basemap, ox, oy, WIDTH*z, HEIGHT*z)`。
- **渲染管线 `draw()` 顺序**（约 line 840 起）：
  1. 清屏 + 底图 → 2. `teleMode` 时画 `drawRouteOverlay`（红/蓝/绿/黄电线连线 + 传送机圈）→ 3. regions（已无数据）→ 4. **地名水印** → 5. Boss 圈（肉前圆/肉后方/卓后三角/未知虚线）→ 6. 宝箱图标（含 `drawChestIcon`、上锁环境箱、高亮 chestHi；`book:1` 伪宝箱用 `drawBookIcon` 蓝色书本图标）→ 7. 盔甲架图标 → 8. 隐藏要素（绿色骷髅头/悬挂骷髅/余烬图标）→ 9. 额外提示（hint 圆点）→ 10. 文字标签（hint、盔甲架、**骷髅武器/饰品自动标签（`placeLabelBest`，先于宝箱标签落位）**、宝箱 ★/材料、其余骷髅战利品、余烬名、Boss 名+掉落行；全部走碰撞避让）→ 11. 选中高亮/点击坐标 → 12. 更新 `#zoomPct`、`drawMinimap()`。
- **碰撞避让工具**：`overlapRect`、`collides(r,pad)`、`overlapArea`、`inView(r)`（要求完整落在视口内）、`placeLabel(cands,w,h)`（返回首个不碰撞位置）、`placeLabelBest(cands,w,h)`（选重叠面积最小的候选，允许部分重叠但不丢标签）。候选点按优先级尝试（右/左/上/下，带距离惩罚）。
- **LOD 缩放阈值**：★重要宝藏 ≥42%、宝箱图标 ≥28%、材料/宝石/矿锭名称 ≥55%、盔甲架图标 ≥26%/名称 ≥36%、骷髅战利品 ≥36%、余烬名 ≥40%、Boss 标签 ≥34%、hint ≥20%、传送机 overlay 常显。
- **绿色骷髅/悬挂骷髅战利品标签**：缩放 ≥36% 时，`r[].g` 为 weapon/accessory 的奖励（当前 4 处：三发猎枪 (3790,896)、亚伦保护石 (4085,908)、法兰短箭 (4233,985)、火焰壶×7 (4170,1333)）由 `skullGearRewards(mk)` 取出，在宝箱标签之前用 `placeLabelBest` 强制落位（绿框浅绿字，带 `kind:'secret'` rect 命中框，可点开详情），不再被宝箱标签挤掉；详情 `rewardBlock` 给这类奖励加「武器」/「饰品」chip。其余骷髅/悬挂骷髅奖励仍走原先的严格 `placeLabel` 尽力标注。
- UI：`#topbar`（品牌 + 搜索框 + 截图按钮组）/`#sidebar`（`#layersBody` 动态生成：显示模式 + 图层 + 地名不透明度滑块 + `#legend` + 小地图 + 缩放条）/`#stage`（canvas+tooltip+toast）/`#details`（右侧详情/搜索/区域/宝箱详情）/`#shotModal`（导出进度弹窗）。
- 事件绑定集中在 `bindEvents()`（约 line 2186）；键盘：`/` 聚焦搜索、Esc 关闭弹窗/清选中、`+`/`-` 缩放、`0` 全图、方向键平移。
- 复制到剪贴板等用临时 textarea + `execCommand('copy')`（兼容 file://）。

### 视图模式（四选一，localStorage key `redcloud-guide-view-v1`）

`treasure` 宝藏视图（★装备/大宝石/全部宝箱/盔甲架/隐藏要素/余烬）· `mats` 仅材料视图（只画含材料箱，标签=矿锭/普通宝石/水晶碎块/灵魂，不含大宝石）· `tele` 传送机视图（底图+传送机对）· `flow` 流程视图（Boss 圈+掉落物+地名+额外提示）。
旧值 `normal→treasure`、`routes→tele` 自动迁移（`MODE_ALIASES`）。**另有一个仅供导出用的 combo 模式**（不是 UI 视图）：`EXPORT_KIND='combo'` 时 `draw()` 里 `treasureMode=true` 且宝箱标签同时拼 ★/大宝石 + 材料/灵魂行。
- `LAYER_MODES` 控制各图层行在当前视图是否显示；`DEFAULT_LAYERS` 大多 true；`layers` 存 `redcloud-guide-layers-v2`。
- 地名透明度：`redcloud-guide-place-alpha-v1`，默认 `PLACE_ALPHA_DEFAULT=0.62`，范围 0.15–0.95，滑块在「标注 → 地名」下方（仅流程视图渲染），`input` 事件实时改色重绘。

### 重要功能与已做决策

1. **宝箱详情统一**：`chestDetailsHtml(c)` 在宝藏视图和仅材料视图下**完全一致**，始终显示 ★ 重要宝藏（含灵魂）、大宝石、矿锭/普通宝石/水晶碎块、XX之魂、全部物品表格、上锁环境箱说明与备注；不再按视图隐藏材料。
2. **Boss 掉落物**：核心层 `bossDropSummary(b)` 生成「掉落：…」短串，`bossDropTableHtml` 渲染详情核心表（核心永久强化 = 崇高骨尘 / 元素瓶碎片 / 耐力容器 / 灵魂容器（WyvernMage + WyvernMageShadow）/ 英雄证章（Death）/ 世界符文（TorchGod ×1 + BlackKnight 3897 ×4）；`coreOrder` 含 `SoulVessel`/`HerosCrestItem` 以便 `掉落:灵魂容器` 等搜索把核心行排前）。完整层：`fullDropsTableHtml(groups)` 在 Boss 与 dropSource 详情渲染「全部掉落物（完整总表 · 专家 + 失火者/受诅咒）」（`.fd-*` 样式：分组标题/数量/概率/via 标签/条件/英文名与内部名，行 title 为源码位置，脚注口径与未收录项）；`bossFullDropExtra(b)` 生成流程视图第二行「另有：前 3 个 + 等 N 项」（`pct>=55` 才显示，无核心掉落时前缀改「掉落：」，高度计入避让与命中框）。候选只保留高优先级条目并按 `FD_EXTRA_PERM`（元素瓶碎片/耐力容器/灵魂容器/崇高骨尘/英雄证章/世界符文/3 种永久药水）→ `FD_EXTRA_WEAPON`（武器）→ `FD_EXTRA_SETS`（套装合并：葛温套装/柳钉皮套装/红布套装、眼球伞）→ `FD_EXTRA_ACC`（饰品）→ `FD_EXTRA_TOOL`（工具）排序，同类按数据顺序取前 3；核心项、普通药水/消耗品/钱币/魂币/魂类（含 ConsumableSoul 无名战士之魂、骄傲骑士之魂）、时装（DreadWraith 的骷髅王面具/威尔套/神秘披风/山羊坐骑、忍者套/英雄套、mod 面具、众神之目）、宠物/坐骑、纪念章/lore/材料（深渊之火、诅咒魂、白蓝红/魅钛矿、人性、星光碎片、Lifegem/Radiant Lifegem 等）不进入「另有」行；详情页「完整总表」仍保留全部条目；`tipHtml` 追加「完整掉落：N 条 · M 种物品」。搜索由 `buildFullDropIndex()/pushFullDrops()` 汇总完整掉落：匹配中文名/英文名/内部名（含命名空间），按 精确>前缀>包含>内部名 排序，结果组「Boss 掉落物（完整总表）」（一般最多 40 条）；前缀 `掉落:xxx` / `drop:xxx` / `boss掉落:xxx` 只搜完整掉落总表（空关键词列出全部 486 条）。`dropSources` 中 `search!==false` 的仍出「Boss 掉落物（无事件圈 / 额外来源）」结果；选中 dropnote 自动切流程视图定位。
3. **地名水印（已按用户要求多次迭代，务必保持）**：
   - 字号**相对世界坐标固定**：`PLACE_WORLD_FS = 45` 世界格 → 屏幕字号 `fsP = zoom * 45`，**没有 min/max clamp**；`fsP < 0.4` 跳过。
   - **世界坐标一次性布局** `buildPlaceLayout()`（约 line 695）：`ctx.font='900 45px FONT'` 量每条实际宽度 w、h=FS*1.04；按"身边空旷度 gap"降序排优先级（孤立地名留原位，拥挤的让位）；候选偏移列 `(0,0),(0,±1.06h),(±0.28w,±1.06h)...最多 4 行 + 水平 0.28w`；每个候选先 clamp 中心使文字包围盒完全落在 `[0..8400]×[0..2400]` 内（`limX = min(WIDTH,w)/2, limY = min(HEIGHT,h)/2`）；与已放置矩形的 padding 为 PADX=6、PADY=3；若所有候选最小重叠仍 > 展开面积 30% 则 `hidden=true`（当前数据 66 条全部可显示，0 重叠，12 条自动移位，最大位移 ~177 格是左边缘「纳迪尔的巢穴·巫妖之王」为贴边内收）。布局缓存 `placeLayout`（缩放无关，避免缩放时抖动）。
   - 绘制：`strokeStyle rgba(0,0,0, min(0.6, alpha*0.45))`、`fillStyle rgba(255,238,205, alpha)`、`lineWidth max(0.6, fsP*0.05)`；`textAlign center / baseline middle`；不参与点击命中（`hits` 无地名），搜索仍可定位（flyTo 0.5）。
   - 图层名「地名（半透明水印，自动避让）」；图例/流程视图说明写清「随地图缩放、不随窗口字号变化，自动错开不重叠并限制在地图范围内，可拖滑块调不透明度」。
4. **两个区域名已删**：`content/regions.json`=`{"regions":[]}`、`data/regions.js`=`window.GUIDE_REGIONS={"regions":[]};`；图层栏不再有「区域名」行；文案中已去掉「区域名」。代码里 `REG.regions` 循环、`LAYER_MODES.regions`、`DEFAULT_LAYERS.regions`、搜索 region 分支仍在但永不命中（可清理）。
5. **三个整图 PNG 导出**（用户称为「截图」）：
   - 顶栏右侧按钮：`#shotFlow`「⬇ 流程视图」、`#shotFlowTele`「⬇ 流程+传送机」、`#shotCombo`「⬇ 宝藏+材料」。
   - 渲染：`renderExportCanvas(kind)`（约 line 2448）把全局 `ctx/cam/viewW/viewH/dpr/VIEW_MODE/layers/state.selected/clickPos` 临时替换为离屏 canvas（`WIDTH×HEIGHT = 8400×2400`，`zoom=1`，`dpr=1`），设 `EXPORT_ACTIVE=true`、`EXPORT_KIND=kind`，调正常 `draw()`，记录 `hits` 统计与 `placeLabels=placeDrawn`，`finally` 里完整恢复并 `dirty=true; ensureFrame()`（不改用户当前视图/图层状态）。
     - `flow`：`VIEW_MODE='flow'`，bosses/era*/places=true，hints=false（不含额外提示）。
     - `flowtele`：同 flow，但 `EXPORT_KIND='flowtele'` 让 `draw()` 里 `teleMode=true`，叠加传送机 overlay；hints=false。
     - `combo`：`VIEW_MODE='treasure'` + `EXPORT_KIND='combo'`（`comboMode`），隐藏 flow 图层，开启全部 treasure 图层；宝箱标签拼 ★/大宝石 + 材料/灵魂；hints=false；`placeLabels=0`。
     - 导出时宝箱文字标签不做「贴近视口边缘 24px 跳过」的过滤（`!EXPORT_ACTIVE && ...`）。
   - **导出 UI（fix 后）**：`exportMapPng(kind)` 立即打开 `#shotModal` 进度面板，三步：① 准备离屏画布 ② 正在绘制整图 ③ 正在编码 PNG（带 `setInterval` 更新已用秒数，提示约 7–10 秒）→ 完成后显示结果面板：文件名、`8400×2400 像素 · X MB · 用时 X 秒`、已绘制统计；两个链接：`#shotSave`（`<a download href=blob>`「⬇ 保存 PNG」）、`#shotOpen`（`target=_blank`「在新标签页打开图片」）。**绝不自动 `a.click()`**。关闭：✕ / 点遮罩 / Esc → `closeShotModal()` 释放 blob URL 并恢复按钮。
   - 期间导出一个 `8400×2400` PNG 实测约 7–9 MB，`toBlob('image/png')` 编码约 7–8 秒（后续同会话可能 1 秒左右）；渲染本身仅几十~一百多 ms。JPEG/WebP 编码也没快多少（4.6–7.2s），所以保留 PNG。
   - 文件名：`redcloud-flow-YYYYMMDD-HHMMSS.png` / `redcloud-flow-tele-…` / `redcloud-treasure-mats-…`。
   - 当前导出结果统计（验证基准）：flow = boss:circle 85、boss:rect 85、placeLabels 66；flowtele 同上 + 45 组传送机；combo = chest:circle 733（732 宝箱 + 水矢伪宝箱）、chest:rect 507、stand:circle 35、stand:rect 34、secret:circle 22、secret:rect 11、ember:circle 68、ember:rect 62。
   - `exportPreview(kind, w, crop?)` 调试接口可渲染并返回缩小 JPEG dataURL（可裁剪切图检查），**验证导出外观请用它，不要点保存/打开链接**。
6. **搜索**：`#searchInput` 实时搜索（90ms 防抖）物品（中/英/前缀，含特殊宝藏：书架水矢结果分组「物品 → 书架水矢」，点击选中伪宝箱并 flyTo；每个物品最多列出 24 个含该物品的宝箱、物品行总上限 120、结果总上限 160；超出时显示「还有 N 箱未列出」提示，并可输入 `c<X>_<Y>` 直接定位宝箱——例：叶绿锭共 11 箱，旧版只列前 5 箱导致 (4845,1345) 找不到，现已全部列出）、Boss 完整掉落物（`掉落:`/`drop:` 前缀只搜掉落）、Boss（名/关键词/核心掉落物，含基础搜索匹配完整总表）、套装/盔甲架、区域（已空）、地名、额外提示、坐标 `x,y`；结果 `#searchResults .sr-item`；回车激活第一项，`activateEntry` 按类型选中并 flyTo（boss 0.8、place 0.5、chest 1.05；dropnote 有坐标才飞；place 自动切 flow）。
7. **调试接口 `window.__guide`**（约 line 2608）：`cam, state, layers, flyTo, zoomAt, fitAll, getHits(), basemapReady(), getChestById(id), getStandById(id), getView(), getPlaceLayout(), getPlaceAlpha(), getExportSummary(kind), _renderExportCanvas(kind), exportPreview(kind,w,crop)`。
8. **绿色骷髅头/悬挂骷髅的武器·饰品自动展示**：骷髅奖励中属于武器/饰品的条目（`secrets.js` 里 `r[].g`）在宝藏视图缩放 ≥36% 时自动在图标旁标出，优先于宝箱标签布局（`placeLabelBest`，不会被挤掉）；图例、图层 tip 与详情 chip 已同步说明。点击该标签直接打开骷髅详情，悬停/详情仍显示全部奖励。

---

## 5. 本地验证方法（浏览器）

内置浏览器工具：先按系统提示加载 skill `browser-use:control-in-app-browser`（**每次上下文压缩/新窗口后需重新加载，否则报 SKILL_REQUIRED**；若 loaded 但工具不在列表，用 `tool_search({query:"mcp_browser",top_k:1})`，或直接 `await tools.mcp_browser({action,input})` in `run_code`）。

推荐流程（PowerShell 后台 + 内置浏览器）：

```
1) 后台启动：
   python -X utf8 -m http.server 8765 --bind 127.0.0.1 --directory "redcloud-guide"
   （run_in_background:true，记得存 taskId）
2) 等 0.8–1s 再 open_tab（太快会 ERR_CONNECTION_REFUSED）：
   tools.mcp_browser({action:"open_tab", input:{url:"http://127.0.0.1:8765/index.html?t=xxx"}})
3) run_script 程序（String.raw，无模板反引号）：
   const page = await browser.page();
   await page.waitForSelector(...); sleep(ms); page.locator(...).click()/fill();
   const info = await page.evaluate(() => ({...只读...}));
   await page.screenshot();  // 需要视觉证据时
   return JSON;
4) 检查控制台：tools.mcp_browser({action:"query", input:{kind:"console", levels:["warn","error"]}})
5) 收尾：close_tab {tabId}；task_stop {task_id}
```

注意事项 / 坑：
- `page.evaluate` 只支持 http/https 页面、单次 10s、返回 ≤256 KiB；`run_script` 返回值 >64 KiB 会被截断成 `valueCut` 且没有 `value`（大预览图要分段读：先存 `window.__pv`，再在后续 run_script 里分片 slice）。
- `run_script` 程序内可用 `browser, page, sleep, state`；`run_code` 外层无定时器。**一个 run_script 只做一个子目标，避免多段等待。**
- `page.mouse`/`keyboard` 是真实输入；键盘快捷键在焦点位于 input 时会被忽略（搜索后要按等号缩放，请用 `#zoomIn` 按钮点击或先点非输入区）。`0` 回全图、`+`/`-` 缩放、`Escape` 关弹窗/取消选中。
- **不要把浏览器窗口里的下载 / 新标签页链接点下去**（用户会看到并被打扰）；导出验证用 `__guide.exportPreview` + `getExportSummary`，关闭结果弹窗用 `#shotClose` 可以（不触发下载）。
- 临时文件清理：只允许**单条顶层** `rm "<字面路径>"`（走 mavis-trash）；PowerShell `Remove-Item` 会被安全策略拒绝。测试期间生成的 b64/jpg 预览文件务必删掉。`export/` 里的 PNG 是用户自己导出的，别删。
- 改完 app.js 后 `node --check js\app.js` 必跑；改 UI/CSS 后截图核对布局（focus：左侧图层栏不溢出、弹窗在窄屏 1060px 下隐藏 `.shot-title`）。

### 历史 bug 与教训（别重犯）
- **严格模式作用域陷阱**：导出完成回调 `finish()` 引用了内层 `setTimeout` 回调里 `var` 声明的 `t0/off/summary`，抛出 ReferenceError，导致面板永远停在"正在编码 PNG"。现在这些变量都声明在 `exportMapPng()` 作用域并在回调中赋值；回调内包 `try/catch → exportFail`。以后写异步回调一定注意 `var` 作用域，`'use strict'` 下未声明变量会直接抛错。
- **自动下载**：无用户手势的 `a.click()` 在 Chrome/内嵌浏览器里可能被拦截或弹窗骚扰用户；现在完全交给用户点「保存 PNG」。
- **地图边缘矩形钳制写成 `Math.max(0, WIDTH - w)/2`** 曾让所有地名挤到地图中心、几乎全部被判定重叠隐藏；正确是 `Math.min(WIDTH, w)/2`（只做半宽）。
- 中文内容在 PowerShell 5.1 里 `Get-Content` 默认按 GBK 读 UTF-8 会乱码——读文件用 `tools.read`（`data.content`），不要用 `Get-Content` 看中文。
- `tools.*` 的 `grep` pattern 是正则：`[\.ly-row input[type=…]` 里 `[` 要转义或用 `literal=true`。
- 批量 `edit` 失败时看 `r.isError` / `r.output`；对同一文件多次修改按顺序串行；编辑前先 `read`，避免 write 被"文件已被改过"拒绝（`data/regions.js` 曾因此写失败，需先读再写）。

---

## 6. 如果要做"重构版"：保留 vs 可改

### 必须保留的事实与口径
- 世界尺寸 8400×2400、格坐标即底图像素坐标；底图来源 `tools/versions/1.7.11/basemap.png`（TerraMap 导出）；页面用 `assets/basemap.png` 或无损 WebP。
- 数据口径：Boss 圈 85（overlay 77 + extra_events 8，含双子世吞 (3245,1404) 与猪龙鱼公爵 (500,1000)）；核心掉落只按专家+失火者/受诅咒 + 火把神(×1)/黑骑士入侵(×4)世界符文，全打满合计 崇高骨尘 12、元素瓶碎片 9（+双子世吞事件 1＝10）、耐力容器 29（+悬挂骷髅 1＝30）、灵魂容器 2（飞龙法师与卓后飞龙法师各 1）、英雄证章 1（死神）、世界符文 5；机械骷髅王不画圈仅搜索资料。完整掉落总表：81 个 Boss/精英、486 条掉落、254 种物品（overlay 快照 v0.16.4 + 0.20.1 源码补录 36 条 + 李奥纳德破碎月光 1 条，测试版冒险地图 + 专家 + 魂模式；石巨人按 OrnsmoughBag 收录；四柱与撒旦军团不收录；武器强化余烬不逐条收录），详情全表、流程视图 55%+ 显示「另有」行、搜索可直接查掉落物或 `掉落:` 前缀。仓库/宝箱之外的水矢书 (5321,1589) 以伪宝箱在宝藏视图标出（蓝色书本图标 + ★ 标签，可搜索/点击）。
- 交互偏好：四视图（宝藏/仅材料/传送机/流程）；流程视图地名=半透明水印、world-fixed 字号、自动避让不重叠、不超出地图、可拖透明度滑块（默认 62%）；宝箱详情两视图完全一致显示全部物品；顶部搜索覆盖物品/Boss/掉落物/地名/提示/坐标；三个整图导出按钮（流程、流程+传送机、宝藏+材料合并），无自动下载，进度面板 + 手动保存。
- 不新增其他掉落物地图标记；不恢复区域名。
- 单文件离线版要求：无外部网络资源、无文件夹依赖，双击 HTML 即可用（file:// 下 canvas 读取 basemap 需注意：单文件版 basemap 是 data URI，不涉及跨域）。
- 浏览器/下载弹窗红线（见第 0 节）。

### 可重构/优化方向（非必须）
- `js/app.js` 130 KB 单文件 IIFE：可拆模块（state / camera / render-layers / labels / search / details / export），但注意大量闭包依赖全局 `ctx/hits/placed/layers/cam/VIEW_MODE`；保持无构建/零依赖或给简单打包方案。
- 清掉 regions 死代码（数据、hit-test、详情、搜索 group、图层 key、legend 文案）。
- 导出编码 7–10 秒：可研究分块/OffscreenCanvas/Web Worker 或 WebP/JPEG 选项；需保留进度提示与手动保存。
- 合并导出里 732 个宝箱只有 506 个文字标签落位（其余因密集避让未显示）；可考虑只显示 ★/重要箱，或按缩放分级。
- 可给导出图加标题/图例/比例尺（目前纯地图无 UI 装饰，用户未要求）。

---

## 7. 快速自检清单（改完必做）
- [ ] `node --check js\app.js` 通过
- [ ] `python -X utf8 tools\export_single.py` 成功（~2.53 MB，无断言失败）
- [ ] 本地打开 `index.html`：流程视图无区域名、无 console error；地名水印不重叠不越界；滑块可调且刷新持久
- [ ] 宝藏/仅材料视图点同一个宝箱详情，内容一致且物品齐全
- [ ] 搜索「崇高骨尘」「猪龙鱼公爵」「机械骷髅王」「耐力容器」「灵魂容器」「英雄证章」「世界符文」「水矢」结果符合第 4.2 节；水矢结果点击后应在宝藏视图定位到蓝色书本图标与「★ 水矢（Water Bolt）」标签
- [ ] 三个截图按钮：进度弹窗立即出现、最终显示结果面板（**不点保存/打开链接**）；若改导出代码，用 `__guide.getExportSummary` 核对 hits 基准（见第 4.5 节）
- [ ] 关闭 tab、停止后台 server、删除临时预览文件；不留下未清理的临时文件
---

## 8. 版本对应：0.16.4 正式版源码 vs 本地 0.20.1 测试版（2026-12-28 核实）

- **0.16.4 正式版源码存在**：`timhjersted/tsorcRevamp` 的 **分支 `0.16.4`**（commit `fa71515`，2026-08-25T21:40:16Z，提交说明 “Updated description and published 0.16.4 update to Steam”，`build.txt` 里 `version = 0.16.4`）。
- **tsorcDownload 只是成品发布仓库**（tmod / wld / changelog 等，无源码）。0.16.4 的发布提交是 `74394b8`（2026-08-26T03:00:21Z “Mod update 0.16.4”），根目录有 `tsorcRevamp.tmod`（38,160,738 B）、`the-story-of-red-cloud.wld`、`the-story-of-red-cloud-xelvaa-remix.wld` 等。注意 `blob/1.4.4/tsorcRevamp.tmod` 这种分支链接现在指向 0.19.7（417be34，2026-10-07），不是 0.16.4；0.16.4 要用 commit 固定链接：`https://github.com/timhjersted/tsorcDownload/blob/74394b8/tsorcRevamp.tmod`。
- **标签 `v0.16.4` 是错的**：GitHub 与本地 clone 的 `v0.16.4` 都指向 `cca508d`（2026-12-15 “2 language comments”），该提交的 `build.txt` 是 `version = 0.20.1`。别 checkout tag `v0.16.4` 当 0.16.4 用。
- 本地 clone（`tsorcRevamp-1.4.4-tracked`，origin `Zeodexic/tsorcRevamp`，GitHub 重定向到 `timhjersted/tsorcRevamp` 同一仓库）只有 `1.4.4-tracked` 分支（HEAD `ca0cf62`，0.20.1，2026-12-25）。真 0.16.4 分支与 0.20.1 已分叉：compare 显示 1.4.4-tracked 领先 630 个提交、落后 13 个，300+ 文件变动（含 Massacre→Feral Beast 等重命名、新内容）。**基于 0.16.4 的攻略数据不要从 0.20.1 抽取**，应拉 0.16.4 分支并把 `tools/build_data.py` 的 `REPO` 指到它重新构建。
- 获取方式（已验证 `git ls-remote` 可直连）：
```powershell
cd "external\tsorcRevamp-1.4.4-tracked"
git fetch https://github.com/timhjersted/tsorcRevamp.git 0.16.4:0.16.4
git worktree add "..\tsorcRevamp-0.16.4" 0.16.4
# 校验：..\tsorcRevamp-0.16.4\build.txt 应为 version = 0.16.4
```
  或 ZIP：`https://github.com/timhjersted/tsorcRevamp/archive/refs/heads/0.16.4.zip`。
- 0.16.4 发布包里同时有经典世界 `the-story-of-red-cloud.wld` 和 Xelvaa Remix 世界 `the-story-of-red-cloud-xelvaa-remix.wld`；做重构版前先确认底图对应哪张 wld（否则地名/宝箱/事件圈坐标会错位）；旧 1.6.87 参考底图文件已删除。

---

## 9. 2026-12-31 更新：搜索完整性 + 点击点最近目标 + 地图版本切换（1.6.87 / 1.7.11）

### 9.1 搜索完整性（js/app.js doSearch）
- 精确匹配（中/英文完整物品名，rank 0）进入 **exactMode**：不再受单物品 24 箱 / 总 120 行 / 10 物品限制，列出该物品**全部**宝箱与盔甲架，并先显示一条「精确匹配「…」：完整列出每一处宝箱与盔甲架」范围行（含物品数 / 宝箱数 / 盔甲架数）。非精确的多物品模糊查询保留每项 24 箱 / 前 10 个物品的限流，但顶部显示「匹配 N 个物品，共 M 个宝箱 · K 个盔甲架」+ 提示输入完整物品名，未列出物品/箱子处追加「还有 N …未列出」行。结果总上限：exactMode 1200 行，其它 220 行。
- 实测（1.6.87）：强效治疗药水 106 箱 + 5 盔甲架全部列出（112 行含范围行，无截断提示）；叶绿锭 11 箱（含 (4845,1345)）；狩猎药水 23 箱全部；「药水」匹配 45 个物品 / 共 1001 箱，列出前 10 个并提示输入完整名。

### 9.2 点击点最近目标（侧栏「最近距离」面板）
- 侧栏图层下方新增折叠面板 `#nearPanel`：地图上单击设置起点（沿用 `state.clickPos`，Esc 清除、再点改点），下拉选择类别（全部物品 / 武器 / 饰品 / 护甲 / 工具 / 盾牌 / 靴子 / 钩爪 / 药水 / 食物 / Boss 召唤物 / 事件召唤物 / 召唤物 / 坐骑 / 永久强化 / 钥匙 / 灵魂 / 时装 / 材料 / 余烬 / 绿色骷髅+悬挂骷髅 / 盔甲架），可选输入物品名筛选。计算所有宝箱（c.it）、盔甲架（st.it）、骷髅/余烬（secretMarkers）的欧氏格距，升序显示最近 16 处（含目标物品、来源、坐标、距离），点击条目定位并选中。
- 地图上从点击点向最近目标画金色虚线、目标圈与「最近 N 格」标签（导出渲染时跳过）。分类逻辑：`itemMatchesNear` 用 itemInfo().e / .t / .mat；`computeNear(pt, cat, flt)` 可在 `__guide` 调试（另有 `setNearCat` / `setNearFilter` / `near`）。

### 9.3 地图版本切换（新世界 1.7.11 + 兼容旧 1.6.87）
- 新世界解析：`tools/build_world_variant.py --version 1.7.11 --wld "…\tModLoader\Worlds\the-story-of-red-cloud.1.7.11.wld" --basemap` 产出 `tools/versions/1.7.11/`（chests/entities/tiles/secrets/embers/circuits/routes/basemap/source）。世界 8400×2400，rev 22260，世界名 The Story of Red Cloud 1.7.11；模组版本仍按 0.20.1（不重拉源码）。
- 1.7.11 相对 1.6.87 差异：宝箱总数 1284 / 非空 749 → 合并后 732；宝箱新增 (5094,1117) 替换 (5093,1117)（断钢剑+迪朗达尔+神圣连弩+永恒之枪+叶绿镐+神圣兜帽，复制箱合并）；(4188,1180)、(5642,1363)、(6207,366) 物品变化；盔甲架 35 个，2 个右移 1 格：(5086→5087,1119)、(5088→5089,1119)；绿色骷髅 14、悬挂 8 不变；余烬 pale 30→32、radiant 25→25、astral 13→14（共 68→71）；传送机 89 / 45 对 / 1 单不变；地形/装饰有大量修改，底图改用自渲染 `assets/basemap_1711.png`（2.57 MB）。
- 构建命令（新版变体；默认 1.6.87 的 data/*.js 不变）：
  `python -X utf8 redcloud-guide\tools\build_data.py --raw-dir redcloud-guide\tools\versions\1.7.11 --map-png redcloud-guide\tools\versions\1.7.11\basemap.png --variant 1.7.11 --routes-json redcloud-guide\tools\versions\1.7.11\routes.json --title "The Story of Red Cloud 1.7.11" --basemap-name basemap_1711.png`
  输出 `data/version-1711.js`（`window.GUIDE_VARIANTS["1.7.11"] = {world, chests, stands, secrets, routes}`）与 `assets/basemap_1711.png`；items/bosses/regions/hints/places 共用。
- 前端：`index.html` 顶部栏新增 `#worldVer` 下拉（地图 1.6.87 / 地图 1.7.11），并引入 `data/version-1711.js`；`js/app.js` 顶部从 localStorage `redcloud-guide-world-ver-v1`（或 URL `?ver=`）选择版本并替换 W/CH/ST/SEC/RT 后再派生所有结构；切换即保存并 reload（localStorage 不可用时改用 `?ver=`）。标题/文档标题、底图、图层计数、搜索、最近距离均随版本切换。
- 单文件导出 `tools/export_single.py`：自动内联 `data/version-*.js`，并对其中的 `assets/basemap*.png` 逐个转无损 WebP data URI 内嵌；当前单文件约 4.71 MB（含两套底图），file:// 双击可用、版本切换正常。
- 导出基准（`__guide.getExportSummary`）：flow / flowtele 两版本均 `boss:circle 85 / boss:rect 85 / placeLabels 66`；combo 1.6.87 `chest:circle 733 / chest:rect 507 / stand:circle 35 / stand:rect 34 / secret:circle 22 / secret:rect 11 / ember:circle 68 / ember:rect 62`；combo 1.7.11 除 `ember:circle 71 / ember:rect 65` 外相同。

### 9.4 本轮验证
- `node --check`：app.js、data/version-1711.js 通过；`export_single.py` 通过且断言无外部引用。
- 浏览器实测（本地 http server 8765 + 离线单文件 file://）：搜索 3 个用例符合上面数字；点击地图后各分类最近结果数量（全部 767、药水 554、武器 270、材料 130、余烬 68/71、骷髅 22、盔甲架 35）且距离升序；点击最近条目能选中并打开详情；1.6.87↔1.7.11 切换后标题/底图/余烬计数/宝箱移动与导出摘要均正确；两个页面 console 0 error/warn。


---

## 10. 2026-12-31 更新：统一大宝石命名 + 补全原版 Boss 额外掉落（模组重写的宝藏袋）

### 10.1 命名统一（地图宝箱与 Boss 掉落同物同名）
- 采用 `tools/ref/items_zh.json` 口径：LargeAmethyst 大紫晶、LargeTopaz 大黄玉、LargeSapphire 大蓝玉、LargeEmerald 大翡翠、LargeRuby 大红玉、LargeDiamond 大钻石、LargeAmber 大琥珀。
- `tools/import_full_drops.py` 增加全局规范名映射（对全部条目生效）；`tools/build_full_drops_extra.py` 的 VANILLA 表同步修正并补全新增物品中文名。旧名 `大红宝石` / `大蓝宝石` 已从 content/data 中清除（TheMachine 的大红玉×2 与地图大红玉同名；FireFiendMarilith / Witchking 的大蓝玉同名）。

### 10.2 原版 Boss 额外掉落补全（源码依据 BossBagEdits.cs）
- 确认 `Content/Items/VanillaItems/BossBagEdits.cs` 对 9 个原版 Boss 的宝藏袋先 `RemoveWhere(_=>true)` 再整表重建，`BossBag.cs#VanillaBossBag` 再叠加 AssignedBossExtras / HardmodeBossBags 返回药水 / AddedBossBagLoot；因此这些袋的最终内容是源码可核验的完整清单，旧口径「原版袋基础内容未收录」不再适用于这 9 个袋。
- 本轮补全：机械骷髅王（大红玉×1、神圣锭 15–30、恐惧之魂 25–40、机械电池片、机械骷髅王面具 1/7；CrestOfSteel 仍在）；月亮领主（大紫晶×1、重力球、可疑触手、天界星盘 LongRainbowTrailWings、全部月总武器、传送枪、夜明矿 140–180、彩虹猫矿车、月亮领主面具 1/7）；史莱姆王（固化机/史莱姆钩/枪/法杖/皇家凝胶/面具）；蜂后（蜂蜡/养蜂人/蜂膝弓/蜜蜂枪/蜜蜂手榴弹/蜂窝/蜂巢魔棒/蜜蜂三件/花蜜/涂蜜护目镜/瓶装蜂蜜/蜂巢背包/蜂王面具）；血肉墙（Badger的帽子/恶魔之心/神锤/四徽章/毁灭刃/发条式突击步枪/激光步枪/鞭炮/血肉墙面具）；史莱姆女王（闪耀史莱姆气球/挥发明胶/水晶刺客三件/明胶女式鞍/失谐钩爪/刃杖/纪念章）；世纪之花（神庙钥匙/榴弹发射器/火箭一型/各武器/面具；生命之魂袋内 15–20 + Added 30）；光之女皇（星星吉他/夜光/日暮/星光/万花筒/女皇之翼/七彩染料/彩虹光标/翱翔徽章/面具）；猪龙鱼公爵（暴风雨法杖/利刃台风/泡泡枪/海啸/猪龙鱼之翼/虾松露/面具）。克苏鲁之眼袋确认为空袋（complete=true）。
- 新增机制：`content/full_drops_extra.json` 的 `append` 支持 `completeBags` / `notes` / `addNotes` 字段，由 import 脚本应用到快照条目；`full_drops.json` counts 变为 81 Boss / 581 条 / 343 物品（`data/bosses.js` 中 593 条含 target 展开）。
- 仍未收录（meta.omitted 已更新）：未被模组重写的 4 个原版袋（克苏鲁之脑、世界吞噬者、毁灭者、骷髅王）的原版基础内容；四柱与撒旦军团；大师遗物；非专家专属分支；通用 Dark Soul 掉币；武器强化余烬。

### 10.3 数据流与验证
- 生成流程：`python -X utf8 redcloud-guide\tools\build_full_drops_extra.py` → `python -X utf8 redcloud-guide\tools\import_full_drops.py` → `python -X utf8 redcloud-guide\tools\build_data.py`（默认 1.6.87；1.7.11 变体共用 bosses.js 无需重建）→ `node --check js/app.js` → `python -X utf8 redcloud-guide\tools\export_single.py`（单文件约 4.73 MB）。
- 浏览器实测（http 8766 避开旧缓存 + file:// 单文件）：搜索「大紫晶」命中月球领主（宝藏袋内）与亚尔特留斯；「大红玉」命中机械旧日支配者×2 与机械骷髅王（仅资料，无事件圈），并完整列出 2 个地图宝箱；「大蓝玉」命中火焰恶魔马瑞丽斯与巫师王；旧名「大红宝石」「大蓝宝石」搜索无结果；「蜂蜡」「刃杖」可搜到蜂后/史莱姆女王；月球领主详情面板显示 20 条完整掉落含大紫晶 ×1；图例统计显示 81 / 581；console 0 error/warn；1.7.11 变体仍注册可用。

---

## 11. 2026-12-31 更新：1.7.11 底图补回电线 + 21.7 万格地形差异说明

### 11.1 差异统计口径（tools/tiles_arrays.npz vs tools/versions/1.7.11/tiles_arrays.npz）
- 并集差异 217,633 格，其中背景墙差异 182,222 格（84%）；双方均有方块但类型变化 27,581 格；方块新增/移除 12,370 格（仅存在性 9,574 / 仅类型 25,837 / 仅墙体 177,682）。实体方块总数 9,392,859 → 9,387,911（少 4,948 格，占全图 0.025%）。
- 墙体主因：Mud Wall→Titanstone Block Wall 56,653（x6267–6705 y1932–2156）、Obsidian Brick Wall→Old Stone Wall 32,634（x624–1820 y2172–2396）、无→Titanstone Block Wall 32,531、无→Old Stone Wall 23,806、无→Cloud Wall 22,269（x1181–1600 y178–837）、无→Obsidian Brick Wall 1,987。都属于同区域背景墙换皮/补墙，不改变碰撞与可站地形。
- 方块主因：RedMossBrick→AntiPortalBlock 15,112（底部 x1398–2633 y2214–2369）、HellstoneBrick→AntiPortalBlock 2,118、Dirt→BlueDungeonBrick 1,997（x4017–4373 y1168–1470）、Crimtane→Ash 1,441、Sunplate→CrystalBlock 1,391（x1292–1507 y451–553）、ObsidianBrick→Ash 1,264、LivingFire→LivingDemonFire 795 等；真正增删集中在底部地狱带与少数建筑/浮空岛，全图 2016 万格中仅约 0.06%，所以正常游玩几乎察觉不到。

### 11.2 1.7.11 底图电线修复
- 原因：`render_terramap_map.ts` / `terramap/lib/mapRenderer.ts` 只画方块和墙，不画电线；1.6.87 底图是官方带电线图，1.7.11 是自渲染，因此缺电线。
- 新增 `tools/overlay_wires.py <basemap.png> <circuits_raw.npz> [out.png]`：按 1.6.87 官方底图逐像素拟合的规则叠加电线——有电线的格所有通道先压暗到 95/255，再对电线占用的通道（red/yellow→R、green/yellow→G、blue→B）加 160（alpha 160/255），取整 `+128 // 255`。对 1.6.87 旧图验证：11.8 万电线格 98.6% 逐像素完全一致、100% 误差≤1（残差来自底图本身 1 级色差）。
- 1.7.11 的电路数据：`tools/versions/1.7.11/circuits_raw.npz` 非零 wire 118,763 格（red 41,186 / blue 34,086 / green 22,597 / yellow 21,544，相对 1.6.87 变化 629 格）。
- 已集成到 `tools/build_world_variant.py`：`--basemap` 渲染完成后自动调用 `overlay_wires.py` 叠加电线（只跑一次，重复叠加会变暗）。已对 `tools/versions/1.7.11/basemap.png` 执行叠加（2.57 MB → 4.22 MB），并重建 `assets/basemap_1711.png` + `data/version-1711.js`，单文件导出 4.80 MB（两套底图各转无损 WebP，内嵌的第二张与 `basemap_1711.png` 逐像素一致）。
- 验证：http 8767 下 1.7.11 页面加载 `assets/basemap_1711.png`，抽样红/蓝电线格颜色分别为 [205,44,38] / [64,64,224]，console 0 error/warn；Edge 无头打开 `file://` 单文件 1.7.11 300% 视图可见红蓝绿黄电线；1.6.87 数据与底图未改动。

---

## 12. 2027-01-01 更新：只保留 1.7.11 + 中/英切换 + 移除图例/口径/颜色

### 12.1 版本收敛到 1.7.11
- `tools/build_data.py` 默认参数改为 `tools/versions/1.7.11`（`DEFAULT_VER_DIR`、`--raw-dir` / `--map-png` / `--routes-json` 默认均指向 1.7.11），默认 `VERSION_KEY = ARGS.variant or '1.7.11'`，`world.title = 'The Story of Red Cloud 1.7.11'`、`ver = '1.7.11'`。
- `index.html` / `js/app.js`：默认数据即 1.7.11，移除 `data/version-1711.js` 及其 `<script>`，删除 `assets/basemap_1711.png`；`assets/basemap.png` 现为 1.7.11 带电线底图（4.12 MB）。`#worldVer` 下拉、`VARIANT_MAP`、`setupVersionUI()` 与 `VER_KEY`（升为 `redcloud-guide-world-ver-v2`）保留，当前只有一个选项「地图 1.7.11」。`build_data.py --variant` 机制仍保留给未来版本。
- 重建结果：chests 1284 / 非空 732 / 合并 17 / ★ 480、items 886、bosses 85、stands 35、soulSkulls 14、hanging 8、余烬 pale 32 / radiant 25 / astral 14（共 71）。

### 12.2 中/英双语切换
- `content/i18n_en.json`：手写英文词典（`texts` 482 条 + `bossNames` / `rewardNames` / `dropSourceNames`）。`tools/build_data.py` 合并数据侧英文名（物品中英、前缀、宝箱组/标签/上锁箱名、盔甲架套装与标签、奖励、Boss 名、掉落来源/物品/完整掉落表/条件/备注/袋子名、地名、职业、时期），写出 `data/i18n.js`（`window.GUIDE_I18N_EN = {dict:{...}}`，当前约 1981 条，97 KB）；同时给数据补充 `nEn / srcEn / zhEn / lEn / setEn / tEn / nameEn / itemEn / enDisplay` 等字段。
- `js/app.js` 顶部：`LANG` 优先级 URL `?lang=en|zh` > localStorage `redcloud-guide-lang-v1` > 默认 `zh`（尽可能汉化；缺译名保留英文/原文）；`T(s)` 做精确匹配或最长子串替换（仅含 CJK/全角标点的键参与正则）并归一半角标点，结果缓存；`installI18nRuntime()` 在 EN 模式下包装 `Element.innerHTML`、`Node.textContent`、`CanvasRenderingContext2D.fillText/strokeText/measureText`，`translateStaticDom()` 翻译静态文本节点、`title/placeholder/aria-label` 与 `<title>`。英文模式下详情/搜索结果隐藏重复的英文内部名 span，地图地名世界字号 30（中文 45）。
- 顶部栏新增 `#langBtn`（`.lang-wrap/.lang-btn`）：zh 显示 `EN`（title「切换到全英文版」），en 显示 `ZH`（title「Switch to Chinese (best-effort translation)」）；点击写 localStorage 并切换 URL `?lang=`（回 zh 且 localStorage 可用时删除参数），保留 hash / 版本参数后 reload；localStorage 不可用时以 URL 参数为准。`__guide.getLang()`、`__guide.T` 暴露给调试。

### 12.3 移除左侧图例与右侧口径/颜色
- `index.html` 删除 `<div class="legend" id="legend"></div>`；`css/style.css` 删除 `.legend` 相关规则，新增 `.lang-wrap/.lang-btn`。
- `js/app.js`：`renderLayerPanel()` 不再输出图例；`fullDropsTableHtml()` 删除口径/未收录块；`bossDropTableHtml()` 删除固定口径句；`bossDetailsHtml()` 删除「颜色」块。
- 被移除的原文、原因与候选放置位置（「？/说明」弹窗、详情折叠条、独立文档、导出图注）记录在项目根 `DESIGN_NOTES.md`；数据中的 `GUIDE_BOSSES.fullMeta / dropMeta` 未删除，将来可恢复。
- `tools/export_single.py` 内联列表加入 `i18n`，单文件无外部引用，当前 2.77 MB（仅 1.7.11 一张底图，无损 WebP 1.48 MB）。

### 12.4 构建与验证
- 构建：`python -X utf8 redcloud-guide\tools\build_data.py` → `node --check redcloud-guide\js\app.js` → `python -X utf8 redcloud-guide\tools\export_single.py`。
- 导出基准（中文默认态，`__guide.getExportSummary`）：flow / flowtele `boss:circle 85 / boss:rect 85 / placeLabels 66`；combo `chest:circle 733 / chest:rect 507 / stand:circle 35 / stand:rect 34 / secret:circle 22 / secret:rect 11 / ember:circle 71 / ember:rect 65`，与既有基准一致。英文模式圆形计数一致，文字命中框因英文标签宽度不同为 `secret:rect 9 / ember:rect 62`（`chest:rect 507 / stand:rect 34` 不变）。
- 浏览器实测（http 8768 + Edge 无头 file:// 单文件）：中文默认 `lang=zh`、英文 `?lang=en` 均正常；EN 下四个视图的 DOM 文本/属性与画布文字（hook fillText/strokeText）扫描无 CJK 残留；标题/词条/Boss、宝箱、盔甲架详情、最近栏、搜索在 EN 下均为英文；`#langBtn` 来回切换后 URL、localStorage 持久化与 hash 保留均符合预期；`#legend`、口径、颜色块均不存在；单文件 file:// 中文/英文截图正常渲染底图电线与英文界面。

