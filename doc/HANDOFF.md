# 交接说明 — tsorcRevamp 强力敌怪事件圈地图标注

> 这份文件写给**下一个接手的 AI / 新会话**。目标是：不依赖任何历史对话，只看工程目录文件 + 本文档，
> 就能重新生成、校验并继续修改这张地图标注。
>
> 最近更新：2026-12-14（北京时间）

---

## 0. 这个项目在做什么

在 mod 作者导出的世界地图 PNG 上，为 tsorcRevamp 的 **强力敌怪（boss / 精英怪）事件圈**做标注层：

- 每个事件圈画一个**几何标记**，标记形状表示游戏阶段（不用文字写阶段）。
- 标记颜色 = 该圈覆盖地形的**最强反色**（按面积加权的对比度最优解）。
- 圈上方写怪名，**无底框**，字色与圈同色，描边自适应。
- 主人会按游戏经验校验坐标与阶段归属，并不断下修正指令。

---

## 0.5 接手后的前三步

1. 跑自检：    python selftest.py
   应输出 SELFTEST PASS（校验仓库路径、底图尺寸、三个 JSON、修正清单字段、圈数、阶段未知数）。
2. 看清单：    python render_event_map.py --all --dry --dump
   几秒出结果，不画图不存盘，用来核对圈的名字 / 坐标 / 阶段 / 数量。
3. 出图：      python render_event_map.py --all --tag final
   产物 overlay_final.png（原生 8400×2400）。

---

> 本文档位于工作区根目录 `redcloud/doc/`（与 `MAP_NOTES.md`、`BOSS掉落统计_专家魂模式.md` 等文档同目录）；下面命令均在 `redcloud/event-map-overlay/` 执行，脚本/数据路径相对该目录。

## 1. 文件清单（脚本 / 数据在 `event-map-overlay/`，文档在 `doc/`）

| 文件 | 作用 |
|---|---|
| render_event_map.py | **主渲染器**。读事件数据 + 修正清单 → 输出 PNG |
| map_style.py | 阶段表解析、对比度配色算法、圈形状绘制 |
| build_boss_drops.py | 从 tsorcRevamp 源码生成 `boss_drops.json`（攻略站掉落数据上游） |
| boss_drops.json | Boss 掉落快照（redcloud-guide 的 import_full_drops.py 读取） |
| map_overrides.json | **修正清单（唯一事实来源）**，渲染器启动时自动加载 |
| doc/MAP_NOTES.md | 人类可读的修正记录（阶段表、删除清单、新增圈清单、遗留项） |
| doc/HANDOFF.md | 本文件（交接说明） |
| selftest.py | **自检脚本**：一条命令验证环境、数据源、修正清单、圈数 |
| crosscheck_boss_pos.py | Boss 表与地图圈坐标交叉核对脚本 |
| overlay_<tag>.png | 渲染产物，**原生 8400×2400**，从不缩放；`overlay_final.png` 为当前成品 |
| make_secret_crops.py / quest_*.png | 隐藏要素特写图及其生成脚本（见 `隐藏要素查找记录.md`） |

运行期依赖：Python 3.9+（实测 3.12）+ Pillow；中文字体 C:\Windows\Fonts\msyh.ttc。

---

## 2. 上游数据源（都在 mod 仓库内）

mod 仓库路径（**现在是 git 克隆**，见第 3.5 节）：
external\tsorcRevamp-1.4.4-tracked

| 用途 | 文件 |
|---|---|
| 事件圈原始数据（301 条，含 Npcs / Radius / 条件） | Content/DynamicEvents.json |
| legacy→最终坐标换算 | WorldData/ExpandedCoordOverrides.json |
| 中文显示名（优先于内部名） | Localization/zh-Hans.hjson |
| **阶段权威来源** | Systems/EnemyBalance.cs → BuildRegistry() 的分段注释 |
| boss 阶段补充表 | tsorcRevampWorld.cs → PreHardmodeBossIDs / HardmodeBossIDs / SHMBossIDs |
| 阶段兜底 | EncounterPresentationRegistry.cs（BossEncounterEra） |
| 硬编码事件（JSON 是它的导出，但别直接手改 JSON） | tsorcScriptedEvents.cs |
| 底图 | 当前 TerraMap 导出的 1.7.11 底图（8400×2400）——`redcloud-guide/tools/versions/1.7.11/basemap.png`（渲染默认使用它，`REDCLOUD_BASEMAP` 可覆盖；旧 1.6.87 参考图已删除） |
| 存档（用于已击败灰显 / 模组列表） | <Terraria 游戏目录>\tModLoader\Worlds\the-story-of-red-cloud.1.6.87(...).wld 与 .twld |

---

## 3. 坐标体系（最容易踩坑，先读这段）

- 底图 PNG 是 **8400×2400 像素**，世界是 **8400×2400 格**，所以 **1 像素 = 1 格**。
- 但 DynamicEvents.json 存的是 **legacy 2000 格高**坐标。换算规则（已实测验证，**不要改**）：
  - 先查 WorldData/ExpandedCoordOverrides.json 的 overrides 表，命中就直接用 newX/newY；
  - 未命中：newY = oldY + (oldY >= foldThreshold ? belowFoldOffset : aboveFoldOffset)，
    当前阈值 1791，地上 +200、地下 +400；newX 不变。
- 标记为 ExpandedNativeCoords 的事件已经是 2400 空间，不再偏移。
- 验证结论：换算后 14/28 boss 竞技场与圈心误差 ≤45 格；不换算则 16 个明显偏离。
  主人已确认「红色的几乎都是对的」，**偏移量不许再动**。

---

## 3.5 更新 mod 源码（git）

仓库：**https://github.com/Zeodexic/tsorcRevamp**，分支 **1.4.4-tracked**（浅克隆 --depth 1）。

    cd "external\tsorcRevamp-1.4.4-tracked"
    git -c http.proxy=http://127.0.0.1:7897 pull --depth 1

⚠ **本机 GitHub 必须走 Clash 代理**：git 不读 Windows 系统代理，要显式加 http.proxy。
Clash Verge GUI 开着时内核已监听 127.0.0.1:7897；GUI 关着时用
`<本地 VPN 控制脚本> start` 之类的方式启动无头内核。
需要完整历史时：`git fetch --unshallow`。

更新后按第 9 节重新出图即可（清单里若阶段/名字变了，主人会再下修正指令）。

---

## 4. 常用命令

    cd "event-map-overlay"

    # 全图（默认 tag=final → overlay_final.png）
    python render_event_map.py --all --tag final

    # 只画指定怪（逗号分隔，匹配内部名片段）
    python render_event_map.py --npc HellkiteDrake,HallowBoss --tag two

    # 叠加存档「已击败」状态（灰显）
    python render_event_map.py --all --save-state --tag state

    # 打印修正日志（哪些圈被删/被白名单过滤）
    python render_event_map.py --all --tag final --report

    # 打印最终圈清单（名字/坐标/半径/阶段/颜色）
    python render_event_map.py --all --tag final --dump

    # 快速清单：不画图不存盘，几秒出结果（日常核对推荐）
    python render_event_map.py --all --dry --dump

    # 自检：环境 + 数据源 + 修正清单 + 圈数
    python selftest.py

    # 隐藏要素特写（可选；输出 quest_*.png）
    python make_secret_crops.py

参数：--width N 改圈线宽（默认 6）；--no-labels 不写字；--tag 输出文件名。

---

## 5. map_overrides.json 字段说明（逐字段）

所有坐标都是**最终/运行时**坐标（2400 格高世界），与 PNG 像素一一对应。

| 字段 | 作用 | 示例 |
|---|---|---|
| era_terms | 阶段术语对照（只作记录，形状才是实际编码） | "PreHardmode": "肉前" |
| era_overrides | 按内部名整体改阶段 | "CursedDragon": "Hardmode" |
| era_overrides_pos | **同名怪分处不同阶段**时，按怪+坐标单独指定 | {"npc":"BlackKnight","x":4508,"y":1945,"era":"PreHardmode"} |
| delete_npcs | 整类删除（该怪所有事件圈） | "RoyalKnight" |
| delete_positions | 按坐标删除某一只 | {"npc":"HellkiteDrake","x":4400,"y":859} |
| keep_positions | 白名单：该怪只保留这一处，其余自动删 | {"npc":"DarkrootSentry","x":2382,"y":2282} |
| manual_circles | 手动补圈（数据里根本没有的事件） | {"label":"三子魔眼","x":2883,"y":411,"era":"Hardmode","radius":42} |
| name_overrides | 显示名覆盖，优先级：改名表 > zh-Hans > 内部名 | "HallowBoss": "光之女皇" |
| color_overrides | 固定圈色（RGB） | "LeonhardPhase1": [135,206,235] |

阶段取值只有三个字符串：PreHardmode（肉前）、Hardmode（肉后）、SuperHardmode（卓后）。

---

## 6. 阶段（圈形状）是怎么定的

形状编码：**○ 圆 = 肉前　□ 方 = 肉后　△ 三角 = 卓后　┄ 虚线圆 = 阶段未知**。

判定顺序（map_style.load_stage_table）：
1. **阶段权威 = tsorcRevampWorld.cs 的三张 boss 表**（PreHardmodeBossIDs / HardmodeBossIDs / SHMBossIDs）
   + 主人判定；Systems/EnemyBalance.cs 的分段是**血量档位**，不是游戏阶段，别直接当阶段用。
2. Systems/EnemyBalance.cs → BuildRegistry() 里的分段注释是**补全**表（约 79 条）。
   ⚠ 解析规则（2026-12-14 修）：`// ---- 某子段 ----` 继承外层阶段、不再清空；
   `first appear before Hardmode` 判肉前；`no natural spawn` / `not registered` / `vanilla event` 判无阶段。
   ⚠ 不要用「文件里出现 boss 关键字」来猜阶段，早期就是这么误判的。
3. tsorcRevampWorld.cs 的三张 boss 表补充 boss 表里独有的怪。
4. EncounterPresentationRegistry.cs 的 BossEncounterEra 兜底。
5. map_overrides.json 的 era_overrides / era_overrides_pos 覆盖以上全部（主人判定优先）。

**不要凭猜测给怪分阶段。** 阶段要问主人；实在未知就用虚线圆（unknown）表示。

---

## 7. 配色与文字规则

- 圈色 = 圈覆盖区域内取样地形色块（环带 4 圈 + 内部网格）→ 面积加权平均对比度最优
  （map_style.best_contrast_color，redmean 加权 RGB，另加最差色块下限）。
  ⚠ 早期用「最大化最小对比度」的版本会产出 (0,240,0) 这种极端饱和色，已废弃。
- 文字：置于圈**上方**，无背景框，字色=圈色。
- 描边**自适应**：圈色暗→白描边，圈色亮→黑描边（黑字黑框会糊）。
- 标签**自动避让**：重叠时依次尝试圈下 / 更远上方 / 左右侧。
- 字号 30px（2026-12-14 由 26px 上调一档）。
- 手动圈与事件圈走同一套配色逻辑；手动圈若指定 npc 字段也可命中 color_overrides。

---

## 8. 主人的常见修改长什么样（照抄这些 JSON 片段即可）

**加一个圈**（事件数据里没有的）：

    "manual_circles": [
      { "label": "石巨人", "npc": "StoneGolem", "x": 6792, "y": 1829, "era": "Hardmode", "radius": 40 }
    ]

**删一个怪的全部圈**：

    "delete_npcs": ["RoyalKnight"]

**只删某一只**：

    "delete_positions": [ { "npc": "RedKnight", "x": 6542, "y": 1500 } ]

**改一个怪的阶段**：

    "era_overrides": { "CursedDragon": "Hardmode" }

**同名怪只改其中一个的阶段**：

    "era_overrides_pos": [ { "npc": "BlackKnight", "x": 4508, "y": 1945, "era": "PreHardmode" } ]

**改显示名**：

    "name_overrides": { "HallowBoss": "光之女皇" }

改完 JSON 后重新跑 render_event_map.py 即可生效，**不需要改代码**。
同时把改动补写进 MAP_NOTES.md（主人的要求：所有修正必须持久记录）。

---

## 9. mod 或底图更新后的重新生成流程

1. **mod 源码更新** → 在仓库目录里 `git -c http.proxy=http://127.0.0.1:7897 pull --depth 1`（见 3.5 节），不要重新下载整个目录。
   若仓库路径真的变了 → 改 render_event_map.py 顶部常量 REPO。
2. **地图 PNG 文件名变了** → 改 MAP_PNG 常量。
3. **事件 JSON 内容变了**（新增/删除事件、改坐标）→ 不用改代码，重跑即可。
4. **阶段表变了**（EnemyBalance 重新划分阶段）→ 不用改代码，重跑；
   若主人有指定覆盖，写进 map_overrides.json 并同步 MAP_NOTES.md。
5. **存档换了**（已击败状态、模组列表变化）→ 重新用 --save-state 跑一次灰显版。
6. 跑 --report --dump，逐条核对：数量、名字、坐标、阶段。
7. 目视校验时直接看成品图或按需自行裁切原生像素特写（不要缩放预览）；
   `make_secret_crops.py` 里改参数可生成隐藏要素特写。
8. 确认无「阶段未知」的虚线圈、无标签压字、圈色清晰。

---

## 10. 已知坑（不要重蹈）

- **Remix 条件必须全量过滤**：判定是「MapCondition 或 WorldCondition 里含 Remix 就排除」。
  只判等于 RemixMapCondition 会漏掉 RemixMapConditionSHM —— 历史上正是这个漏判
  导致堕渊瑞德@6500,2258 和渊古恶魔@6761,1281 两个错圈出现在图上。
- **Thorium（瑟银）未安装** → 存档 usedMods 里没有 ThoriumMod，
  凡是 ThoriumActiveCondition 的事件永不触发，不要画。
  存档 usedMods 从 .twld（gzip）里搜 "usedMods" 附近的字符串可读出。
- **存档已击败事件** = CompletedDynamicEvents 的 UUID 列表 + event_types 名字列表。
- **事件半径** = sqrt(Radius) / 16（格）。JSON 里的 Radius 一律等于 (格数×16)²，没有单位 bug。
- **head 后缀**：EaterofWorldsHead / SkeletronHead / GreatSerpentHead 显示时要手动处理，
  已在 name_overrides 里定好中文名。
- **不要做汉化**（主人明确要求）。名字沿用 mod 自带 zh-Hans.hjson 显示名，缺失时回退内部名；
  主人点名的中文（光之女皇、蜂后、骷髅王…）才写进 name_overrides。
- **删除文件**：按本机环境使用回收站/删除命令，删除前确认目标路径。
- **别拿 boss 召唤书 / 旧 wiki 的坐标做交叉核对**：内容不全、位置过时
  （Artorias 在最新版搬走了，旧战场地给了 Blaidd），冲突时以 mod 源码 + 主人判定为准。
- **git 访问 GitHub 必须带代理**：`-c http.proxy=http://127.0.0.1:7897`，否则连接被重置。
- **底图 PNG 不在 mod 仓库里**：默认用 TerraMap 导出的 `redcloud-guide/tools/versions/1.7.11/basemap.png`，可用 `REDCLOUD_BASEMAP` 覆盖。
- 在 run_code 里写含反引号/三引号/多行 docstring 的 Python 源码容易被截断，
  用字符串数组 .join("\n") 或 String.raw 模板（模板里不要出现反引号）来写文件。

---

## 11. 当前状态（2026-12-14）

- 成品：overlay_final.png，原生 8400×2400，共 **74 个圈**。
- 阶段分布：肉前 27+1 · 肉后 16+4 · 卓后 26+1 · 阶段未知 0（共 75 个圈）。
- 已整类删除 19 种怪；按坐标删除 3 处；白名单保留 黑森林哨兵@2382,2282（卓后）。
- 手动补圈 5 个（均肉后）：阿卓迪斯幻象@1400,500、机械旧日支配者@5065,1210、
  三子魔眼@2883,411、石巨人@6792,1829、寒霜飞鸟—「悲伤」@8240,1845。
- 显示名改名 16 条，见 MAP_NOTES.md 第 3 节。
- 阿卓迪斯一族的真实链条（幻象小怪 / 塔顶假身 / 召唤真身 / 剧情替身）见 MAP_NOTES.md 第 6.5 节。
- 遗留（未中文化的内部名）：Khaios、CursedDragon、EyeofCthulhu、Ulhan、BlackNinja、
  ShadowNinja、Kahlrun、VesselOfSouls、GravelordNito、GreatBlackKnight、OwlFather、
  StuddedLeatherWarrior、IceGigas、DreadWraith、Blaidd、HolyGigas、DarkrootSentry、Caliche。
  主人没点名，先别擅自改。

---

## 12. 交付前自检清单

- [ ] 输出是原生 8400×2400，没有任何缩放版本冒充成品
- [ ] --dump 清单里没有阶段未知的怪（有的话先问主人）
- [ ] 标签没有互相压字（重叠时改自动避让或挪坐标）
- [ ] 本轮新增/删除/改名/阶段改动都写进了 map_overrides.json **和** MAP_NOTES.md
- [ ] 改动用原生像素特写目视确认过
- [ ] 最终回复里给出：改了什么、当前统计、成品文件路径

---

## 13. 和主人协作的经验

- 主人按游戏经验给修正，指令很具体（坐标 + 名字 + 阶段），**照做即可，不要自行发挥**。
- 同一个怪可能同时有「整类删」和「在某处补一个」两条指令：
  正确理解是「删掉错位的、在正确位置补一个」。
- 指令里没提到的怪不要动；但发现明显矛盾（例如主人之前说对、现在改口）以**最新一条**为准。
- 拿不准的是**阶段归属**和**某个圈到底指哪一个**，先看图/先查数据，再决定；仍不确定就问。
