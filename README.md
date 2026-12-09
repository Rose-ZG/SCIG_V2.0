# 知构引擎（SCIG）

SCIG 是一个面向小样本实验数据的科研决策辅助工具。它以温度和转化率数据为输入，比较候选模型，检查拟合结果的稳定性，标记潜在异常，并给出下一步实验建议。证据不足时，系统会说明原因并保留判断。

## 快速开始

需要 Python 3.10 或更高版本。在仓库根目录运行：

```shell
python -m pip install -e .
python main.py
```

打开 <http://127.0.0.1:8000>。可以先查看内置演示，再导入自己的 CSV 或 JSON 数据。分析至少需要 4 行有效数据，每行包含温度（`temperature`）和转化率（`conversion`）。默认单位为摄氏度和 0–1 的比例值。

分析结果可导出为 Markdown 或 DOCX 报告。

## 部署与测试

FastAPI 服务可用 `python -m uvicorn backend.server:app` 启动，接口文档位于 `/docs`。生产环境变量见 [配置模板](.env.production.example)。可通过 PostgreSQL 持久化会话和审计记录，DeepSeek 配置用于对话功能。

运行测试：

```shell
python -m unittest discover -s tests -v
```
