# 推箱子关卡质量保障平台（测试开发版）— 技术路径与更新

> 更新：2026-12-24  
> 定位：**测试开发作品项目**。不是“做一个小游戏”，而是围绕推箱子关卡数据做校验、可解性验证、自动化测试与质量报告。  
> 当前状态：**v0.5 统一工作台**。Python 库 `Tools/qa_toolkit/`、FastAPI 服务 `Tools/qa_service/`、统一工作台（项目状态/一键校验全部关卡/批量上传/报告）、`/editor/` 关卡编辑器入口、GitHub Actions、Docker 配置与 Locust 压测均已落地；`pytest -q` 共 **31 passed, 5 subtests passed**（16 单元 + 12 接口 + 3 Playwright UI），pytest-cov 覆盖率 **84.62%**（阈值 75%）。5 个现有 CSV 关卡通过校验与可解性验证。Locust 固定负载：10 用户/20 秒、2337 请求、0 失败、119.98 req/s、P95 55 ms；Docker 本地无引擎，已加 CI 构建冒烟 job。

---

## 1. 为什么这个项目适合测开

它同时回答面试官最关心的四件事：

1. **测试思维**：CSV 表头、坐标、网格完整性、玩家数量、箱子/目标数量、LevelNum 一致性、可解性——这些不是背概念，是真实 risk-based check。
2. **自动化能力**：把手工检查、试玩验证变成可重复的 CLI/单元测试/集成测试。
3. **工程能力**：Python 模块化、BFS 状态搜索、报告输出、错误码、退出码、可接 CI。
4. **差异化**：项目来自你自己的 UE 关卡编辑器和 DataTable 管线，不是套模板的“电商测试”。

面试叙事：**“我做关卡编辑器时，关卡数据只能靠手工检查；我把它做成了可自动校验、可判定无解、可批量回归、可生成报告的平台。”**

---

## 2. 当前 MVP 已完成什么

对应代码：

```text
pushbox-qa-toolkit/
├─ qa_toolkit/
│  ├─ models.py       # Issue / Level / ParseResult / SolveResult
│  ├─ parser.py       # CSV → grid，表头/类型/重复坐标/完整性
│  ├─ rules.py        # 玩家/箱子/目标/LenvlNum 规则
│  ├─ solver.py       # 推箱 BFS（可达性压缩 + 角落死锁剪枝）
│  ├─ report.py       # 分析流水线、JSON / HTML 报告
│  ├─ cli.py          # python -m qa_toolkit validate ...
│  └─ __main__.py
├─ tests/
│  └─ test_qa_toolkit.py
├─ HtmlEditor/DT_GameDataTable/  # 5 个现有 UE DataTable CSV 关卡（demo1 + level_1..4）
├─ reports/           # qa_report.json / qa_report.html
└─ README.md
```

### 已实现功能

- 错误码校验（14 条）：
  - CSV001 缺列、CSV002 非整数、CSV003 负坐标、CSV004 未知 ActorType、CSV005 空文件
  - GRID001 重复坐标、GRID002 网格不完整、RULE004 LevelNum 不一致
  - RULE001 玩家数≠1、RULE002 箱子数≠目标数、RULE003 缺箱子/目标、RULE005 LevelNum≤0
  - SOLVER001 无解、SOLVER002 搜索超上限
- 可解性：基于 `(玩家位置, 箱子集合)` 的推箱 BFS；玩家移动压缩成 flood-fill；每次边只对应一次箱子推动；角落死锁剪枝。
- 输出：终端摘要 + JSON + HTML 报告；CLI 发现 error 时返回非零退出码。
- 自动化测试：16 条 `unittest.TestCase`（pytest 也可直接发现），覆盖解析、规则、求解和集成。
- 当前实测：5 个现有 CSV 关卡 `passed=true`，最少推箱数 1、4、5、10、11；搜索状态 3、5、170、41、783；测试 16/16 通过。
- **合并升级**：`HtmlEditor` 新增“校验当前关卡”“导入 CSV”“质量面板”，编辑后自动失效校验，导出前自动重新校验；`Tools/run_qa.py` 与 `Content/Python/level_qa.py` 提供批量报告入口。
- **v0.2 Web 服务**：`qa_service/app.py` 提供 `POST /api/levels/validate` 与 `GET /api/levels/{id}/report`；错误统一 `{code, message, x, y}`；报告落盘到 `Saved/QAReports/api/`；静态页提供上传、校验、查看与下载。
- **v0.2 测试分层**：pytest + requests 接口用例 9 条（正常/空文件/缺列/未知类型/多玩家/箱数不等/无解/404/422），Playwright E2E 1 条（上传→校验→查看报告→下载），全部通过。
- **v0.3 批量 Web + CI**：`POST /api/levels/validate-batch` 与 `GET /api/batches/{id}/report`；前端支持拖拽/多选 CSV、结果表、HTML/JSON 汇总下载；接口测试 11 条、Playwright UI 测试 2 条；`.github/workflows/qa.yml` 跑 pytest/pytest-cov、真实关卡校验并归档报告；提供 `Dockerfile` 与 `docker-compose.yml`。
- **v0.4 Locust + Docker CI**：`locustfile.py`、`requirements-load.txt`；10 并发 20 秒实测 2337 请求、0 失败、119.98 req/s、P95 55 ms、P99 81 ms；CI 新增 `docker` job（compose config → build/up → health/API/页面冒烟 → down）。本机没有 Docker/WSL 且无管理员权限，Docker 尚未本地实际构建。
- **v0.5 统一工作台**：`GET /api/project/status`、`POST /api/project/validate-all`；根路径 `/` 为工作台，含“进入关卡编辑器”“一键校验项目全部关卡”“查看最新项目报告”快捷入口，原批量上传/结果表保留；`/editor/` 挂载原 HtmlEditor，Vue 3.5.48 本地化到 `HtmlEditor/vendor/`；双击 `一键启动工作台.cmd` 自动启动并打开浏览器，`一键打开UE5工程.cmd` 通过 `.uproject` 关联启动。测试 31（16 单元 + 12 接口 + 3 UI），覆盖率 84.62%。

### 当前未做（不要写进已完成简历）

- GitHub 托管 runner 上的实际 CI 运行结果/badge（工作流已配置，本地等价步骤通过）
- Docker 本地实际构建验证（本机未安装 Docker/WSL）；GitHub 托管 runner 实跑确认
- Vue 3 上传页（当前为轻量静态 HTML/JS）
- pytest-html / Allure 测试报告（当前保留业务 JSON/HTML 报告，未接测试报告插件）
- 真实缺陷单（目前 5 个现有 CSV 关卡没有数据缺陷）

---

## 3. 技术路线（从 MVP → 可展示作品）

### 第 1 阶段：核心引擎（已完成）

**目标**：让平台能判断“一个关卡数据是否合法、是否可解”。

- 输入：UE DataTable 兼容 CSV（列：`行命名, LevelNum, X, Y, ActorType`；值：Wall/Empty/Player/Box/Goal）。
- 输出：逐关卡结果 + 错误码列表 + 可解性 + 最少推箱数 + 搜索状态数。
- 设计要点：
  - 用错误码而不是只抛异常，便于报告/回归/测试断言；
  - 结构错误与业务规则分开，避免把“CSV 解析失败”误报成“关卡无解”；
  - 求解器用可复现的确定性 BFS，便于测试最少推箱数；
  - `SolveResult.solvable=None` 表示超状态上限，不把“未判定”当“无解”。

**面试可答的难点**：

1. 为什么用 BFS 而不是人肉试玩？——需要可重复、可批量、能给出最少推箱数和状态数。
2. 为什么状态不含完整路径/玩家历史？——玩家在同一个连通区域内换位不影响后续推箱，压缩状态能减少搜索。
3. 角落死锁剪枝：箱子到达非目标格的角落就永远推不出来，直接剪掉。
4. 如何避免假阳性？——先做结构检查；结构错误不进入求解；可达性只在非墙非箱子格上做 BFS。

### 第 2 阶段：接口 + 测试分层（已完成）

- 把 `qa_core` 稳定为可被 Web 调用的服务。
- 增加 FastAPI：
  - `POST /api/levels/validate`（multipart 上传 CSV）
  - `GET /api/levels/{id}/report`
  - 统一错误格式：`{code, message, x, y}`
- 测试分层：
  - 单元测试：规则/求解器（已完成）
  - 接口测试：pytest + requests，覆盖正常、空文件、缺列、未知类型、多玩家、箱数不等、无解
  - UI 自动化：Playwright 覆盖“上传→校验→查看报告→下载报告”
- 报告：保留现有 JSON/HTML；可接入 pytest-html/Allure（可选）。

**验收（已达成）**：uvicorn 启动，上传 5 个现有 CSV 关卡得到 5 个可解结果；接口用例 12 条（加 UI 3 条）= 31 项测试全绿；pytest-cov 覆盖率 84.62%。

### 第 3 阶段：Web 页面 + CI（已完成）

- 前端：当前实现为轻量静态 HTML/CSS/JS 上传页（未使用 Vue 3）：
  - 批量拖入 CSV；
  - 表格显示通过/失败、错误码、可解性、最少推箱数；
  - 下载 HTML/JSON 报告。
- CI：GitHub Actions：
  - `python -m unittest discover` 或 `pytest`；
  - 运行真实关卡校验并归档 `reports/`；
  - 代码覆盖率（pytest-cov）。
- Docker（可选）：`Dockerfile` + `docker compose up` 启动 API + 前端。

**注意**：只有在真的配置成功后才在简历写“GitHub Actions 自动跑测试/归档报告”。

**当前状态**：工作流 `.github/workflows/qa.yml` 已配置（pytest + pytest-cov + `Tools/run_qa.py` + artifact 上传 `Saved/QAReports/`、`Tools/coverage.xml`、`Tools/htmlcov/`；另有 `docker` job 执行 compose 配置检查、构建启动与冒烟）；本地已执行 QA job 等价命令，远端托管 runner 仍需 push 后确认。Docker 文件已通过 YAML 解析与 Dockerfile 静态解析；本机未安装 Docker，未做容器实际构建验证。

### 第 4 阶段：性能/稳定性 + 面试包装（约 1–2 天）

- **性能（已完成固定负载）**：Locust 场景见 `Tools/locustfile.py`；10 用户、2 用户/秒、20 秒实测 2337 请求、0 失败（0.00%）、119.98 req/s、平均 19.4 ms、中位 13 ms、P95 55 ms、P99 81 ms、最大 141 ms；分接口：validate（demo1）1067 请求/均值 14.1 ms/P95 47 ms，GET report 1064 请求/均值 21.8 ms/P95 63 ms，validate-batch（2 文件）206 请求/均值 34.7 ms/P95 59 ms。为单 worker 固定负载，不代表极限容量。
- **测试数据**：保留真实关卡 + 正向/负向样例（合法、无解、重坐标、缺格、非法类型、多玩家、箱数不等、空文件）。
- **演示视频**：60–90 秒：
  1. 编辑器里做一次错误关卡 → 上传 → 平台报错；
  2. 修复后上传 → 通过 → 显示可解/最少推箱数；
  3. 5 个现有 CSV 关卡批量跑通，展示 HTML 报告。
- **缺陷单**：如果后续用变异数据测出控制器/关卡问题，写成 issue：复现步骤、预期/实际、严重级别、修复提交、回归用例。没有真实缺陷就写“目前 5 个现有 CSV 关卡全部合法、可解”，不要编。

---

## 4. 建议的验收指标

- 规则错误码：14 条；
- 自动化测试：当前 31 passed + 5 subtests（16 单元 + 12 接口 + 3 Playwright UI）；pytest-cov 覆盖率 84.62%（阈值 75%）；
- 真实关卡：5/5 通过；
- 最少推箱数：1 / 4 / 5 / 10 / 11（当前实测）；
- CLI：error 返回非零退出码；
- Web API：multipart 上传、JSON/HTML 报告、download、统一错误格式均已验证；
- 后续（完成再写）：GitHub 托管 runner 的实际 CI 状态、Docker 实际构建验证。

**所有指标都以实际运行结果为准；不要提前写未来功能。**

---

## 5. 简历更新（测试开发版，内容已核实）

### 项目标题

**推箱子关卡质量保障平台｜个人项目｜Python · FastAPI · pytest · Playwright · BFS · CSV 数据校验**

### 可直接使用的 4 条 bullet

- **关卡质量校验**：独立开发面向 UE DataTable CSV 的校验工具，实现表头/字段/坐标/网格完整性/玩家数量/箱子与目标数量/关卡号一致性等 14 类错误码，支持目录批量扫描与终端/JSON/HTML 报告；5 个现有 CSV 关卡完成校验。
- **可解性验证**：实现基于玩家可达性压缩的推箱 BFS（状态=玩家位置+箱子集合，角落死锁剪枝），输出可解性、最少推箱数与搜索状态数；5 个现有 CSV 关卡均通过，最少推箱数分别为 1/4/5/10/11。
- **Web 服务**：基于 FastAPI 封装 `qa_toolkit`，提供 `POST /api/levels/validate`（multipart 上传 CSV）与 `GET /api/levels/{id}/report`（JSON/HTML/download）；错误/警告统一为 `{code, message, x, y}`，报告落盘到 `Saved/QAReports/api/`。
- **测试分层**：pytest + requests 接口测试 12 条（含批量与项目一键校验）；Playwright UI 自动化 3 条覆盖“批量上传/拖拽→校验→查看报告→下载 HTML/JSON”以及统一工作台的一键校验和编辑器入口；`pytest -q` 共 **31 passed, 5 subtests passed**，pytest-cov 覆盖率 84.62%。
- **CI / 工程化**：GitHub Actions `.github/workflows/qa.yml` 运行真实关卡校验、pytest + pytest-cov 并归档 JSON/HTML 与覆盖率报告；另有 Docker job（compose config → up --build → 健康/API/页面冒烟 → down）；提供 `.dockerignore`、`Dockerfile`、`docker-compose.yml`。
- **性能压测**：Locust 固定负载 10 用户/20 秒，2337 请求、0 失败、119.98 req/s、P95 55 ms、P99 81 ms、最大 141 ms；结果在 `Saved/LoadTests/`。

### 诚实边界

- 当前已接入 FastAPI、pytest、requests、Playwright、pytest-cov、GitHub Actions 工作流、Locust 压测，并提供 Docker 配置与 CI 构建 job；**未实际验证** GitHub 托管 runner 与 Docker 构建（本机无 Docker/WSL/管理员权限），**未接入** Allure/pytest-html。
- 上传页为轻量静态 HTML/JS（不是 Vue 3）；已有 `HtmlEditor/qa-engine.js` 是独立的浏览器端校验，不要写成“Vue 3 上传页已完成”。
- 项目不包含“真实用户数/完课率”等无依据指标。

### 面试 3 分钟讲法

1. **背景**：做 UE 关卡编辑器导出 CSV，手工检查玩家、箱子、目标、重坐标、无解关卡很麻烦。
2. **方案**：parser → rules → solver → report → CLI；错误码化、可回归、可 CI。
3. **难点**：BFS 状态空间压缩和角落死锁；如何区分结构错误与无解；`solvable=None` 和 `False` 区别。
4. **结果**：31 项测试全过，覆盖率 84.62%，5 个现有 CSV 关卡通过，最少推箱数 1/4/5/10/11，HTML/JSON 报告可查；统一工作台的一键校验与编辑器入口已验证。
5. **不足/下一步**：GitHub 托管 runner 实际运行、Docker 构建、Allure/pytest-html 仍待补强；固定负载压测已完成，但未做极限/soak 测试。

---

## 6. 下一步执行顺序（最短路径）

1. 把当前改动 push 后确认 GitHub Actions 实际运行并归档 artifact；安装 Docker Desktop 后实际构建镜像并跑 docker job 等价步骤。
2. 接 pytest-html/Allure（可选）；可继续做更高并发/更长时间的 Locust 压测。
3. 录屏：上传非法 CSV 触发错误 → 修复 → 通过 → 查看/下载报告。
4. 把统一工作台、接口测试 12 条、Playwright 3 条、31 项测试、84.62% 覆盖率写进简历。
