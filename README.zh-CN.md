# TestDesignBench

[English](README.md) | 简体中文

## 项目介绍

TestDesignBench 是一个基于 [Harbor](https://github.com/harbor-framework/harbor)
的需求驱动测试设计评测集。

它评测 Agent 或测试设计 Skill 能否从一份不百分百完整的产品需求中识别测试场景、边界、
异常、恢复和客户端/服务端一致性问题，并给出可观察、可判定的预期结果。

所有任务都位于`dataset`下，使用相同评测方式：

1. Harbor 把任务的 `instruction.md` 内容作为任务提示直接交给 Agent。
2. Agent 按提示读取容器内的 `/app/requirements.md`。
3. Agent 按任务要求输出 `/app/output/test-points.json`。
4. 隐藏评分器读取 `tests/rubric.json`。
5. LLM Judge 判断每个隐藏评分点是否被候选测试点命中。
6. 确定性代码根据命中权重计算满分 100 的成绩。

不同skill、agent产物会不一致，产出后会归化为一个标准格式。评分不要求 Agent 使用与作者相同的分类、顺序、脑图结构或表述。一个测试点可以命中多个
评分点；同一个评分点被多个测试点重复覆盖时只计一次权重。

## 如何执行评测

### 1. 准备环境

本文假设仓库相邻存放：

```text
D:\github\
├── harbor\                 # Harbor 源码仓库
└── testcase-design-bench\  # 本仓库
```

准备以下环境：

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- Node.js 和 npm
- 已启动的 Docker Desktop / Docker daemon
- 示例配置所需的 DeepSeek API Key；Agent 和 Judge 也可以改用其他 LLM

进入本仓库并安装依赖：

```powershell
Set-Location "D:\github\testcase-design-bench"

uv sync
npm ci
```

`npm ci` 仅用于安装官方 Mermaid 解析器；任务运行时的验证器不需要 Node.js。

### 配置 Agent 和 Judge 的模型

Agent 和 Judge 是两套独立配置，不要求使用同一个模型、同一个供应商或同一个 API Key。
当前示例只是为了方便，把两边都指向了 `DEEPSEEK_API_KEY`。

本仓库使用两份独立配置，任务由运行时参数指定：

| 用途 | 配置文件 |
| --- | --- |
| Agent、模型和挂载的 skill | `configs/agent-codex-deepseek.yaml` |
| Judge 的模型、地址和凭据 | `configs/judge-deepseek.yaml` |
| 要评测的任务 | 运行时通过 `-p dataset\<task>` 指定 |

`configs/agent-codex-deepseek.yaml` 配置 Codex Agent、模型、接口地址、API Key
环境变量、API 格式和 `skills/test-case-design`。

`configs/judge-deepseek.yaml` 只声明 Judge 的 `verifier.env`。

当前 Agent 和 Judge 示例都引用 `DEEPSEEK_API_KEY`，但这只是当前设置。修改 Agent
配置可以使用其他模型或供应商；修改 Judge 配置可以单独使用其他 Judge 模型和凭据。

Judge 接口必须兼容 OpenAI 的 `POST /chat/completions`。Agent 的模型配置需要符合
Harbor 对应 Agent 的字段要求。

如果当前终端运行示例配置，可以设置：

```powershell
$env:DEEPSEEK_API_KEY = "你的 DeepSeek API Key"
```

如果 Agent 和 Judge 使用不同凭据，请分别修改配置中的环境变量名，并在终端设置对应变量。
凭据只保存在当前终端环境里，不要写入仓库文件。

### 2. 编译并检查隐藏评分规则

编辑任务的 `tests/rubric.mmd` 后，用下面的命令生成对应的 `tests/rubric.json`：

```powershell
uv run compile-rubric tcd-game-001
uv run compile-rubric tcd-ecommerce-001
```

也可以一次编译所有包含 `rubric.mmd` 的任务：

```powershell
uv run compile-rubric
```

检查已提交的 JSON 是否与 MMD 一致：

```powershell
uv run compile-rubric --check
```

### 3. 运行评测

先在 PowerShell 中进入本仓库：

```powershell
Set-Location "D:\github\testcase-design-bench"
$env:DEEPSEEK_API_KEY = "你的 DeepSeek API Key"
```

下面两种方式的输入、任务、skill 和 Judge 配置相同，区别只在 Harbor 命令从哪里运行。

#### 方式 A：使用本地 Harbor 源码项目运行

这种方式直接运行本地克隆的 Harbor 源码，适合开发和调试 Harbor 或本评测集：

```powershell
$Harbor = "D:\github\harbor"
$Bench = "D:\github\testcase-design-bench"
$Task = "tcd-game-001"  # 也可以改成 tcd-ecommerce-001

# 运行游戏任务
uv run --project $Harbor harbor run `
  -c "$Bench\configs\agent-codex-deepseek.yaml" `
  -c "$Bench\configs\judge-deepseek.yaml" `
  -p "$Bench\dataset\$Task" `
  --job-name "$Task-smoke"
```

`uv run --project $Harbor harbor` 使用的是本地 `D:\github\harbor` 源码，不是已经
安装到系统中的 Harbor CLI。需要评测电商任务时，把 `$Task` 改为
`tcd-ecommerce-001` 即可。

需要多次采样时添加 `-k`，例如：

```powershell
uv run --project $Harbor harbor run `
  -c "$Bench\configs\agent-codex-deepseek.yaml" `
  -c "$Bench\configs\judge-deepseek.yaml" `
  -p "$Bench\dataset\tcd-ecommerce-001" `
  -k 3 `
  --job-name "tcd-ecommerce-001-k3"
```

#### 方式 B：使用官方 Harbor 工具运行

这种方式先安装官方发布的 Harbor CLI，不需要在命令中指定本地 Harbor 源码项目。

安装或升级 Harbor 工具：

```powershell
uv tool install harbor
# 已安装过时：
uv tool upgrade harbor
```

确认命令来自官方工具：

```powershell
harbor --version
```

进入本仓库后直接指定 Agent 配置、Judge 配置和任务：

```powershell
Set-Location "D:\github\testcase-design-bench"
$Task = "tcd-game-001"  # 也可以改成 tcd-ecommerce-001

harbor run `
  -c "configs\agent-codex-deepseek.yaml" `
  -c "configs\judge-deepseek.yaml" `
  -p "dataset\$Task" `
  --job-name "$Task-smoke"
```

同样可以增加 `-k 3` 进行多次采样。两种方式都要求当前目录是本仓库根目录，并且
Docker daemon 已经启动。

### 4. 查看结果

Job 默认写入本仓库的 `jobs/<job-name>/`：

```text
jobs/<job-name>/
├── result.json                  # Job 汇总、平均分、异常和 Token 统计
└── <task-name>__<suffix>/
    ├── result.json              # 单个 Trial 结果
    ├── trial.log                # 环境、Agent 和验证过程日志
    ├── agent/
    │   ├── codex.txt            # Codex 原始事件输出
    │   └── trajectory.json      # 标准化执行轨迹
    ├── artifacts/app/output/
    │   └── test-points.json     # Agent 最终交付物
    └── verifier/
        ├── reward.json          # 最终成绩
        └── judge-details.json   # 每个评分点的 matched、证据和理由
```

最终分数看：

```powershell
Get-Content "jobs\<job-name>\<trial>\verifier\reward.json"
```

例如：

```json
{
  "score": 55.26
}
```

评分详情看 `verifier\judge-details.json`，Agent 的完整答案看
`artifacts\app\output\test-points.json`。

## 如何贡献任务

### 通过agent助手贡献任务流程

贡献任务流程其实很简单：写好需求`requirements.md`，画好测试点xmind(可选)，点击xmind中的根节点，ctrl+c，然后到`tests/rubric.mmd`中粘贴即可（没有xmind则需要手动写mmd，建议使用xmind思维导图）。最后执行`uv run compile-rubric <task-id>`，就完成了。

- 告诉你的agent助手，参照已有任务，初始化一个你的任务
- 在任务目录下，requirements.md中，描述你的需求（接近真实的需求，就像你工作中看到的那类需求文档差不多，通常这类需求都不是很完美）
- `authoring/`目录下，用XMind画图，写清楚参考答案测试点
- 执行`uv run compile-rubric <task-id>`，生成`tests/rubric.json`
- 现在可以让你的agent助手检查你的任务并尝试开始执行验证了



### 任务目录结构

新增任务放在 `dataset/` 下，并使用唯一名称，例如
`dataset/tcd-<domain>-<nnn>/`：

```text
dataset/<task-id>/
├── README.md
├── task.toml
├── instruction.md
├── environment/
│   ├── Dockerfile
│   ├── requirements.md
│   └── images/                  # 可选：需求中的界面图
├── tests/
│   ├── Dockerfile
│   ├── evaluate.py
│   ├── test.sh
│   ├── rubric.mmd              # 人工编辑的隐藏评分规则
│   ├── rubric.json             # 由 rubric.mmd 生成
│   └── vendor/                 # 自动同步的 evaluator
├── authoring/                   # 可选：XMind 等人工设计原稿
└── solution/                    # 可选：Oracle 参考解
```

### 1. 定义任务

在 `task.toml` 中填写唯一任务名、描述、关键词、难度、超时和环境配置。每个任务应只聚焦
一个相对独立的业务模块，避免把整个产品链路放进同一道题。

### 2. 编写需求与任务指令

`environment/requirements.md` 是 Agent 能看到的唯一产品输入，应模拟真实需求文档，
不要写入测试方法或隐藏评分点。

如果需要界面图，放在 `environment/images/`，在需求文档中使用相对路径引用，并在环境
Dockerfile 中复制：

```dockerfile
COPY requirements.md /app/requirements.md
COPY images /app/images
```

`instruction.md` 只负责：

- 指定输入文件。
- 要求使用 `$test-case-design` skill。
- 指定输出路径 `/app/output/test-points.json`。
- 指定 `id / scenario / expected` 的 JSON 结构。

不要在 `instruction.md` 中列出应覆盖的风险点或测试方法，否则会污染 Skill 评测结果。

### 3. 编写隐藏评分规则

隐藏规则写入 `tests/rubric.mmd`。分类可以任意嵌套，最终计分叶子支持：

```text
场景 => 预期(权重)
```

或只有场景：

```text
场景(权重)
```

规则说明：

- `(5)` 和中文全角 `（5）` 均可。
- 没有权重的叶子是说明，不写入 `rubric.json`。
- 可以从 XMind 复制缩进大纲直接粘贴。
- 支持 Markdown 标题、列表、编号、复选框、Tab/空格缩进和代码围栏。
- 编译器会先用官方 Mermaid 解析器检查语法，再执行 rubric 结构检查。

编译并检查：

```powershell
uv run compile-rubric <task-id>
uv run compile-rubric --check <task-id>
```

原始 XMind 可以保存在 `authoring/` 作为设计留档；它是作者材料，不会进入 Agent 或
验证器容器。运行时规则以 `tests/rubric.mmd` 和生成的 `tests/rubric.json` 为准。

### 4. 接入共享验证器

复制现有任务的 `tests/Dockerfile`、`tests/evaluate.py` 和 `tests/test.sh`：

```dockerfile
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY . /tests/
```

`test.sh` 使用 `/tests/rubric.json` 评分 `/app/output/test-points.json`，并写入：

```text
/logs/verifier/reward.json
/logs/verifier/judge-details.json
```

如果修改了 `evaluator/` 共享代码，运行：

```powershell
uv run sync-evaluator
```

该命令会把 canonical evaluator 同步到所有任务的 `tests/vendor/`。不要直接手改 vendor
目录。

### 5. 更新数据集清单

修改任务内容后，用 Harbor 更新 `dataset/dataset.toml` 的内容摘要：

```powershell
uv run --project "D:\github\harbor" harbor sync `
  "D:\github\testcase-design-bench\dataset"
```

### 6. 提交前检查

```powershell
uv run pytest
uv run compile-rubric --check
uv run ruff check .
uv run ty check
```

至少使用一个真实模型执行一次新任务的 smoke test，并检查：

- Agent 是否成功读取并使用 `$test-case-design`。
- `test-points.json` 是否符合结构要求。
- Judge 是否正常返回每个评分点的结果。
- 是否存在明显漏判、重复计分或无法从需求及专业经验推导的评分点。
- `reward.json` 是否只包含一个 0 到 100 的 `score`。

不要在仓库中提交 API Key、`.env`、`.venv/`、`node_modules/` 或 `jobs/`。
