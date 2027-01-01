# tsorcRevamp 地图标注 — 修正记录（长期有效）

坐标一律为**最终/运行时**坐标（2400 格高扩展世界），与地图 PNG 的 1 像素 = 1 格对应。
机器可读版本：**map_overrides.json**（渲染器自动加载，改这个文件即可长期生效）。

## 1. 阶段术语
| 内部名 | 中文 |
|---|---|
| PreHardmode | 肉前 |
| Hardmode | 肉后 |
| SuperHardmode | 卓后 |

阶段**不用文字**表达，用**圈形状**区分：
○ 圆 = 肉前　□ 方 = 肉后　△ 三角 = 卓后　┄ 虚线圆 = 阶段未知（当前 0 个）

## 2. 颜色与文字规则
- 圈色 = 圈覆盖区域内地形色块按面积加权后的**对比度最优反色**。
- 文字置于圈**上方**，底框透明，颜色与圈一致。
- 文字描边**自适应**：圈色偏暗 → 白色描边，圈色偏亮 → 黑色描边（解决黑字黑框糊字）。
- 李奥纳德 LeonhardPhase1 固定天蓝色 **(135, 206, 235)**。
- 标签**自动避让**：两两重叠时依次尝试圈下 / 更远上方 / 左右侧。
- 字号 **30px**（原 26px，按"放大一号"上调约 15%）。
- 改名表优先于 mod 自带 zh-Hans（name_overrides），再回退内部名。

## 3. 显示名改名表（name_overrides）
| 内部名 | 图上显示 |
|---|---|
| GreatSerpentHead | 大蟒蛇 |
| EaterofWorldsHead | 世界吞噬者 |
| SkeletronHead | 骷髅王 |
| HallowBoss | 光之女皇 |
| QueenSlimeBoss | 史莱姆女王 |
| QueenBee | 蜂后 |
| BrainofCthulhu | 克苏鲁之脑 |
| EyeofCthulhu | 克苏鲁之眼 |
| KingSlime | 史莱姆王 |
| TheDestroyer | 毁灭者 |
| Plantera | 世纪之花 |
| Caliche | Caliche（英文版） |
| Gigas | HolyGigas |
| DarkrootSentry | DarkrootSentry（英文版） |
| TheMachine | 机械旧日支配者 |
| MarilithIntro | 火焰恶魔马瑞丽斯 |
| AttraidiesApparition | 寒霜飞鸟—「悲伤」 |

## 4. 阶段覆盖（era_overrides）

> 阶段表的来源是 mod 的 Systems/EnemyBalance.cs。2026-12-14 修了它的解析规则：
> `// ---- Xxx chain ----` 这类**子段标题**不再清空阶段（继承外层阶段）；
> `// ---- ... first appear before Hardmode ...` 判为**肉前**（原来被误判成肉后）。
> 修完后李奥纳德 LeonhardPhase1 会被算成肉后（mod 源码里它在 Hardmode 段的 Other 子段），
> 但**主人判定它是肉前**，已在 era_overrides 里显式覆盖为 PreHardmode。
> 证据：`tsorcRevampWorld.cs` 的 PreHardmodeBossIDs 里 LeonhardPhase1 在 (3366,356)，
> +200 换算后 = 556，正好对上地图上的 3314,555 → 肉前无误。
> 教训：EnemyBalance 的"分段"其实是**血量档位**，不是游戏阶段；
> 阶段要看 boss 表（tsorcRevampWorld 三张表）+ 主人判定。
> ⚠ 但 boss 表也不能当绝对依据：它记的是**出生点**而非圈心，且旧版 boss 召唤书已过时
> （Artorias 在最新版搬走了，旧战场地给了 Blaidd；书里允许重打 boss，内容不全、位置也有错）。
> 交叉核对时出现的少数对不上，属此类噪声，别照着改。
| 怪 | 阶段 |
|---|---|
| CursedDragon | 肉后 |
| Ulhan | 肉前 |
| ShadowNinja | 肉后 |
| Blaidd | 肉前 |
| DarkKnight（黯骑士） | 卓后 |
| Khaios | 卓后 |
| DreadWraith | 肉前 |
| DarkrootSentry（黑森林哨兵） | 卓后 |
| LeonhardPhase1（李奥纳德） | 肉前 ← **主人判定**，覆盖 mod 源码里的 Hardmode 段 |
| GreatBlackKnight | 肉后 |
| Caliche | 卓后 |

### 4.1 按坐标覆盖（era_overrides_pos）
同名怪在不同位置阶段可能不同，所以按坐标单独指定：

| 怪 | 坐标 | 阶段 | 说明 |
|---|---|---|---|
| 黑骑士 BlackKnight | 4508, 1945 | 肉前 | 古林飞龙旁边那个 |
| 黑骑士 BlackKnight | 3897, 1419 | 肉前 | VesselOfSouls 下面那个 |

其余两处黑骑士（2282,1850 / 7454,1613）仍为肉后。

## 5. 删除清单
### 5.1 整类删除（delete_npcs，共 19 种）
阿卓迪斯幻象 AttraidiesIllusion、血魔骑士 DarkBloodKnight、死灵法师 Necromancer、
皇家骑士 RoyalKnight、提比娅-瓦尔基里 TibianValkyrie、堕落巫师 BoneChaplain、
海德里斯死灵法师 ElementalNecromancer、被遗忘的战士之灵 GhostOfTheForgottenWarrior、
oolacile cultist、skeleton warrior、男猎人 ManHunter、黑曜石守卫 ObsidianGuard、
夸拉水魔 QuaraHydromancer、悲怆骑士 ClericOfSorrow、魔晶骑士 CrystalKnight、
大秘术师的侍僧 OolacileAcolyte、旧日机械支配者的激光划线器 PrimeIntro、
瑟银专属 BoreanStrider（瑟银未安装，永不触发）、
**暗月骑士之灵 GhostOfTheDarkmoonKnight**

### 5.2 按坐标删除（delete_positions）
| 怪 | 坐标 | 说明 |
|---|---|---|
| 炼狱鸢龙 HellkiteDrake | 4400, 859 | 多余的那一个；1046,381 的保留 |
| 红骑士 RedKnight | 6542, 1500 | 错误的一处；3287,695 的保留 |
| 大蟒蛇 GreatSerpentHead | 5221, 1506 | 错误的一处；1012,721 的保留 |

### 5.3 白名单（keep_positions）
黑森林哨兵 DarkrootSentry **只保留 2382, 2282**（卓后），其余 5 处全部删除：
4992,2127 / 5078,2127 / 5577,2127 / 5643,2164 / 4701,2192。

### 5.4 地图条件过滤（Remix）
凡是 MapCondition / WorldCondition 含 **Remix** 的事件一律不画。
这同时消除了两个报错圈：堕渊瑞德@6500,2258 与 渊古恶魔@6761,1281。

## 6. 新增圈（manual_circles，均为肉后＝方圈）
| 名称 | 坐标 | 半径 |
|---|---|---|
| 阿卓迪斯幻象 | 1400, 500 | 40 |
| 旧日机械支配者 | 5065, 1210 | 40 |
| 三子魔眼 | 2883, 411 | 42 |
| 石巨人 | 6792, 1829 | 40 |
| 血肉之墙 | 3400, 2222 | 40 |
| 月球领主 | 1593, 2173 | 40 |

> **月球领主@1593,2173 = 召唤物的存放位置**（主人说明），不是战斗场地；
> 事件数据里月球领主根本没有圈（它靠 boss 表 / 脚本放置），所以只能手动标。

> 云端更新新增的事件 @418,2083 已在 mod 正式数据里出现（Marik of the Smoldering Bog，卓后），
> 由事件数据自动画出，临时手动圈已删除。

## 6.5 阿卓迪斯一族的真实链条（主人 2026-12-14 说明 + mod 源码）

- **阿卓迪斯幻象（小怪）** = NPC `AttraidiesIllusion`：塔下层刷几只拦路，平时也会在随机地点刷 → 整类已删，不画。
- **假阿卓迪斯** = NPC `Attraidies`（40 万血）：在**塔顶竞技场**（1400,482 附近，即 1400,500 那个手动圈）
  带着「思绪立方体」进场开打；击败后掉落 MindflayerIllusionRelic。
- **真阿卓迪斯**：用上面那件召唤物在**任意位置**召唤 → 没有固定事件圈，图上标不出来。
- **阿卓迪斯（召唤悲伤）** = NPC `AttraidiesApparition` @8216,1830：不可选中的**剧情替身**，
  出现后召唤「寒霜飞鸟—「悲伤」」然后自我消失；**这个触发点就是寒霜飞鸟 boss 战的圈**，
  已按事件数据画在 8216,1830（肉后，方圈），原先手动补的 8240,1845 已删。
- 前置：**思绪立方体是击败好几个 boss 后合成的，不是掉的**（主人说明）。
- 海德拉（Hydra）按 mod 原名保留英文。

## 6.8 一次性对照图（overlay_restored.png）

命令：`python render_event_map.py --all --restore-deleted --tag restored`

把 **5.1 整类删除（19 种）** 和 **5.3 白名单** 删掉的圈全部加回来（delete_positions 仍生效）：
主图 75 个圈 → 对照图 **128 个圈**（加回 53 个）。

- 该模式会额外读取 mod 的 Enemy(...) / Vanilla(...) 条目来定阶段（只在对照图生效，主图不变）。
- 皇家骑士 4 个圈阶段仍未知（mod 没登记），画成虚线圈——主人说不必在意。
- **仅此一次**，主图 overlay_final.png 不受影响。

## 7. 当前成图统计
肉前 27+1 · 肉后 16+4 · 卓后 26+1 · 阶段未知 0 · 共 **75 个圈**。

## 8. 工具
目录：event-map-overlay\

    render_event_map.py   渲染器（自动加载 map_overrides.json）
    map_style.py          阶段表 + 对比度配色算法
    map_overrides.json    修正清单（唯一事实来源）

文档位于工作区根目录 `redcloud/doc/`（`MAP_NOTES.md` 本文件、`HANDOFF.md` 等）。

常用命令：

    python render_event_map.py --all --tag final
    python render_event_map.py --npc HellkiteDrake,HallowBoss --tag two
    python render_event_map.py --all --save-state --tag state
    python render_event_map.py --all --tag final --report --dump

输出：overlay_<tag>.png（原生 8400×2400，未做任何缩放）。

## 9. 未处理 / 已知遗留
- **不画的批次（2026-12-14 主人决定）**：23 处"继承链间接"的 boss 级入侵怪
  （希斯门徒×8、巴罗·怀特·复仇女神×5、赤云猎人×2、洛斯里克精英骑士×2、刺客×2、
  火炎潜伏者×2、蛇形漫步者、德沃克萨满、被遗忘的骑士之灵、EvilEye）——保持现状不画。
- 阶段表的「引导体代理」规则（事件里出现的是占位 NPC，本体才在表里）：
  MarilithIntro → 火焰恶魔马瑞丽斯（卓后）；AttraidiesApparition → 阿卓迪斯（肉后）。
- 以下圈内怪名仍是英文或内部名，若要中文化请说一声：
  Khaios、CursedDragon、Ulhan、BlackNinja、ShadowNinja、Kahlrun、
  VesselOfSouls、GravelordNito、GreatBlackKnight、OwlFather、StuddedLeatherWarrior、
  IceGigas、DreadWraith、Blaidd、HolyGigas、DarkrootSentry、Caliche
- 大蟒蛇@1012,721 与 CursedDragon@1006,727 位置相邻，圈有轻微重叠（文字已错开）。

## 10. 隐藏要素坐标（Soul Skull / Hanging Skelly / Amber Stone）

世界 .wld 里存的是**占位方块**，模组读档时由 `tsorcRevampWorld.cs` 转换：
- 2x2 史莱姆块/粉史莱姆块（193/371 相邻）→ Soul Skull（发光绿骷髅头，2 格宽 2 格高）
- 3x3 Confetti(328)/Midnight Confetti(329) → Hanging Soul Skelly（发光绿悬挂骷髅，3 格宽 3 格高，需背后有墙）
- 该 1.6.87 世界没有 Stucco 占位（3x1 躺姿 Skelly），也没有 2x2 灵魂奖励骷髅（全部被 Wasp Gun 移除或未放）
- 地图 PNG 上它们显示为**占位方块原色**（骷髅=粉+蓝史莱姆，悬挂骷髅=白/黑 Confetti），并不是绿色；绿色是进游戏转换后的发光贴图/地图色 (120,250,0)

已核对坐标（最终 2400 格坐标，与 PNG 1px=1格 一致；括号内是 legacy 2000 格坐标 = y-200/-400）：
| 对象 | 最终坐标（左上角，占地） | 奖励（点击领取） | 备注 |
|---|---|---|---|
| 绿色骷髅头 Soul Skull (SoulSkullR) | (4085, 908)，x4085-4086, y908-909 | Aaron's Protection Stone | 灰烬峰村 Aaron 家；legacy (4085, 708) |
| 绿色悬挂骷髅 Hanging Skelly (SoulSkellyWall1) | (4233, 985)，x4233-4235, y985-987 | Farron Dart | Ashenpeak 下方 Catacombs of the Drowned；legacy (4233, 785) |
| 散落琥珀石块 Amber Stone Block (tile 566) | x4082-4085, y1118-1125（15格），中心约 (4084, 1122) | —（可挖走） | 灰烬峰村附近暗洞里；同图另有 10 处簇（含 3 处调色板方块堆） |

全部 Soul Skull（2x2，最终坐标左上角，共 13 个）：
(3533,617)L (3689,614)L (3931,1500)L (3957,1406)L (4652,1099)L (2542,1686)R (3235,2239)R (3397,2227)R (3790,896)R (4085,908)R (4090,1780)R (4248,1184)R (7070,1583)R

全部 Hanging Skelly（3x3，最终坐标左上角，共 7 个 + 1 处装饰堆）：
(3467,1144) (3541,1442) (3585,1409) (3897,1395) (4170,1333) (4233,985) (5168,1949)；(5470,1293) 是 ConfettiBlack→SoulSkellyWall2；x7752-7761,y2344-2353 一带是装饰用 Confetti 堆（会生成多枚）

特写图：quest_greenskull.png / quest_hangingskelly.png / quest_amber.png（生成脚本 make_secret_crops.py）。


## 11. 2026-12-27 主人追加修正（已重渲 overlay_final.png）
- **大蟒蛇（GreatSerpentHead）**：阶段从肉前改为**卓后**（`era_overrides` 增加 `GreatSerpentHead: SuperHardmode`；1012,721 处变成三角圈；5221,1506 那个仍按 `delete_positions` 删除）。
- **强制红色 (255,0,0)**：`color_overrides` 里新增 `Gigas`（显示名 HolyGigas，2156,494）、`IceGigas`（7233,1928 与 7105,2236）、`AncientDemon`（渊古恶魔：2314,594 与 1578,2295）；这三处地形里是异常的白色/彩虹色堆叠，自动反色会判成白色，与游戏内不符，故直接指定红色。
- **李奥纳德（LeonhardPhase1，3314,555）**：`color_overrides` 从天蓝 [135,206,235] 改为红色 [255,0,0]。
- **三子魔眼（manual circle, key=Retinazer, 2883,411）**：圈/字仍为反色算出的绿色 (0,240,0)，新增 `stroke_overrides` 支持，把文字描边从白色改为黑色 [0,0,0]。渲染器 `render_event_map.py` 已支持 `stroke_overrides` 字段（按键名匹配，非手动圈用 NPC base 名，手动圈用其 `npc` 或 `label`）。
- 复核：75 个圈（肉前 26 事件 +1 手动；肉后 16 +4 手动；卓后 27 +1 手动），selftest PASS。

## 12. 2026-12-27 GitHub 拉取更新后的重新扫描（仓库 ca0cf62，v0.16.4）
- `git pull --ff-only`：`c9a89a1` → `ca0cf62`（Controller support (WIP)），期间重命名提交：EarthFiendLich→Nahdir、WaterFiendKraken→Kraken、Massacre→FeralBeast。
- 75 个圈的坐标 / 半径 / 阶段 / 数量**全部不变**；只有 2 个标签跟着 mod 本地化改名：
  - 水之恶魔克拉肯（1821,1902 r=30 卓后）→ **克拉肯**
  - 大地恶魔巫妖王（364,2297 r=40 卓后）→ **纳迪尔**
- `DynamicEvents.json` 新增 4 条事件：
  - `FeralBeast`（原 Massacre，SHM elite，`NPCs/Enemies/SuperHardMode/FeralBeast.cs`，hp 档位 90000，未进 Register/RegisterMod/boss 表，zh-Hans 无中文名）：CenterX 903, CenterY 1857（换算最终坐标 **903,2257**），r=35，**VisibleRing=true**，SaveOnCompletion=true，OnlyAdventureMapCondition。当前未画，等主人决定。
  - `GhostOfTheDarkmoonKnight` @6042,2144 r=30（VisibleRing=false，且在 `delete_npcs` 里）。
  - `UndeadCaster` @4201,1391 r=10（VisibleRing=false，非强力怪）。
  - `FirebombHollow` @4163,1272 r=10（VisibleRing=false，非强力怪）。
- `EnemyBalance.cs` 仅改名：`RegisterMod("Nahdir", ...)`、`RegisterMod("Kraken", ...)`、`Enemy("FeralBeast", shm: 90000)`。
- `tsorcRevampWorld.cs` 仅改名 + 旧击杀名迁移（EarthFiendLich/LichKing*→Nahdir、WaterFiendKraken→Kraken），SHM boss 记录位置数值不变；`EncounterPresentationRegistry.cs` 无 diff。
- 已用新标签重渲 `overlay_final.png`（75 圈不变，selftest PASS）。

## 13. 2026-12-27 主人追加修正（已重渲 overlay_final.png）
- **文字描边规则**：`render_event_map.py` 的 `stroke_for` 改为“亮色/饱和色填充（红、亮绿、白等）一律黑描边，只有很暗的填充（如纯黑）才白描边”。效果：所有红色文字（李奥纳德、HolyGigas、IceGigas×2、渊古恶魔×2、Khaios、先祖之灵、光之女皇、茂林飞鸟—「猎手」）和左上角亮绿文字（炼狱鸢龙、阿卓迪斯幻象、大蟒蛇、CursedDragon）以及其余 (0,240,0) 绿字全部改成黑边；黑字（飞龙法师、飞龙法师堕魂—渊影、鲁米利亚的英雄）保持白边。`stroke_overrides` 机制保留。
- **新增圈**：`era_overrides` 加入 `FeralBeast: SuperHardmode`（它因此进入 strong 集合），新事件圈画在最终坐标 (903,2257) r=35 卓后三角，自动反色为亮绿 (0,240,0) 黑边，标签默认英文 `FeralBeast`。
- **不处理**：新增的 `FirebombHollow`、`UndeadCaster` 事件按小怪忽略（不画）；`GhostOfTheDarkmoonKnight` 仍按 `delete_npcs` 删除。
- 复核：76 个圈（肉前 26 事件 +1 手动；肉后 16 +4 手动；卓后 28 +1 手动），selftest PASS。

