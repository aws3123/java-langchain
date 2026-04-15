# Python AI 层

## 快速开始

```bash
uv sync
uv run uvicorn app.main:app --reload
uv run pytest
uv run python tools/run_graph.py --task demo
uv run python mq/consumer.py --interval 1.0
```

## API 路径
- `POST /ai/review/sync`
- `POST /ai/review/async`
- `GET /ai/review/tasks/{taskId}`
- `GET /ai/review/logs/{taskId}`
- `GET /ai/review/handoff/{taskId}`
- `POST /ai/review/handoff/{taskId}`
- `GET /ai/health`

## LangGraph 节点流水线
依赖注入在 `app/dependencies.py` 中通过 `GraphBuilder` 按固定顺序组装：
1. `diff` → `analyze_diff`
2. `classifier` → `classify_changes`
3. `rules` → `run_rule_checks`
4. `rag` → `run_rag`
5. `scoring` → `score_risks`
6. `report` → `summarize`

每个节点执行都会通过 `LogService` 写入 `NodeLog`，并由 telemetry hook 记录成功/失败事件。

## Stage E 状态语义（异步闭环 + 人工复核）
- `TaskStatus.SUCCEEDED`：流程完成，无需人工介入。
- `TaskStatus.NEED_REVIEW`：风险触发人工复核，需调用 handoff 决策接口。
- `TaskStatus.FAILED`：执行失败或人工驳回。

### Handoff POST 请求体示例
```json
{
  "decision": "APPROVED",
  "operator": "alice",
  "comment": "checked and approved"
}
```

- `decision=APPROVED` -> 任务转为 `SUCCEEDED`
- `decision=REJECTED|CHANGES_REQUESTED` -> 任务转为 `FAILED`
- 非 `NEED_REVIEW` 状态提交决策会返回 `409`

## 工具清单（typed ToolRegistry）
默认注册位于 `tools/registry.py::build_default_registry()`：
- `diff_analyzer`
- `sql_risk_checker`
- `api_breaking_checker`
- `incident_search`
- `test_coverage_checker`
- `config_change_checker`

## 推荐测试命令
```bash
uv run pytest tests/graph/test_nodes.py tests/graph/test_runner.py tests/graph/test_pipeline.py -q
uv run pytest tests/tools/test_registry.py tests/services/test_log_service.py -q
uv run pytest tests/app/test_review_routes.py -q
uv run pytest tests/integration/test_repo_wiring.py -q
```
