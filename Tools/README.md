# PushBox QA Toolkit

面向 UE DataTable CSV 的推箱子关卡质量保障工具：校验结构规则、验证可解性并输出报告。

> 当前状态：**v0.5 统一工作台**。核心库只依赖 Python 标准库；Web 服务额外依赖 `requirements.txt` 中的 FastAPI/uvicorn/pytest/Playwright，压测依赖见 `requirements-load.txt`。
> 输入样本：`BoxPushingGame` 的 5 个 CSV 关卡（`demo1.csv` + `level_1.csv`–`level_4.csv`）。

## 快速开始

```bash
cd BoxPushingGame
Tools\.venv\Scripts\python.exe Tools\run_qa.py
```

输出：`Saved/QAReports/qa_report.json`、`Saved/QAReports/qa_report.html`。

## 傻瓜式一键工作台

- 双击项目根目录 `一键启动工作台.cmd`：启动本地工作台并自动打开浏览器（默认 `http://127.0.0.1:8000/`；端口占用时自动尝试 8001–8010）。
- 工作台顶部提供：**进入关卡编辑器**、**一键校验项目全部关卡**、**查看最新项目报告**；下方保留批量拖拽/多选 CSV 上传与结果表。
- 关卡编辑器地址：`http://127.0.0.1:8000/editor/`。Vue 3.5.48 已本地化到 `HtmlEditor/vendor/`，不依赖外网。
- 双击 `一键打开UE5工程.cmd` 通过系统 `.uproject` 关联打开 UE 工程（需要 UE 5.5 且已关联；本机未实际启动 UE 验证）。
- 启动器源码：`Tools/portal_launcher.py`；如已有一个工作台正在运行，会直接复用并打开浏览器。

## HTTP 服务（FastAPI）

已在本机创建项目专用环境 `Tools\.venv`（Python 3.12.14，依赖已安装）。若在新机器上第一次配置：用可用的 Python 3.10+ 完整路径创建 venv，然后安装依赖：

```bat
"C:\path\to\python.exe" -m venv Tools\.venv
Tools\.venv\Scripts\python.exe -m pip install -r Tools\requirements.txt
```

在 `BoxPushingGame` 根目录启动：

```bat
Tools\.venv\Scripts\python.exe -m uvicorn qa_service.app:app --app-dir Tools --host 127.0.0.1 --port 8000
```

- Web 页面：`http://127.0.0.1:8000/`
- OpenAPI：`http://127.0.0.1:8000/docs`
- `POST /api/levels/validate`：multipart `file` 上传 CSV。
- `GET /api/levels/{id}/report`：默认 JSON；`?format=html` 返回 HTML；`?download=true` 返回下载附件。
- `POST /api/levels/validate-batch`：multipart `files` 批量上传（1–20 个）；返回 `total`、`passed`、`failed`、`results[]`。
- `GET /api/batches/{id}/report`：批量汇总 JSON/HTML 报告，支持 `?format=html` 与 `?download=true`。
- `GET /api/project/status`：返回项目名、5 个 CSV 文件名、最新项目报告链接和 `editor_url`。
- `POST /api/project/validate-all`：一键校验 `HtmlEditor/DT_GameDataTable` 全部 CSV，写 `Saved/QAReports/qa_report.json/html`。
- 错误/警告条目统一为 `{"code": "...", "message": "...", "x": null, "y": null}`；资源类错误同样使用该结构。
- API 报告写入 `Saved/QAReports/api/{id}.json` 与 `{id}.html`（可用 `QA_REPORT_DIR` 覆盖）。
- 统一工作台 `/` 支持一键校验项目全部关卡、拖拽/多选 CSV、结果表（通过/失败、可解性、最少推箱数、错误码）和 HTML/JSON 报告下载；`/editor/` 提供原有关卡编辑器，`/reports/qa_report.html` 提供项目级报告。

## Locust 压测

压测依赖已安装在 `Tools\.venv`；新环境可执行 `.venv\Scripts\python.exe -m pip install -r requirements-load.txt`。

先在项目根目录启动服务：

```bat
set QA_REPORT_DIR=D:\Unreal Projects\BoxPushingGame\Saved\LoadTests\api_reports
Tools\.venv\Scripts\python.exe -m uvicorn qa_service.app:app --app-dir Tools --host 127.0.0.1 --port 8000
```

另开一个 CMD 窗口运行 Locust（10 并发用户、2 用户/秒爬坡、20 秒）：

```bat
cd /d "D:\Unreal Projects\BoxPushingGame\Tools"
if not exist ..\Saved\LoadTests mkdir ..\Saved\LoadTests
.venv\Scripts\python.exe -m locust -f locustfile.py --host http://127.0.0.1:8000 ^
  --headless -u 10 -r 2 -t 20s --only-summary ^
  --csv=..\Saved\LoadTests\locust --html=..\Saved\LoadTests\locust.html
```

场景：`POST /api/levels/validate`（demo1）后读取 JSON 报告，以及 `POST /api/levels/validate-batch`（demo1 + level_1）。

2026-12-24 本机实测（单 uvicorn worker，Windows，固定负载而非极限容量测试）：

| 指标 | 结果 |
|---|---|
| 并发用户 / 持续 | 10 users / 20 s |
| 总请求 | 2337 |
| 失败 | 0（0.00%） |
| 聚合吞吐 | 119.98 req/s |
| 平均 / 中位 / P95 / P99 / 最大 | 19.4 / 13 / 55 / 81 / 141 ms |
| validate（demo1） | 1067 请求，0 失败，均值 14.1 ms，P95 47 ms |
| GET 报告 JSON | 1064 请求，0 失败，均值 21.8 ms，P95 63 ms |
| validate-batch（2 文件） | 206 请求，0 失败，均值 34.7 ms，P95 59 ms |

结果文件在 `Saved\LoadTests\locust_10u_20s.html`、`_stats.csv`、`_stats_history.csv`、`_failures.csv`、`_console.txt`（已被 `.gitignore` 的 `Saved` 忽略）。

运行测试（pytest；包含 unittest 单元测试 + requests 接口测试 + Playwright UI 自动化）：

```bat
cd Tools
.venv\Scripts\python.exe -m pytest -q
```

覆盖率（pytest-cov）：

```bat
cd Tools
.venv\Scripts\python.exe -m pytest -q --cov=qa_toolkit --cov=qa_service --cov-report=term-missing --cov-report=xml:coverage.xml --cov-report=html:htmlcov
```

> 以上为 CMD 语法；PowerShell 中需在可执行文件路径前加 `&`，CMD 中直接写路径，否则会报“此时不应有 &。”。

当前结果（2026-12-24）：

- 5/5 个 CSV 关卡通过结构与可解性校验
- 最少推箱数：demo1=1、level_1=4、level_2=5、level_3=10、level_4=11
- 搜索状态数：3 / 5 / 170 / 41 / 783
- 自动化测试：`.venv\Scripts\python.exe -m pytest -q` → **31 passed, 5 subtests passed**（16 单元 + 12 接口 + 3 UI）
- 覆盖率：**84.62%**（门槛 75%；`qa_toolkit` + `qa_service`，pytest-cov）
- GitHub Actions：`.github/workflows/qa.yml`，运行真实关卡校验、pytest、pytest-cov，并归档 `Saved/QAReports/`、`Tools/coverage.xml`、`Tools/htmlcov/`
- Docker（可选）：仓库根目录 `docker compose up --build`；本机没有 Docker/WSL 且无管理员权限，无法本地构建；已加入 GitHub Actions `docker` job（`docker compose config` → `up --build` → 健康/API/页面冒烟）

## 已实现的校验

| 错误码 | 含义 |
|---|---|
| CSV001 | 缺少必需列（LevelNum/X/Y/ActorType） |
| CSV002 | 坐标或关卡号不是整数 |
| CSV003 | 坐标为负 |
| CSV004 | 未知 ActorType |
| CSV005 | 没有有效数据行 |
| GRID001 | 坐标重复 |
| GRID002 | 网格不完整（缺少坐标） |
| RULE001 | 玩家数量不等于 1 |
| RULE002 | 箱子数量与目标数量不相等 |
| RULE003 | 没有箱子或目标点 |
| RULE004 | 同一文件 LevelNum 不一致 |
| RULE005 | LevelNum <= 0（warning） |
| SOLVER001 | 关卡无解 |
| SOLVER002 | 超过搜索状态上限，未判定（warning） |

## 架构

```text
HtmlEditor/DT_GameDataTable/*.csv
      │
      ▼
 parser.py  ──►  rules.py  ──►  solver.py  ──►  report.py  ──►  CLI / JSON / HTML
     │              │              │
  结构解析        规则校验        可解性搜索
```

- `qa_toolkit/parser.py`：读取 CSV，处理表头、类型、重复坐标、网格完整性、LevelNum 一致性
- `qa_toolkit/rules.py`：玩家数量、箱子/目标数量等业务规则
- `qa_toolkit/solver.py`：推箱 BFS（玩家可达性压缩为连通域；状态 = 玩家位置 + 箱子集合；角落死锁剪枝）
- `qa_toolkit/report.py`：分析流水线、JSON/HTML 报告
- `qa_toolkit/cli.py`：`validate` 子命令，存在 error 时返回非零退出码，可作为 CI 质量门禁

## 里程碑

- [x] M0：CSV 解析 + 规则校验 + 求解器 + 报告 + CLI
- [x] M1：16 条同步单元/集成测试（unittest + pytest）
- [x] M2：pytest + pytest-cov（84.62%）+ GitHub Actions 工作流（`.github/workflows/qa.yml`）
- [x] M3：FastAPI 接口 + 统一工作台/一键校验全部关卡/编辑器入口 + requests 12 条接口测试 + Playwright 3 条 UI 测试（共 31 tests）
- [~] M4：Locust 固定负载压测已完成（10 users/20s，2337 请求，0 失败，119.98 req/s）；Dockerfile/compose 已提供并配置 CI 构建冒烟 job，本地仍缺 Docker 运行环境

详细技术路径见同目录 `QA_TECHNICAL_ROADMAP.md`。
