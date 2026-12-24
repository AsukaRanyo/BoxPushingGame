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
- 测试：`cd Tools && .\.venv\Scripts\python.exe -m pytest -q`（单元测试 16 + 接口测试 9 + Playwright UI 测试 1）；浏览器引擎测试：`node HtmlEditor/tests/qa_engine.test.js`（需 Node.js）。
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

  打开 `http://127.0.0.1:8000/` 使用上传页面；`/docs` 查看 OpenAPI 文档。
- API：
  - `POST /api/levels/validate`：multipart `file` 上传 CSV，返回 `id`、`passed`、`solvable`、`pushes`、`errors`、`warnings`、`report_url`。
  - `GET /api/levels/{id}/report`：默认返回 JSON；`?format=html` 返回 HTML；`?download=true` 带 `Content-Disposition: attachment` 下载报告。
  - 错误统一格式：`{"code": "...", "message": "...", "x": null, "y": null}`；`errors[]` / `warnings[]` 每项也是同一格式。
- Web 页面流程：选择 CSV → 开始校验 → 查看报告 → 下载报告；API 测试用真实 `uvicorn` 子进程 + `pytest + requests`，UI 测试用 Playwright（Chrome/Edge channel）覆盖该流程。
- API 报告保存在 `Saved/QAReports/api/{id}.json` 与 `{id}.html`。
- 当前测试：在 `Tools` 目录执行 `.venv\Scripts\python.exe -m pytest -q` → **26 passed, 5 subtests passed**。pytest-html/Allure 暂未接入（可选）。

> 以上命令按 **CMD** 语法给出；不要把 PowerShell 的 `&` 调用符复制进 CMD（会报“此时不应有 &。”）。在 PowerShell 中需要把可执行文件路径放在调用符 `&` 之后，或改用 `.\` 相对路径直接执行。

**已知问题**
<<<<<<< HEAD
- 在部分机器上，Epic Launcher/编辑器启动时可能卡在 "初始化 Python"；如果遇到该问题，可尝试使用任务管理器结束与 UE5 相关的 Python 进程（或全部 Python），然后重新启动编辑器。
- 若 `pip install` 报 `Fatal error in launcher: Unable to create process using ... Python311\\python.exe`：这是旧 Python 3.11 卸载/移动后留下的失效 pip launcher，不是项目问题。不要再用裸 `pip`/`pip3`；使用项目内 `Tools\.venv\Scripts\python.exe -m pip ...`，或重新安装官方 Python 3.12 并清理 PATH 中的 Python311 残留。

**贡献与扩展建议**
- 可扩展的方向：计时/计步评分系统、AI 干扰、CI 工作流、Locust/k6 性能压测、pytest-html/Allure 测试报告。
- 若要贡献代码：在创建分支后修改 `Source/` 中的 C++ 源文件并提交 Pull Request；对 Blueprint/资源改动请一并包含必要的说明和测试步骤。
=======
- 在部分机器上，Epic Launcher/编辑器启动时可能卡在 "初始化 Python"；如果遇到该问题，可尝试使用任务管理器结束与 UE5 相关的 Python 进程（或全部 Python），即可快速打开。

**贡献与扩展建议**
- 可扩展的方向：添加关卡目标（如箱子推到指定位置判定胜利）、计时/计步评分系统、AI 干扰、关卡编辑器工具、关卡/数据的自动化生成脚本。
>>>>>>> c09139d88a8986ff63784dcbc60cdc39421b5780

**参考**
- 项目文件：`BoxPushingGame.uproject`（项目配置）
- 编辑器脚本：`Content/Python/`（查看 `level_creator.py`、`DataTableCreator.py`）
<<<<<<< HEAD
=======

**视频演示**
- 【UE5.5推箱子小游戏以及其编辑器工具演示】https://www.bilibili.com/video/BV1doJg6kEG4?vd_source=e892ed89b31252b063298bc740fa6be6
>>>>>>> c09139d88a8986ff63784dcbc60cdc39421b5780
