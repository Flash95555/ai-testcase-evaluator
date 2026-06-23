# AI 生成测试用例质量评测系统 v0.3.1

[![CI](https://github.com/Flash95555/ai-testcase-evaluator/actions/workflows/ci.yml/badge.svg)](https://github.com/Flash95555/ai-testcase-evaluator/actions/workflows/ci.yml)

一个基于 Streamlit 的本地 AI 测试工作台。输入“需求 + AI 生成的 JSON 测试用例”，系统从以下维度评分：

- 结构完整性
- 需求覆盖率
- 边界/异常风险覆盖
- 可执行性
- 幻觉（需求外功能）检测

首批 JSONL 数据集包含 5 条需求，其中 3 条达标、1 条故意制造低覆盖、1 条故意制造幻觉。报告会给出每个样本的分数、未覆盖需求点、命中的需求外词和失败类型。

## 快速开始

要求 Python 3.10 或更高版本。

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e .
```

启动工作台：

```powershell
streamlit run app/streamlit_app.py
```

浏览器中可使用：

- 评测工作台：动态维护覆盖点和需求外功能词，执行并保存评测。
- 历史记录：按项目、通过状态和失败类型过滤，查看完整详情。
- 数据集管理：导入、导出兼容 v0.2 schema 的 JSONL。
- Prompt 对比：按需求比较不同 Prompt 版本和模型得分。
- AI 产品测试报告生成器：关联评测结果、记录人工执行与 Bug，并导出 Markdown、DOCX 和 PDF。

本地数据默认保存在 `data/ai_test_eval.db`。无需配置外部数据库。
点击“开始评测”后，结果会自动保存到本地数据库并出现在历史记录页面。

如果报告生成器提示缺少 `docx` 或 `reportlab`，请停止 Streamlit，在同一终端执行：

```powershell
python -m pip install -e .
python -m streamlit run app/streamlit_app.py
```

命令行生成评分报告：

```powershell
python scripts/run_eval.py
```

报告写入 `reports/eval_report.json`。脚本默认只生成报告并正常退出；在 CI 中可启用质量门禁：

```powershell
python scripts/run_eval.py --fail-on-quality-gate
```

运行自动化回归测试：

```powershell
pytest -q
```

## 持续集成

GitHub Actions 在 push 或 pull request 到 `main` 时运行，并使用 Python 3.10、3.11、3.12 矩阵执行：

1. 安装项目：`python -m pip install -e .`
2. 运行全部测试：`pytest -q`
3. 对 `data/eval_cases/quality_gate_v1.jsonl` 执行质量门禁

`testcase_generation_v1.jsonl` 保留通过和预期失败样本，用于 evaluator 自身的规则回归；`quality_gate_v1.jsonl` 只包含预期通过样本，用于阻止质量下降。

## 本地开发流程

```bash
git checkout -b feature/xxx
pytest -q
git add .
git commit -m "feat: describe the change"
git push -u origin feature/xxx
```

推送后在 GitHub 上打开 Pull Request，目标分支选择 `main`，等待 CI 全部通过后再合并。

当前质量门禁包括：AI 输出合法、总分达标、覆盖率达标、可执行性达标、风险覆盖达标，并且不能命中任何需求外功能词。失败类型统一为 `invalid_ai_output`、`low_coverage`、`hallucination`、`score_below_threshold`、`low_executability` 和 `low_risk_coverage`。

## 数据格式

每行是一条独立 JSON 记录：

```json
{
  "id": "LOGIN_001",
  "feature": "用户登录",
  "requirement": "需求原文",
  "risk_tags": ["security", "boundary", "negative"],
  "golden": {
    "coverage_items": [
      {
        "id": "LOGIN_COV_01",
        "description": "正确登录后进入首页",
        "match_type": "all",
        "keywords": ["登录成功", "进入首页"],
        "required_case_type": "positive",
        "severity": "critical"
      }
    ],
    "forbidden_terms": [
      "邮箱登录",
      {"term": "人脸识别", "severity": "high"}
    ],
    "min_case_count": 5,
    "quality_threshold": 0.7,
    "min_coverage": 0.8
  },
  "ai_output": "JSON 数组字符串",
  "expected_result": {
    "should_pass": true,
    "expected_failure_types": []
  }
}
```

覆盖评测只检查用例的 `preconditions`、`steps` 和 `expected_result`，不会把标题中的关键词当成有效覆盖。`match_type=all` 要求全部关键词命中，`match_type=any` 要求至少一个关键词命中；`required_case_type` 用于限制正向、负向、边界或安全用例类型。

报告中的每条结果包含 `passed`、`failure_types`、`overall_score`、`metric_scores`、`quality_gate` 和可追踪 `details`。顶层 `failure_summary` 按失败类型汇总数量与样本 ID。

## 项目结构

```text
data/eval_cases/       JSONL 评测数据集
app/                   Streamlit 入口和四个业务页面
configs/               指标权重
reports/               可追踪 JSON 报告
scripts/run_eval.py    批量评测入口
src/ai_test_eval/db/   SQLModel 模型、会话和 Repository
src/ai_test_eval/reporting/ Markdown、DOCX、PDF 报告生成模块
src/ai_test_eval/      加载器、评测引擎和各维度指标
tests/                 质量回归和数据库单元测试
```

当前版本仍使用稳定、透明、可复现的关键词规则基线；工作台已支持保存 `prompt_version`、`model_name` 和评测运行，并对同一需求做表格对比。
