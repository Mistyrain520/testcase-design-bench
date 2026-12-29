# mistyrain520/tcd-game-001

定时在线宝箱测试点设计任务。

- 配表阈值：5、10、30、60 分钟。
- 仅累计在线时长。
- 每档宝箱每天可领取一次。
- 按服务端配置时区的自然日 00:00 重置。
- Agent 交付：`/app/output/test-points.json`。
- 评分：Judge 判断每个隐藏评分点是否命中，确定性代码按权重换算为 100 分制。
- 可编辑规则：`tests/rubric.mmd`；验证器运行时文件：`tests/rubric.json`。
- 人工设计原稿：`authoring/定时在线宝箱.xmind`。
