简体中文 | [English](README.en.md)

# The Story of Red Cloud · 离线攻略地图

> **地图版本说明**：当前发布的是测试版模组的冒险地图（1.7.11）攻略。正式版模组（0.16.4）的重构版地图也做过攻略（见 [`remix-guide-wip/`](remix-guide-wip/)，半成品、未加入掉落物）；正式版模组的原版地图没有做。

> **最快使用方式**：直接打开单文件离线版 [`redcloud-guide/export/redcloud-guide-single.html`](redcloud-guide/export/redcloud-guide-single.html)（在 GitHub 页面点 Raw / 下载按钮保存后双击，用浏览器打开即可，无需安装或联网）。
> **在线访问**：<https://cshco3.github.io/tsorc_mapGuide/>　**离线下载**：[Releases](https://github.com/CsHCO3/tsorc_mapGuide/releases)

本仓库只包含自制的离线攻略站与数据构建工具，不包含 Terraria 游戏本体、tsorcRevamp 源码或游戏存档。
开发时仓库位于 Terraria 游戏目录（通常为 `C:/Users/<用户名>/Documents/My Games/Terraria`）的下一级，该游戏目录（`Players/`、`Worlds/`、`ResourcePacks/`、
`tModLoader/`、`config.json`、`favorites.json`、`input profiles.json`）不纳入版本控制。
查看攻略站本身（`redcloud-guide/index.html` 或单文件版）不需要游戏目录；构建脚本会从 `tModLoader/Worlds/*.twld` 读取当前启用的 Mod 列表
（可用 `REDCLOUD_GAME_ROOT` 覆盖），重新解析 `.wld` 生成原始数据或渲染「已击败灰显」时才会用到存档文件。

## 功能说明

- **离线单页、零依赖**：直接打开 `redcloud-guide/index.html` 或单文件版 `redcloud-guide/export/redcloud-guide-single.html` 即可使用（`file://` 可用，无需服务器、无需联网）。
- **探索进度（防剧透）**：初次打开只显示出生村，可按左侧 51 个手工分区的目录逐区揭开，或使用地图右上角（分区筛选栏右侧）的「手绘揭图」与「显示全图 / 隐藏全图 / 回出生点」；也可从 Terraria / tModLoader 的 `.map` 文件导入游戏内已探索区域（会覆盖浏览器当前进度，导入前有确认提示；文件选择器从「文档」开始，百分比按不含四周 40 格边界的可达区域统计）。进度保存在浏览器本地缓存。搜索、点击、小地图与导出默认只包含已揭开范围，可随时「显示全图」临时预览；搜索栏支持按与当前坐标的距离排序。「目录」窗口里的「探索分区」「地名水印」默认关闭；点击地图上方的「全部 / 肉前 / 肉后 / 卓后」会开启对应分区筛选，再次点击同一按钮即可取消（相当于不显示探索分区）。详见 [探索说明](doc/EXPLORATION.md)。
- **四个视图**（左侧一键切换）：
  - **宝藏**：★ 重要宝藏、全部宝箱（暗影箱 / 上锁金箱有特殊标识）、一键高亮宝箱、盔甲架 35、隐藏要素（灵魂骷髅 14 / 悬挂骷髅 8 / 余烬 71）以及材料标记。
  - **材料**：矿锭、普通宝石、水晶碎块、XX 之魂。
  - **传送机**：成对传送机（89 台 / 45 对）按电线连接直接圈出并连线。
  - **战斗**：Boss / 精英事件圈 85 个（肉前圆形、肉后方、卓后三角、未知虚线）、完整 Boss 掉落物与地名水印 66 条（自动避让重叠；视野边缘/外侧的首领不显示标签，避免文字堆叠在边缘）。
- **顶部搜索与定位**：搜索物品（中文 / 英文 / 内部名）、Boss、掉落物（`掉落:` 前缀）、地名与坐标；搜索栏「按距离」可把结果按与当前坐标（地图单击点或选中的标记）的距离由近到远排序；点击结果自动定位并打开详情；支持地图内点击选点、小地图、缩放条与键盘快捷键（`/` 搜索、`Esc` 关闭、`+`/`-` 缩放、`0` 复位、方向键平移）。
- **详情面板**：宝箱内物品完整展示（宝藏 + 材料合并，不折叠）；Boss 详情含宝藏袋、掉落清单、获取条件、几率与源码出处。
- **中英双语**：顶部 `EN/ZH` 一键切换（也支持 URL 参数 `?lang=en`），缺译名时保留英文。
- **整图导出**：战斗 / 战斗 + 传送机 / 宝藏 + 材料三个导出入口；只显示进度与预览面板，由用户手动点击保存，不自动唤起下载。
- **地图版本**：保留地图版本切换控件（当前只有 1.7.11）。

## 截图

![英文界面 · 宝藏视图](doc/images/overview-treasure.png)

*宝藏视图（英文界面）：★ 重要宝藏、宝箱、盔甲架、隐藏要素与余烬标签，左侧为探索进度与图层。*

![英文界面 · 战斗视图](doc/images/overview-combat.png)

*战斗视图（英文界面）：Boss / 精英事件圈、掉落简注与地名水印；「目录」窗口内可调地理标注、探索分区与地名不透明度。*

## 目录结构

| 路径 | 内容 | 状态 |
|---|---|---|
| `redcloud-guide/` | 离线单页攻略地图主项目（`index.html`、`export/redcloud-guide-single.html`、构建脚本 `tools/`） | 维护中 |
| `event-map-overlay/` | 事件圈渲染与 Boss 掉落上游（脚本、`boss_drops.json`、`map_overrides.json`；文档在 `doc/`） | 维护中 |
| `external/tsorcRevamp-1.4.4-tracked/` | tsorcRevamp 官方源码（Git submodule → `https://github.com/Zeodexic/tsorcRevamp.git`，分支 `1.4.4-tracked`，锁定 commit `ca0cf628`） | 第三方只读 |
| `external/TerraMap/` | TerraMap 官方仓库（Git submodule → `https://github.com/TerraMap/terramap.github.io.git`，`main`，锁定 commit `19ef83a`） | 第三方只读 |
| `remix-guide-wip/` | 正式版模组（0.16.4）重构版地图的旧攻略站（半成品，未加入 Boss 掉落物，不再继续优化；可直接打开 `index.html` 或 `export/redcloud-guide-0164-single.html`） | 归档 |
| `doc/` | 交接、统计与设计文档（`HANDOFF.md`、`MAP_NOTES.md`、`BOSS掉落统计_专家魂模式.md` 等），以及 README 截图 `doc/images/` | 文档 |

底图由 TerraMap 导出的 1.7.11 世界地图提供（`redcloud-guide/tools/versions/1.7.11/basemap.png`，构建时拷贝为 `assets/basemap.png`）。
事件圈渲染可选读取游戏目录的 `tModLoader/Worlds/*.wld/.twld` 来生成「已击败灰显 / 活跃 mod」状态；可用 `REDCLOUD_GAME_ROOT` 覆盖，目录不存在时自动跳过。

## 依赖与忽略声明

- Python 3.9+（推荐 3.12；已在 Python 3.12.10 测试）：实际下限来自 `numpy>=2.0`（需 Python 3.9+）与 `Pillow>=10`（需 Python 3.10+）。`requirements.txt` 的版本范围会按解释器自动选择兼容版本；安装：`python -m pip install -r requirements.txt`。
- Node 24：只用于 `node --check` 检查前端语法，以及可选的 TerraMap 渲染脚本；攻略站运行期零依赖。
- `.gitignore` 位于仓库根：忽略历史探针与 `*0164*` 等中间产物、手动导出的 `export/*.png`、游戏存档类 `*.wld` / `*.twld`、Python 缓存、Node `node_modules/` 及本地杂项；`external/` 由 `.gitmodules` 管理，不再忽略。
- 可选环境变量（换机器或搬仓库时覆盖）：`REDCLOUD_WS`、`REDCLOUD_REPO`、`REDCLOUD_OVERLAY`、`REDCLOUD_TERRAMAP`、`REDCLOUD_GAME_ROOT`、`REDCLOUD_BASEMAP`。
- 历史探针脚本 `redcloud-guide/tools/_*.py` 以及 `*_0164.*` 等中间产物属于早期轮次，不参与当前构建管线，保留本地并由 `.gitignore` 排除。

## 常用命令（在仓库根目录下）

```powershell
python -m pip install -r requirements.txt
node --check redcloud-guide\js\app.js

# 仅在修改补录逻辑时需要：读 external/tsorcRevamp 本地化 -> content/full_drops_extra.json
python -X utf8 redcloud-guide\tools\build_full_drops_extra.py

# 合并 event-map-overlay/boss_drops.json + full_drops_extra.json -> content/full_drops.json
python -X utf8 redcloud-guide\tools\import_full_drops.py

# 重生成 data/*.js + assets/basemap.png（默认版本 1.7.11，原始数据在 tools/versions/1.7.11）
python -X utf8 redcloud-guide\tools\build_data.py

# 生成单文件离线版 export/redcloud-guide-single.html
python -X utf8 redcloud-guide\tools\export_single.py

# 事件圈工具链自检（校验外部仓、底图、修正清单、圈数）
python event-map-overlay\selftest.py
```

`event-map-overlay/` 根只保留 8 个维护所需脚本 / JSON（`render_event_map.py`、`map_style.py`、`build_boss_drops.py`、`selftest.py`、
`crosscheck_boss_pos.py`、`make_secret_crops.py`、`boss_drops.json`、`map_overrides.json`），Markdown 文档统一放在 `doc/`；
渲染产物 PNG 不随仓库保留，可运行 `python event-map-overlay\render_event_map.py --all --tag final` 重新生成。

交接与设计文档：`redcloud-guide/HANDOFF.md`、`redcloud-guide/DESIGN_NOTES.md`、`redcloud-guide/USER_REQUESTS.md`、
`doc/HANDOFF.md`、`doc/MAP_NOTES.md`。

## 仓库与发布

本仓库已发布在 GitHub：<https://github.com/CsHCO3/tsorc_mapGuide>（分支 `main`，许可 GPL-3.0）。

- **单仓结构**：`redcloud-guide/`（离线攻略站 + 数据管线）、`event-map-overlay/`（事件圈与 Boss 掉落上游）、`doc/` 与根目录文档。
- **克隆**：`git clone --recurse-submodules https://github.com/CsHCO3/tsorc_mapGuide.git`；已克隆后补拉子模块用 `git submodule update --init --recursive`。
- **离线查看**：直接打开 `redcloud-guide/index.html`，或使用单文件版 [`redcloud-guide/export/redcloud-guide-single.html`](redcloud-guide/export/redcloud-guide-single.html)（在 GitHub 上点 Raw / 下载后双击打开）。
- **第三方仓库（Git submodule）**：
  - `external/tsorcRevamp-1.4.4-tracked` → `https://github.com/Zeodexic/tsorcRevamp.git`（分支 `1.4.4-tracked`，锁定 commit `ca0cf628`）。
  - `external/TerraMap` → `https://github.com/TerraMap/terramap.github.io.git`（分支 `main`，锁定 commit `19ef83a`）。
- **未纳入仓库**：历史探针与 0.16.4 中间产物、游戏存档 `*.wld` / `*.twld`、手动导出的 `export/*.png`（均由 `.gitignore` 排除）。构建所需的其余二进制数据随仓库以普通 Git 提交，未使用 Git LFS。
- **许可与第三方声明**：自制部分为 GPL-3.0，见 [`LICENSE`](LICENSE)；第三方署名与许可见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。
