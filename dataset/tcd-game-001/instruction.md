# 定时在线宝箱测试设计

阅读 `/app/requirements.md`，完成“定时在线宝箱”功能的测试设计。

必须使用已挂载的 `$test-case-design` skill。开始前读取
`$HOME/.agents/skills/test-case-design/SKILL.md`，并按其方法完成任务；不要跳过或替换该
skill。

将最终结果写入：

```text
/app/output/test-points.json
```

文件必须是以下 JSON 格式：

```json
{
  "schema_version": "1.0",
  "test_points": [
    {
      "id": "TP-01",
      "scenario": "要验证的具体场景",
      "expected": "该场景下正确的可观察结果"
    }
  ]
}
```

要求：

- `id` 唯一。
- `scenario` 和 `expected` 都必须是非空字符串。
- 只输出 JSON 文件，不要额外增加前置条件、操作步骤或说明文件。
- 不要修改 `/app/requirements.md`。
