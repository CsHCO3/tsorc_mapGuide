---
id: boss-drops-method-guide
task: 说明测试版（冒险）地图 Boss / 精英掉落总表的计算流程，以及三件核心物品来源的定位方法
role: 定稿
why: 让后续维护者按同一口径复算 45 个 Boss / 精英的 301 条掉落，并能独立定位崇高骨尘、元素瓶碎片、耐力容器的全部来源
source:
  - event-map-overlay/build_boss_drops.py
  - event-map-overlay/boss_drops.json
  - doc/BOSS掉落统计_专家魂模式.md
  - event-map-overlay/map_overrides.json
  - redcloud-guide/content/boss_drops.json
  - redcloud-guide/export/redcloud-guide-single.html
status: 活跃
owner: MCode
updated: 2026-12-29
---

# 测试版 Boss / 精英掉落物统计攻略

## 一句话

从模组源码逐项抽取每只 Boss / 精英的掉落规则，按「测试版（冒险）地图 + 专家 + 魂模式」过滤后，生成一份可复跑的总表和一份人读统计表，并同步到 HTML 地图。

## 要了解它，需要知道这几件事

- ① **统计范围是锁死的**：只看测试版（冒险）地图、专家难度、失火者/受诅咒（代码共用 `SoulsMode`）；不看经典、不看 Remix 专属事件、不算大师遗物。范围不锁死就会把原版表、Remix 掉落和本体掉落混进来。
- ② **它不是自动反编译，而是「源码查证 + 脚本固化」**：`build_boss_drops.py` 把人工查证过的每一条掉落连同源码出处写死在脚本里，再由脚本统一完成名称解析、条件记录、统计与输出。知道这一点，才能判断新增/修改一条掉落该改哪里。
- ③ **三件核心物品绝大多数来自宝藏袋附加规则**：`AssignedBossExtras` 给每个袋子分配位掩码，`BossExtrasDescription` 把位映射成物品 + 触发条件（`FirstBagRule` / `FirstBagCursedRule`）。
- ④ **耐力容器与另外两件的条件不同**：耐力容器走 `FirstBagRule`（每个角色每种袋子一次，不要求魂模式）；元素瓶碎片、崇高骨尘走 `FirstBagCursedRule`（还要 `SoulsMode`）。把这两个条件混了，来源数就会错。
- ⑤ **还有少量非宝藏袋来源**：直接 `ModifyNPCLoot`、精英 `OnKill` 首杀、剧情对话、动态事件额外奖励、地图拾取；它们分别有独立条件，需要单独追踪。
- ⑥ **大蟒蛇是唯一拥有两处触发点、两个袋子的 Boss**：卓后 (1012,721) 掉 `OolacileSerpentBag`（不含耐力容器）；非卓后 (5221,1506) 掉 `GreatSerpentBag`（含耐力容器）。
- ⑦ **地图 / 口径均含已知边界**：45 条总表里有 1 条仅作资料搜索的机械骷髅王（冒险地图无事件圈）；原版 9 个 Boss 的袋子基础内容因仓库不含 Terraria 本体掉落表而未收录，只收模组新增/修改项。

## 0. 结果放在哪

测试版（冒险）地图的掉落物结果一共落在两类地方：

| 路径 | 内容 | 用途 |
|---|---|---|
| `event-map-overlay\boss_drops.json` | 机器可读总表：`meta` / `items` / `bosses`；45 个 Boss / 精英、301 条掉落、185 种物品；每条带 `via` / `condition_key` / `condition` / `source` / `bag_item` | 主数据源，复算与二次处理都从这里取 |
| `doc\BOSS掉落统计_专家魂模式.md` | 人读统计：按肉前 / 肉后 / 卓后分表，附机制速记、总计与「其他掉落记录」 | 直接阅读与核对总数 |
| `redcloud-guide\content\boss_drops.json` | 地图展示用的精简绑定：把物品绑定到事件圈坐标（`bindings`），另列无圈来源（`sources`） | 生成 HTML 地图前手工维护的输入 |
| `redcloud-guide\data\bosses.js` | 由 `build_data.py` 生成的地图 Boss 数据（`window.GUIDE_BOSSES`） | `redcloud-guide\index.html` 直接加载 |
| `redcloud-guide\export\redcloud-guide-single.html` | 单文件离线版攻略地图（内联全部 JS / CSS / 底图，约 2.4 MB） | 直接双击打开查看地图与掉落 |
| `event-map-overlay\overlay_final.png` | 覆盖图：事件圈 + 阶段标识，包含大蟒蛇两处触发点 | 静态图片查看（运行脚本生成，当前未保留） |
| `event-map-overlay\build_boss_drops.py` | 生成 `boss_drops.json` 的脚本（唯一权威计算逻辑） | 修改后重跑即可复现总表 |

> 一句话记法：**总表看 `event-map-overlay/boss_drops.json`，人读看 `BOSS掉落统计_专家魂模式.md`，HTML 地图看 `redcloud-guide/export/redcloud-guide-single.html`。**

## 1. 统计口径

> 承上：先固定边界，后面所有「算不算」都按这里判。
> 节内产出：范围、排除项、阶段划分定义。
> 启下：第 2 节的过滤规则直接引用本节。

- 地图：只用**测试版（冒险）地图**；事件需满足 `WorldCondition=OnlyAdventureMapCondition` 或该地图存在的事件圈；Remix 世界专属事件排除。
- 难度：**专家**（宝藏袋是专家/大师掉落；非专家分支不触发）。
- 魂模式：**失火者 / 受诅咒**。源码中两种模式共用 `SoulsMode`，结果完全相同，因此合并统计。
- 阶段：沿用地图的阶段划分（肉前 / 肉后 / 卓后）；大蟒蛇的耐力容器按非卓后触发点归入肉前来源展示。
- 排除项：
  - Remix 地图专属事件额外掉落：三翼联合（3858,1420：永恒水晶 ×3、三位一体 ×4）、Skeletron Prime（1765,1479：超级治疗药水 ×6、永恒水晶 ×3）。
  - 当前不在游戏里的 `AbyssalNinja`、`Faraam`、`NamelessKing`。
  - 大师模式遗物（`MasterModeCommonDrop`）、非专家专属掉落（`NonExpertFirstKillRule` / `!Main.expertMode` 分支）。
  - 通用 Dark Soul 击杀掉币（`DarkSoulNPC` 的按价值给币规则未逐条展开）。
- 合并规则：`Death` 与 `TrueDeath` 共用 `DeathBag`，合并记为「死神」。

## 2. 全 Boss 掉落物是怎么算出来的

> 承上：只在第 1 节的口径内统计。
> 节内产出：六类 `via` 的定义、45 个 Boss 的录入方法、脚本处理流程与输出结构。
> 启下：第 3 节从「三件物品」角度再看同一批源码入口。

### 2.1 掉落总表的数据来源

`build_boss_drops.py` 的核心输入全部来自模组仓库 `tsorcRevamp-1.4.4-tracked`（当前基线 `ca0cf62` / v0.16.4）：

| 来源 | 用途 |
|---|---|
| `Localization\zh-Hans.hjson` / `en-US.hjson` | 物品与 NPC 的中英文显示名；只采用真实中文条目（注释行不算中文） |
| `tsorcRevamp.cs` | `AssignedBossExtras`（袋子 → 位掩码）、`BossExtrasDescription`（位 → 条件 + 物品）、`HardmodeBossBags`（硬核袋附加返回药水）、`AddedBossBagLoot`（袋子额外内容） |
| `Content\Items\BossBags\BossBag.cs` | 每个宝藏袋 `ModifyItemLoot` 的袋内物品；以及 `ModifyItemLoot` 注入 Extras 的逻辑（:844-859） |
| `tsorcDropRules.cs` | `FirstBagRule`、`FirstBagCursedRule`、`CursedRule`、`FirstBossKillRule`、`NonExpertFirstKillRule` 等条件的真实判定实现 |
| `NPCs\...` 各 Boss / 入侵者脚本 | `ModifyNPCLoot` 的直接掉落、`OnKill` 首杀发放、`Pinwheel.cs` 转阶段、`VanillaChanges.cs` 原版改动 |
| `NPCs\Special\LeonhardPhase1.cs` | 剧情首胜对话奖励 |
| `Content\DynamicEvents.json` | 冒险地图事件位置与事件完成时的 `ExtraLoot` |
| `Tiles\SoulSkellyGeocache.cs`、`tsorcScriptedEvents.cs` | 地图拾取（悬挂骷髅地窖）、脚本事件奖励（双世界吞噬者事件） |

### 2.2 六类掉落通道 (`via`)

总表按「物品实际是怎么给到玩家的」分成六类，数量如下：

| `via` | 含义 | 条数 |
|---|---|---:|
| `bag_content` | 宝藏袋 `ModifyItemLoot` 内的普通袋内物品 | 158 |
| `bag_extra` | `BossExtras` 附加：`FirstBagRule` / `FirstBagCursedRule` 或硬核袋 `PotionOfReturn` | 70 |
| `direct` | NPC `ModifyNPCLoot` 直接规则（已按专家 + 魂模式筛选） | 52 |
| `event_extra` | 动态事件完成时额外发放 | 11 |
| `on_kill` | `OnKill` 直接发放（如精英首杀耐力容器、三焱家族转阶段饰品） | 7 |
| `dialogue` | 剧情对话 / 首胜奖励（李奥纳德） | 3 |

合计 **301 条**，覆盖 **45 个 Boss / 精英**（Boss 36、精英 5、入侵者 3、剧情/特殊 1）和 **185 种物品**。

### 2.3 每个 Boss 的录入流程

1. **定清单**：从冒险地图事件数据（`Content\DynamicEvents.json`）与模组 NPC 名单里整理出 45 个可触发对象；阶段取地图阶段表，再叠加 `event-map-overlay\map_overrides.json` 的 `era_overrides` / `era_overrides_pos`。
2. **逐项读源码**：对每个 Boss，分别查：
   - 宝藏袋类名 + `ModifyItemLoot`（袋内物品、数量、概率）；
   - `AssignedBossExtras` 中该袋子的位掩码 → `BossExtrasDescription` → 条件与物品；
   - 是否存在 `AddedBossBagLoot` 追加；
   - NPC 的 `ModifyNPCLoot` / `OnKill` / 对话 / 关联 `DynamicEvents.json` 事件额外掉落。
3. **落到脚本**：在 `build_boss_drops.py` 里用 `B(...)` 建 Boss，用 `make_bag` / `bag_drop` / `bag_extra`(`X`) / `direct` / `onkill` / `eventd` 写条目；每条掉落都带源码出处字符串（如 `Content/Items/BossBags/BossBag.cs#KrakenBag`）。
4. **名称解析**：`norm(tok)` / `load_loc()` 把内部类名解析成 `namespace:id`（`tsorcRevamp:` 或 `Terraria:`），并查中英文名；查不到中文时按规则回退，不把注释行当中文。
5. **条件记录**：给每条掉落写 `condition_key`（源码规则名，如 `FirstBagRule`、`FirstBagCursedRule`、`CursedRule`、`FirstBossKillRule`、`OnKillFirstKill`、`DialogueReward`、`SuperHardmodeRule`）和中文 `condition` 描述，方便筛选与复核。
6. **过滤与剔除**：只保留专家 + 魂模式下会触发的条目；非专家分支、Remix 专属事件、已移除 NPC 不进总表；Remix 剔除项写入 `meta.omitted` 与对应 Boss 的 `notes`。

### 2.4 生成物长什么样

`boss_drops.json` 顶层三个键：

- `meta`：标题、口径、数量（`counts`）、`via_legend`、`category_legend`、`omitted`、`notes`。
- `items`：185 种物品的 `zh` / `en` / `internal` / `ns`。
- `bosses[]`：每个对象含 `id`、`name`、`name_en`、`npc_id`、`era`、`category`、`bags[]`、`drops[]`；大蟒蛇另有 `map_triggers[]` 记录两处地图触发点。
  - 每条 `drops[]`：`item`（`tsorcRevamp:xxx` / `Terraria:xxx`）、`name`、`name_en`、`qty`（`[最小, 最大]`）、`chance` / `chance_text`、`via`、`condition_key`、`condition`、`source`、`bag_item`。
  - `bags[]`：袋子的物品 ID、名称、条件、是否完整收录以及源码位置。

### 2.5 验证与复跑

脚本自带检查：

- Boss `id` 不重复；
- 每条掉落的 `item` 都在 `items` 中；
- 输出 `counts` 与 `via` 分布统计；
- 28 个模组宝藏袋的 `BossBag.cs` 袋内物品已逐袋与脚本交叉核对；
- 地图圈与 Boss 坐标用 `render_event_map.py --all --dry --dump` 和 `crosscheck_boss_pos.py` 交叉核对，`selftest.py` 检查渲染工具链与数据源。

复跑命令（PowerShell 5.1 下逐条执行）：

```powershell
python "event-map-overlay\build_boss_drops.py"
python "event-map-overlay\selftest.py"
```

改动需要反映到 HTML 地图时，再执行：

```powershell
python "redcloud-guide\tools\build_data.py"
python "redcloud-guide\tools\export_single.py"
```

## 3. 三件核心物品的来源怎么找

> 承上：第 2 节按 Boss 找掉落；本节反过来按物品找来源，用于核对是否有漏掉或误算的 Boss。
> 节内产出：定位步骤、源码入口分类、条件判定表、三件物品的来源数量与特例。
> 启下：结果可直接与 `BOSS掉落统计_专家魂模式.md` 的肉前/肉后/卓后小计对账。

### 3.1 第一步：先把中文名换成内部名

在 `Localization\zh-Hans.hjson` / `en-US.hjson` 与物品类文件中确认三件物品的内部名：

| 中文名 | 内部名（代码类名） | `items` 的 ID 形式 |
|---|---|---|
| 耐力容器 | `StaminaVessel` | `tsorcRevamp:StaminaVessel` |
| 元素瓶碎片 | `EstusFlaskShard` | `tsorcRevamp:EstusFlaskShard` |
| 崇高骨尘 | `SublimeBoneDust` | `tsorcRevamp:SublimeBoneDust` |

后续所有搜索都用**内部名**，不要用中文名（代码里没有中文标识符）。

### 3.2 第二步：按入口 grep 并分类

在模组仓库里搜索内部名：

```powershell
rg -n "StaminaVessel|EstusFlaskShard|SublimeBoneDust" "external\tsorcRevamp-1.4.4-tracked" -g "*.cs"
```

把命中按用途分成五类，只保留会发物品的：

| 类别 | 典型位置 | 处理方式 |
|---|---|---|
| 宝藏袋附加规则 | `tsorcRevamp.cs` 的 `AssignedBossExtras`（:1156-1230）与 `BossExtrasDescription`（:1287-1295） | 逐行读袋子 → 位掩码 → 物品 + 条件；这是三件物品的主来源 |
| 宝藏袋内物品 | `Content\Items\BossBags\BossBag.cs` 各袋子的 `ModifyItemLoot` | 只找是否直接写了三件物品；目前三件物品均不走袋内普通内容 |
| NPC 直接掉落 / 首杀 | `ModifyNPCLoot`、`OnKill`、`FirstBossKillRule`、`CursedRule`、对话脚本 | 逐个确认条件后记为 `direct` / `on_kill` / `dialogue` |
| 地图/脚本额外来源 | `Tiles\SoulSkellyGeocache.cs:152`、`tsorcScriptedEvents.cs:1866` | 记录为「非 Boss 事件圈来源」，不进 45 个 Boss 表，但写入 `dropSources` 与总计脚注 |
| 噪声 | UI 判断、合成、消耗、提示文字（如 `PotionBagUIState`、`EmeraldHerald`、`BonfireCheckpoint`） | 忽略 |

### 3.3 第三步：读懂条件（否则来源数必错）

| 条件类 | 判定源码 | 真实含义 | 对本统计的影响 |
|---|---|---|---|
| `FirstBagRule` | `tsorcDropRules.cs:141-152` | `!bagsOpened.Contains(info.item)`：**每名角色每种袋子**第一次打开时给一次，**不要求魂模式** | 耐力容器：专家下每个有该旗帜的袋子都算一份来源 |
| `FirstBagCursedRule` | `tsorcDropRules.cs:188-197` | `SoulsMode && FirstBagRule`：类名还叫 Cursed（兼容旧存档），实际失火者与受诅咒都触发 | 元素瓶碎片、崇高骨尘：计入专家 + 魂模式 |
| `CursedRule` | `tsorcDropRules.cs:158-170` | `SoulsMode` | 其他魂模式附加物，沿用此条件 |
| `FirstBossKillRule` | `tsorcDropRules.cs:172-187` | 世界未记录击杀 + 是 Boss | 红骑士、CursedDragon 等直接奖励 |
| `NonExpertFirstKillRule` / `!Main.expertMode` | `tsorcDropRules.cs:212-222`、`NPCs\GlobalNPC.cs:3129+`、`NPCs\VanillaChanges.cs:6090-6153` | 只在非专家模式触发 | **专家口径下不计算**；只说明经典模式为什么也会掉 |
| `OnKillFirstKill` | 精英 NPC 的 `OnKill` | `OnKill` 手动检查 `NewSlain` 后发放 | 精英首杀耐力容器（StuddedLeatherWarrior、DreadWraith、Blaidd、BlackNinja、ShadowNinja） |

`BossBag.cs:844-859` 是袋子实际装配附加物的位置：读取 `AssignedBossExtras[itemID]`，对每个位调用 `ItemDropRule.ByCondition(condition, itemID)`；同时 `HardmodeBossBags` 集合里的袋子额外注入 `PotionOfReturn`（`FirstBagRule`）。

### 3.4 三件物品的来源结果

按第 1 节口径（专家 + 失火者/受诅咒；冒险地图）统计：

| 物品 | 来源条目数 | 主要发放方式 | 额外非 Boss 来源 |
|---|---:|---|---|
| 崇高骨尘 `SublimeBoneDust` | **12**（含机械骷髅王资料条目 1） | `bag_extra`（`FirstBagCursedRule`）+ 直接首杀 | 无 |
| 元素瓶碎片 `EstusFlaskShard` | **9**（+ 事件 1 = 10） | `bag_extra`（`FirstBagCursedRule`） | 双世界吞噬者剧情事件（`tsorcScriptedEvents.cs:1866`，每名在场魂模式角色 1 个） |
| 耐力容器 `StaminaVessel` | **29**（+ 地图拾取 1 = 30） | `bag_extra`（`FirstBagRule`）+ 精英首杀 / 世界首杀 / 对话 | 悬挂骷髅地窖（`SoulSkellyGeocache.cs:152`，旧坐标 3541,1242 → 最终 3541,1442，1 个） |

分阶段小计（与人读表一致）：耐力容器 肉前 15 + 肉后 10 + 卓后 4 = 29；元素瓶碎片 4 + 3 + 2 = 9；崇高骨尘 4 + 5 + 3 = 12。

需要特别注意的「特殊来源」：

- **大蟒蛇（两处触发点、两个袋子）**：卓后 (1012,721) 的 `OolacileSerpentBag` 在 `AssignedBossExtras` 中是 `DarkSoulsOnly`，**不给耐力容器**；非卓后 (5221,1506) 的 `GreatSerpentBag` 分配了 `BossExtras.StaminaVessel`，才给耐力容器。地图与 HTML 都已分别标记两处，掉落绑定挂在 (5221,1506)。
- **条件陷阱**：
  - 斯洛格拉 / 盖波的袋子要求「击败时场上没有对方存活」；
  - 乌拉席露恶魔 / 渎遗恶魔要求「非野生个体」；
  - 三焱家族转阶段会按每人给 `RingOfFavorAndProtection`（不是三件物品之一）；
  - 李奥纳德的耐力容器是首次击杀后的对话奖励，不是袋子；
  - `Death` 与 `TrueDeath` 共用一个 `DeathBag`，只计一次来源。
- **机械骷髅王**：冒险地图上不存在其事件圈（`SkeletronPrimeEvent` 仅 Remix 世界触发），它的崇高骨尘只在 HTML 中作为搜索资料条目保留；因此「12」是按 45 条总表口径，仅按地图可触发圈计算时崇高骨尘为 11。

### 3.5 如何确认「地图上能不能遇到」

1. 在 `Content\DynamicEvents.json` 搜对应 NPC / 事件，看 `WorldCondition` 与 `MapCondition`；
2. 用 `event-map-overlay\render_event_map.py --all --dry --dump` 列出冒险地图实际保留的事件圈；
3. 坐标来自事件 JSON 时，用 `WorldData\ExpandedCoordOverrides.json` 与 `render_event_map.py` 的转换规则（旧坐标经 `foldThreshold=1791`、`aboveFoldOffset=+200`、`belowFoldOffset=+400`，或走显式 override 表）换算成最终坐标；
4. 用 `redcloud-guide\tools\build_data.py` 的 `boss drop binding unmatched` 警告检查每个掉落绑定是否真的落到地图圈上。

## 4. 已知边界与维护注意

> 承上：解释结果数为什么是这些值。
> 节内产出：未收录清单与更新时的检查点。
> 启下：后续版本更新按此清单补漏。

- 原版 9 个 Boss 的宝藏袋基础内容**未收录**（仓库无 Terraria 本体掉落表），只收录模组新增/修改项（例如 `tsorcRevamp.cs` 的 `AddedBossBagLoot`、Extras、`GlobalNPC` / `VanillaChanges` 的改动）。
- 大师遗物、非专家分支、通用 Dark Soul 击杀掉币不逐条展开，统一写在 `boss_drops.json` 的 `meta.omitted`。
- Remix 专属事件额外掉落只写在 `notes` / `meta.omitted`，不进 `drops`。
- 修改模组版本后，按顺序重跑：`build_boss_drops.py` → `BOSS掉落统计_专家魂模式.md` 对账 → 更新 `redcloud-guide\content\boss_drops.json` / `map_overrides.json` → `build_data.py` → `export_single.py`。
- 所有人工判断都应以源码为准：不要因为某个事件看起来不合理就删来源（大蟒蛇 (5221,1506) 一度被误删，后来实测确认两处事件都存在，已恢复）。

## 验证声明

本验证与生产同源（同一模型），**只能查形误，查不了系统偏差**。
已做：总表条数与 `via` 分布核对、三件物品来源计数核对、宝藏袋 28 项内容与 `BossBag.cs` 交叉检查、地图圈 dry-dump 对照、HTML 单文件内联数据检查。
未做：独立来源复核（需换人或游戏内实测每个来源）。
