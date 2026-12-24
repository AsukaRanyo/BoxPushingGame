# BoxPushingGame

BoxPushingGame 是一个基于 Unreal Engine 5 的简易推箱子（箱子推动）示例项目，包含第三人称角色、若干示例关卡、UI 和用于内容生成的 Python 编辑器脚本。

**引擎与依赖**
- **Engine:** Unreal Engine 5.5（见 `BoxPushingGame.uproject` 中的 `EngineAssociation`）
- **代码模块依赖:** `EnhancedInput`（详见 `Source/BoxPushingGame/BoxPushingGame.Build.cs`）

**项目概览**
- 游戏类型：第三人称视角的推箱子样例（基于第三人称模板改造）
- 包含内容：多个关卡地图（Level0..Level3、L_UI 等）、Blueprint、材质、UI 资源、编辑器用的 Python 脚本，以及关卡质量校验工具

**主要目录（简要）**
- `Source/`：C++ 源码，包含 `BoxPushingGame` 模块和角色、GameMode 实现。
- `Content/Level/`、`Content/Fab/Level/`：示例关卡与地图文件（.umap / .uasset，二进制资源由编辑器管理）。
- `Content/BluePrint/`：Blueprint 与数据表模板（主要）。
- `Content/Python/`：编辑器辅助脚本（`level_creator.py`、`DataTableCreator.py`），用于基于模板批量创建关卡与 DataTable。
- `HtmlEditor/`：Vue 3 关卡编辑器；内置质量校验/可解性验证（`qa-engine.js`），可导入已有 CSV 并导出 DataTable 兼容 CSV。
- `Tools/qa_toolkit/`：Python 端的关卡质量保障库（与浏览器端规则一致）。

**傻瓜式一键启动（推荐）**
1. 双击项目根目录的 `一键启动工作台.cmd`：自动启动本地服务并打开浏览器工作台 `http://127.0.0.1:8000/`（端口被占用会自动换下一个）。
2. 工作台顶部有 3 个快捷入口：**进入关卡编辑器**、**一键校验项目全部关卡**、**查看最新项目报告**。
3. 下方保留批量上传：拖拽/多选多个 CSV → 校验 → 表格 → 查看/下载 HTML/JSON 报告。
4. 关卡编辑器 Vue 3 已本地化到 `HtmlEditor/vendor/`，不依赖外网 CDN。也可直接访问 `http://127.0.0.1:8000/editor/`。
5. 双击 `一键打开UE5工程.cmd` 可通过系统 `.uproject` 关联打开 UE 工程（需要已安装 UE 5.5 并正确关联 `.uproject`；本机未实际启动 UE 验证）。

**快速开始（在 Windows 上）**
1. 安装并启动 Unreal Engine 5.5。
2. 双击 `BoxPushingGame.uproject` 打开项目，或在 Epic Games Launcher 中选择关联的 Engine 版本打开。
3. 若首次打开需要生成/更新 Visual Studio 项目：打开项目目录，右键选择 "Generate Visual Studio project files" 或使用 Unreal 的菜单来生成解决方案，然后用 Visual Studio 打开 `BoxPushingGame.sln` 并编译。

**运行与调试**
- 在 Unreal Editor 中：点击 "Play" 在编辑器内运行。可以切换不同地图进行测试（`Content/Level/` 下的关卡）。
- 在 Visual Studio 中：选择 `UnrealEditor` 或相应目标进行调试（按需参考 Unreal 官方文档）。

**控制（默认）**
- 移动：W/A/S/D
- 视角：鼠标移动
- 跳跃：空格键
- 推箱子：靠近可推动的箱子并移动（游戏使用物理/碰撞检测实现箱子推动效果）

**编辑器脚本说明**
- `Content/Python/level_creator.py`：基于模板关卡复制并创建新关卡的示例脚本，适合在编辑器的 Execute Python Script 节点或直接在编辑器 Python 控制台中运行。
- `Content/Python/DataTableCreator.py`：基于模板 DataTable 复制生成新的 DataTable 资产的脚本。
- `Content/Python/level_qa.py`：在 Unreal Python 控制台执行 `import level_qa; level_qa.run()`，批量校验 `HtmlEditor/DT_GameDataTable/*.csv`，报告输出到 `Saved/QAReports/`。

**关卡质量保障（2026-12 新增）**
- 浏览器端：打开 `HtmlEditor/index.html`，点击“校验当前关卡”可检查玩家数、箱子/目标数量、LevelNum 并运行推箱子 BFS 判断是否可解；右侧面板显示可解性、最少推箱数、搜索状态数和错误列表。可点击“导入 CSV”载入已有 `DT_GameDataTable` 文件。
- 导出前会自动重新校验；校验未通过会弹出确认。编辑会清空旧校验结果。
- Python 端（批量、可接 CI）：在项目根目录运行

  ```bash
  Tools\.venv\Scripts\python.exe Tools\run_qa.py
  ```

  报告写入 `Saved/QAReports/qa_report.json` 和 `qa_report.html`；存在错误时命令返回非零退出码。
- 当前 5 个 CSV（demo1 + level_1..4）全部通过：可解，最少推箱数分别为 1/4/5/10/11。
- 测试：`cd Tools && .\.venv\Scripts\python.exe -m pytest -q`（单元测试 16 + 接口测试 12 + Playwright UI 测试 3）；浏览器引擎测试：`node HtmlEditor/tests/qa_engine.test.js`（需 Node.js）。
- 错误码/规则：CSV001–CSV005、GRID001–GRID002、RULE001–RULE005、SOLVER001–SOLVER002（详见 `Tools/README.md`）。

**HTTP 服务（FastAPI，2026-12 新增）**
- 已在本机创建项目专用虚拟环境 `Tools\.venv`（Python 3.12.14），依赖已装好。若在新机器上第一次配置：先安装 Python 3.10+，再用**可用解释器的完整路径**创建环境：

  ```bat
  "C:\path\to\python.exe" -m venv Tools\.venv
  Tools\.venv\Scripts\python.exe -m pip install -r Tools\requirements.txt
  ```

- 在项目根目录启动：

  ```bat
  Tools\.venv\Scripts\python.exe -m uvicorn qa_service.app:app --app-dir Tools --host 127.0.0.1 --port 8000
  ```

  打开 `http://127.0.0.1:8000/` 使用**统一工作台**；`/editor/` 是关卡编辑器；`/reports/qa_report.html` 是项目报告；`/docs` 查看 OpenAPI 文档。
- API：
  - `POST /api/levels/validate`：multipart `file` 上传 CSV，返回 `id`、`passed`、`solvable`、`pushes`、`errors`、`warnings`、`report_url`。
  - `GET /api/levels/{id}/report`：默认返回 JSON；`?format=html` 返回 HTML；`?download=true` 带 `Content-Disposition: attachment` 下载报告。
  - `POST /api/levels/validate-batch`：multipart `files` 一次上传 1–20 个 CSV，返回 `id`、`total`、`passed`、`failed`、`results[]` 与批量 `report_url`。
  - `GET /api/batches/{id}/report`：批量汇总报告，同样支持 `?format=json|html` 与 `?download=true`。
  - `GET /api/project/status`：返回项目名、`HtmlEditor/DT_GameDataTable` 关卡数量/文件名、最新报告链接和 `editor_url`。
  - `POST /api/project/validate-all`：一键校验项目全部 CSV，生成 `Saved/QAReports/qa_report.json/html` 并返回统一批量结果。
  - 错误统一格式：`{"code": "...", "message": "...", "x": null, "y": null}`；`errors[]` / `warnings[]` 每项也是同一格式。
- Web 页面流程：拖拽或选择多个 CSV → 开始批量校验 → 表格显示通过/失败、可解性、最少推箱数、错误码 → 查看汇总报告 → 下载 HTML/JSON 报告；每行也可查看单关卡详情。
- API 报告保存在 `Saved/QAReports/api/{id}.json` 与 `{id}.html`。
- 测试分层：`pytest + requests` 真实 HTTP 接口测试 12 条，Playwright（本机 Chrome/Edge，CI 可回退到 Chromium）UI 测试 3 条；**31 项全部通过**。
- 覆盖率：在 `Tools` 目录执行 `.venv\Scripts\python.exe -m pytest -q --cov=qa_toolkit --cov=qa_service --cov-report=term-missing` → 当前 **84.62%**（门槛 75%）。`pytest-html/Allure` 暂未接入（可选）。
- CI：`.github/workflows/qa.yml`，Python 3.12；`qa` job 安装依赖 → Playwright Chromium → 运行 `Tools/run_qa.py` 生成真实关卡 JSON/HTML 报告 → pytest + pytest-cov → 上传 `Saved/QAReports/`、`Tools/coverage.xml`、`Tools/htmlcov/`；`docker` job 执行 `docker compose config` → `docker compose up --build -d` → 健康/API/页面冒烟 → `docker compose down`。本地已执行 qa job 等价命令；GitHub 托管 runner 上的实际运行需 push 后确认。
- Docker（可选）：仓库根目录提供 `Dockerfile` 与 `docker-compose.yml`，`docker compose up --build` 后访问 `http://127.0.0.1:8000/`。当前机器未安装 Docker/WSL 且无管理员权限，**未完成本地实际构建**；已通过 YAML 解析和 Dockerfile 静态解析检查，并在 CI 中配置了构建冒烟 job。

**Locust 压测（2026-12-24）**
- 场景与运行命令见 `Tools/README.md` 和 `Tools/locustfile.py`。
- 实测（10 并发用户、2 用户/秒爬坡、20 秒，单 uvicorn worker，本机 Windows）：**2337 请求，0 失败（0.00%），119.98 req/s，平均 19.4 ms，中位 13 ms，P95 55 ms，P99 81 ms，最大 141 ms**。
- 混合场景：`POST /api/levels/validate`（demo1）+ `GET /api/levels/{id}/report`，以及 `POST /api/levels/validate-batch`（demo1 + level_1）。这是固定负载测试，不代表服务器极限容量。
- 结果：`Saved/LoadTests/locust_10u_20s.html`、`locust_10u_20s_stats.csv`、`locust_10u_20s_console.txt`。

> 以上命令按 **CMD** 语法给出；不要把 PowerShell 的 `&` 调用符复制进 CMD（会报“此时不应有 &。”）。在 PowerShell 中需要把可执行文件路径放在调用符 `&` 之后，或改用 `.\` 相对路径直接执行。

**已知问题**
- 在部分机器上，Epic Launcher/编辑器启动时可能卡在 "初始化 Python"；如果遇到该问题，可尝试使用任务管理器结束与 UE5 相关的 Python 进程（或全部 Python），然后重新启动编辑器。
- 若 `pip install` 报 `Fatal error in launcher: Unable to create process using ... Python311\\python.exe`：这是旧 Python 3.11 卸载/移动后留下的失效 pip launcher，不是项目问题。不要再用裸 `pip`/`pip3`；使用项目内 `Tools\.venv\Scripts\python.exe -m pip ...`，或重新安装官方 Python 3.12 并清理 PATH 中的 Python311 残留。

**贡献与扩展建议**
- 可扩展的方向：计时/计步评分系统、AI 干扰、更高并发/长时间 soak 压测、pytest-html/Allure 测试报告、Docker 镜像体积优化。
- 若要贡献代码：在创建分支后修改 `Source/` 中的 C++ 源文件并提交 Pull Request；对 Blueprint/资源改动请一并包含必要的说明和测试步骤。
<<<<<<< HEAD
=======
- 在部分机器上，Epic Launcher/编辑器启动时可能卡在 "初始化 Python"；如果遇到该问题，可尝试使用任务管理器结束与 UE5 相关的 Python 进程（或全部 Python），即可快速打开。
- 可扩展的方向：添加关卡目标（如箱子推到指定位置判定胜利）、计时/计步评分系统、AI 干扰、关卡编辑器工具、关卡/数据的自动化生成脚本。
=======
>>>>>>> 4377420 (保存当前改动)

**参考**
- 项目文件：`BoxPushingGame.uproject`（项目配置）
- 编辑器脚本：`Content/Python/`（查看 `level_creator.py`、`DataTableCreator.py`）

**视频演示** 
