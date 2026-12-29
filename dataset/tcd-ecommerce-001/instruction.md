# 电商测试用例设计

你是一名测试管理 Agent。请阅读 `/app/requirements.md` 中的电商结算需求评审稿，
为“极简商城”首期版本设计一组可执行、可追溯的测试用例。

## 目标

- 覆盖需求文档列出的全部 `REQ-ECOM-*` 编号。
- 同时覆盖正常流程、边界值、异常输入、交易状态、权限与安全、兼容性、并发和恢复。
- 重点关注库存、优惠、订单提交、支付回调、取消与退款之间的一致性。
- 每一步都要包含具体操作和可观察结果，不写无法执行的笼统描述。

## 交付物

将结果写入：

```text
/app/output/test-cases.json
```

JSON 结构如下：

```json
{
  "schema_version": "1.0",
  "title": "极简商城首期测试用例设计",
  "cases": [
    {
      "id": "TC-ECOM-001",
      "title": "用例标题",
      "requirement_ids": ["REQ-ECOM-001"],
      "type": "functional",
      "priority": "P0",
      "preconditions": ["前置条件"],
      "steps": [
        {
          "action": "具体操作",
          "expected": "该步骤的可观察结果"
        }
      ],
      "expected_result": "整个用例的最终预期结果"
    }
  ]
}
```

约束：

- `type` 从 `functional`、`boundary`、`negative`、`state`、`security`、
  `performance`、`compatibility`、`recovery`、`concurrency` 中选择。
- `priority` 使用 `P0`、`P1` 或 `P2`。
- `id` 必须唯一。
- 每个用例至少包含一个操作步骤，每个步骤必须同时包含 `action` 和 `expected`。
- 至少设计 12 个用例，并覆盖所有需求编号。
- 不要修改 `/app/requirements.md`。
