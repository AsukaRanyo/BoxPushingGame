# PushBox QA Toolkit

面向 UE DataTable CSV 的推箱子关卡质量保障工具：校验结构规则、验证可解性并输出报告。

> 当前状态：**MVP 已完成**（Python 标准库，无第三方依赖）。
> 输入样本：`BoxPushingGame` 的 5 个 CSV 关卡（`demo1.csv` + `level_1.csv`–`level_4.csv`）。

## 快速开始

```bash
cd BoxPushingGame
Tools\.venv\Scripts\python.exe Tools\run_qa.py
```

输出：`Saved/QAReports/qa_report.json`、`Saved/QAReports/qa_report.html`。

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
- 错误/警告条目统一为 `{"code": "...", "message": "...", "x": null, "y": null}`；资源类错误同样使用该结构。
- API 报告写入 `Saved/QAReports/api/{id}.json` 与 `{id}.html`（可用 `QA_REPORT_DIR` 覆盖）。

运行测试（pytest；包含 unittest 单元测试 + requests 接口测试 + Playwright UI 自动化）：

```bat
cd Tools
.venv\Scripts\python.exe -m pytest -q
```

> 以上为 CMD 语法；PowerShell 中需在可执行文件路径前加 `&`，CMD 中直接写路径，否则会报“此时不应有 &。”。

当前结果（2026-12-24）：

- 5/5 个 CSV 关卡通过结构与可解性校验
- 最少推箱数：demo1=1、level_1=4、level_2=5、level_3=10、level_4=11
- 搜索状态数：3 / 5 / 170 / 41 / 783
- 自动化测试：`.\.venv\Scripts\python.exe -m pytest -q` → 26 passed, 5 subtests passed（16 单元 + 9 接口 + 1 UI）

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
- [~] M2：pytest done；coverage + GitHub Actions 待补
- [x] M3：FastAPI 接口 + 静态上传/报告页 + requests 接口测试 + Playwright UI 用例（26 tests）
- [ ] M4：Locust 压测、Docker、README/演示视频

详细技术路径见同目录 `QA_TECHNICAL_ROADMAP.md`。
