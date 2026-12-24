推箱子关卡编辑器

快速使用说明：

1. 在编辑器（推荐vscode）中打开此文件夹。
2. 直接用浏览器打开 [index.html](index.html)。可以右键文件 -> 在默认浏览器中打开（或使用 Live Server 扩展）。
3. 在左侧拖拽图块到网格，或点击图块后在网格上拖动绘制。设置宽度/高度后点击重置会重建空白网格。
4. 点击“导出 CSV”会生成与 demo1.csv 相同格式（包含行序号、LevelNum、X、Y、ActorType）的文件。

注意UE5 编辑器通常需要手动刷新 Content Browser 或对目标 DataTable 执行重新导入，才能把新的 CSV 应用到 DT_GameDataTable 资产上。
示例文件：demo1.csv

**质量校验（2026-12 新增）**

- 点击 **校验当前关卡**：检查玩家数量、箱子/目标数量、关卡号，并运行推箱子 BFS 判断是否可解；右侧面板显示可解性、最少推箱数、搜索状态数与错误列表。
- 点击 **导入 CSV**：读取已有 `DT_GameDataTable/*.csv` 进入编辑器；解析失败会给出错误提示。导入成功会自动校验。
- 校验会随编辑自动失效；**导出 CSV 前会自动重新校验**，未通过时会弹出确认。
- 错误坐标会在网格上以橙色描边标出；如 "达到状态上限" 会显示“未判定”，不等同于“无解”。
- 浏览器端规则与 `Tools/qa_toolkit`（Python）保持一致；Python 版还支持目录批量扫描、JSON/HTML 报告与 CI 退出码。
- 运行浏览器端引擎测试：`node HtmlEditor/tests/qa_engine.test.js`（需 Node.js）。

**一键启动与统一工作台（2026-12）**

- 推荐双击项目根目录 `一键启动工作台.cmd`，浏览器打开 `http://127.0.0.1:8000/` 后点击“进入关卡编辑器”，或直接访问 `http://127.0.0.1:8000/editor/`。
- Vue 3.5.48 已本地化到 `vendor/vue.global.prod.js`，无需外网 CDN；`index.html` 通过相对路径加载本地 Vue。
- 工作台提供“一键校验项目全部关卡”“查看最新项目报告”以及批量 CSV 上传；编辑器中的“导出 CSV”仍保持原有格式，重新导入 UE DataTable 后生效。

**Python 批量校验**

在 BoxPushingGame 根目录下运行：

```bash
python Tools/run_qa.py
```

结果写入 `Saved/QAReports/qa_report.json` 与 `qa_report.html`；也可在 Unreal Editor 的 Python 控制台执行 `import level_qa; level_qa.run()`（`Content/Python/level_qa.py`）。
