# mistyrain520/tcd-game-001

定时在线宝箱测试点设计任务。

- 配表阈值：5、10、30、60 分钟。
- 仅累计在线时长。
- 每档宝箱每天可领取一次。
- 按服务端配置时区的自然日 00:00 重置。
- Agent 交付：`/app/output/test-points.json`。
- 评分：隐藏 rubric 语义匹配，状态由 LLM Judge 生成、数值由确定性代码计算。
