简体中文 | [English](README.en.md)

# The Story of Red Cloud · 离线攻略地图

本仓库只包含自制的离线攻略站与数据构建工具，不包含 Terraria 游戏本体、tsorcRevamp 源码或游戏存档。
开发时仓库位于 Terraria 游戏目录（通常为 `C:/Users/<用户名>/Documents/My Games/Terraria`）的下一级，该游戏目录（`Players/`、`Worlds/`、`ResourcePacks/`、
`tModLoader/`、`config.json`、`favorites.json`、`input profiles.json`）不纳入版本控制。
查看攻略站本身（`redcloud-guide/index.html` 或单文件版）不需要游戏目录；构建脚本会从 `tModLoader/Worlds/*.twld` 读取当前启用的 Mod 列表
（可用 `REDCLOUD_GAME_ROOT` 覆盖），重新解析 `.wld` 生成原始数据或渲染「已击败灰显」时才会用到存档文件。

## 功能说明

- **离线单页、零依赖**：直接打开 `redcloud-guide/index.html` 或单文件版 `redcloud-guide/export/redcloud-guide-single.html` 即可使用（`file://` 可用，无需服务器、无需联网）。
- **四个视图**（左侧一键切换）：
  - **宝藏视图**：★ 重要宝藏、全部宝箱（暗影箱 / 上锁金箱有特殊标识）、一键高亮宝箱、盔甲架 35、隐藏要素（灵魂骷髅 14 / 悬挂骷髅 8 / 余烬 71）以及材料标记。
  - **仅材料视图**：矿锭、普通宝石、水晶碎块、XX 之魂。
  - **传送机视图**：成对传送机（89 台 / 45 对）按电线连接直接圈出并连线。
  - **流程视图**：Boss / 精英事件圈 85 个（肉前圆形、肉后方、卓后三角、未知虚线）、完整 Boss 掉落物、地名水印 66 条（自动避让重叠、可拖滑块调透明度）与额外提示。
- **顶部搜索与定位**：搜索物品（中文 / 英文 / 内部名）、Boss、掉落物（`掉落:` 前缀）、地名、提示与坐标；点击结果自动定位并打开详情；支持地图内点击选点、最近距离面板、小地图、缩放条与键盘快捷键（`/` 搜索、`Esc` 关闭、`+`/`-` 缩放、`0` 复位、方向键平移）。
- **详情面板**：宝箱内物品完整展示（宝藏 + 材料合并，不折叠）；Boss 详情含宝藏袋、掉落清单、获取条件、几率与源码出处。
- **中英双语**：顶部 `EN/ZH` 一键切换（也支持 URL 参数 `?lang=en`），缺译名时保留英文。
- **整图导出**：流程视图 / 流程 + 传送机 / 宝藏 + 材料三个导出入口；只显示进度与预览面板，由用户手动点击保存，不自动唤起下载。
- **地图版本**：保留地图版本切换控件（当前只有 1.7.11）。

## 截图

![宝藏视图（中文）](doc/images/overview-treasure.webp)

*宝藏视图：★ 重要宝藏、套装 / 武器 / 饰品标签、盔甲架、隐藏要素与余烬。*

![流程视图（中文）](doc/images/overview-flow.webp)

*流程视图：Boss / 精英事件圈与掉落物、地名水印，左侧可调地名不透明度。*

![英文界面（宝藏视图）](doc/images/overview-english.webp)

*英文界面：顶部 `EN/ZH` 切换，物品与 Boss 名称显示英文。*

## 目录结构

| 路径 | 内容 | 状态 |
|---|---|---|
| `redcloud-guide/` | 离线单页攻略地图主项目（`index.html`、`export/redcloud-guide-single.html`、构建脚本 `tools/`） | 维护中 |
| `event-map-overlay/` | 事件圈渲染与 Boss 掉落上游（脚本、`boss_drops.json`、`map_overrides.json`；文档在 `doc/`） | 维护中 |
| `external/tsorcRevamp-1.4.4-tracked/` | tsorcRevamp 官方源码（Git submodule → `https://github.com/Zeodexic/tsorcRevamp.git`，分支 `1.4.4-tracked`，锁定 commit `ca0cf628`） | 第三方只读 |
| `external/TerraMap/` | TerraMap 官方仓库（Git submodule → `https://github.com/TerraMap/terramap.github.io.git`，`main`，锁定 commit `19ef83a`） | 第三方只读 |
| `archived-guide-xelvaa/` | 旧 0.16.4 静态站与历史工具归档（保留本地，`.gitignore` 排除，不随仓库发布） | 本地归档 |
| `doc/` | 交接、统计与设计文档（`HANDOFF.md`、`MAP_NOTES.md`、`BOSS掉落统计_专家魂模式.md` 等），以及 README 截图 `doc/images/` | 文档 |

底图由 TerraMap 导出的 1.7.11 世界地图提供（`redcloud-guide/tools/versions/1.7.11/basemap.png`，构建时拷贝为 `assets/basemap.png`）；
旧的 `The Story of Red Cloud 1.6.87.png` 参考底图已删除。游戏目录里的 `tModLoader/Worlds/*.wld/.twld` 仍是事件圈渲染
“已击败灰显 / 活跃 mod”的输入，脚本会从 `redcloud/` 的上一级自动推回游戏根目录。

## 依赖与忽略声明

- Python 3.9+（推荐 3.12）：当前只在 Python 3.12.10 实测过；28 个活动脚本的语法检查兼容 3.7+，实际下限主要来自 `numpy>=2.0`（需 Python 3.9+）与 `Pillow>=10`。`requirements.txt` 的版本范围会按解释器自动选兼容版本（本机安装的是 numpy 2.4.4 / Pillow 12.3.0，分别要求 Python >=3.11 / >=3.10）。安装：`python -m pip install -r requirements.txt`。
- Node 24：只用于 `node --check` 检查前端语法，以及可选的 TerraMap 渲染脚本；攻略站运行期零依赖。
- `.gitignore` 已放在工作区根：忽略本地归档 `archived-guide-xelvaa/`、历史探针与 `*0164*` 等中间产物、手动导出的 `export/*.png`、游戏存档类 `*.wld` / `*.twld`、Python 缓存、Node `node_modules/` 及本地杂项；`external/` 由 `.gitmodules` 管理，不再忽略。
- 可选环境变量（换机器或搬仓库时覆盖）：`REDCLOUD_WS`、`REDCLOUD_REPO`、`REDCLOUD_OVERLAY`、`REDCLOUD_TERRAMAP`、`REDCLOUD_GAME_ROOT`、`REDCLOUD_BASEMAP`。
- 历史探针脚本 `redcloud-guide/tools/_*.py` 以及 `*_0164.*` 等中间产物属于早期轮次，不参与当前构建管线，保留本地并由 `.gitignore` 排除。

## 常用命令（在 `redcloud/` 目录下）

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

事件圈目录已清理为当前维护所需：`event-map-overlay/` 根只保留 8 个脚本 / JSON（`render_event_map.py`、`map_style.py`、`build_boss_drops.py`、`selftest.py`、
`crosscheck_boss_pos.py`、`make_secret_crops.py`、`boss_drops.json`、`map_overrides.json`），Markdown 文档统一放在工作区根 `doc/`；
旧 0.16.4 叠加图、`fx_*.png`、一次性 probe/apply 脚本已删除，PNG 成品/特写图当前未保留（可由脚本重新生成）。

交接与设计文档：`redcloud-guide/HANDOFF.md`、`redcloud-guide/DESIGN_NOTES.md`、`redcloud-guide/USER_REQUESTS.md`、
`doc/HANDOFF.md`、`doc/MAP_NOTES.md`。

## 旧 0164 站归档

`archived-guide-xelvaa/` 保持原目录结构（`index.html` 仍用相对资源路径，可直接本地打开），
仅保留在本地、不纳入仓库，也不跟随当前数据/界面变更，不作为维护目标。

## 仓库与发布

本工作区已初始化为单个 Git 仓库（分支 `main`，许可 GPL-3.0）；尚未配置远端，也未推送。

- **单仓结构**：包含 `redcloud-guide/`、`event-map-overlay/`、`doc/` 与根目录文档。
- **第三方仓库（Git submodule）**：
  - `external/tsorcRevamp-1.4.4-tracked` → `https://github.com/Zeodexic/tsorcRevamp.git`（分支 `1.4.4-tracked`，锁定 commit `ca0cf628`）。
  - `external/TerraMap` → `https://github.com/TerraMap/terramap.github.io.git`（分支 `main`，锁定 commit `19ef83a`）。
  - 克隆仓库请用 `git clone --recurse-submodules <repo-url>`；已克隆后补拉用 `git submodule update --init --recursive`。
- **不入库内容**（保留本地）：`archived-guide-xelvaa/`、`redcloud-guide/tools/` 下的历史探针 `_*` 与 `*0164*` / `*remix*` / `*chonggou*` 等中间产物、`tools/chonggou.wld` 及 `*.wld` / `*.twld`、`redcloud-guide/export/*.png` 手动导出截图。
- **大文件**：当前构建所需的 `tools/versions/1.7.11/` 数据、`assets/basemap.png` 与单文件版 `export/redcloud-guide-single.html` 直接以普通 Git 提交，未使用 Git LFS。
- **许可与第三方声明**：自制部分为 GPL-3.0，见 `LICENSE`；第三方署名与许可见 `THIRD_PARTY_NOTICES.md`。

发布前的最后一步只需在 GitHub 新建空仓库并添加远端后推送 `main`。
