# 全组统一基线 · Pi

在仓库根目录执行。正式批次使用 Pi 1.12.0、`deepseek/deepseek-flash`、`--thinking off`，每题独立会话，最多 100 次工具调用，单次 Python 工具限时 30 秒，题目总时限使用 `requires.timeout_sec`。配置随结果存档。旧 API 运行器和早期 30 次预算的实验单独报告。

## 安装和离线预检

使用已配置 DeepSeek 的 Pi CLI，密钥交给 Pi 管理。另需 Node.js、npm、Python 3.10+。Windows 可使用托管安装版 Pi，也可在项目根目录安装本地版。

```powershell
npm.cmd install --prefix tmp/pi-cli --ignore-scripts --no-audit --no-fund @earendil-works/pi-coding-agent@1.12.0
.\scripts\pi\pi.cmd --version
.\scripts\pi\pi.cmd
```

在 Pi 中输入 `/login`，选择 DeepSeek 并按提示登录。本地版优先于托管版，使用独立的 `tmp/pi-agent` 配置目录。该目录可能含登录凭据，打包提交时排除整个 `tmp/`。使用本地版时，下面的 `pi` 命令请换成 `.\scripts\pi\pi.cmd`。依赖安装需要联网，预检和复验无需调用模型。

```sh
pi --version
pi --list-models deepseek
npm ci --prefix scripts/pi --ignore-scripts --no-audit --no-fund
python -m pip install --target tmp/pi-wasi/packages --only-binary=:all: wasmtime==51.0.0
python scripts/test_pi.py
python scripts/run_pi.py --all --preflight
```

自动发现 `tasks/` 与各成员目录下的 `Txxx_*`。指定目录可重复传入 `--tasks-dir`。预检检查编号、必要文件、固定摘要、运行环境、阶段参数、已声明工具、服务和预算下限，并实际启动一次 WASI。预检不验证 API 余额、模型表现或所有未声明的第三方依赖。另用 `python scripts/smoke_test.py <题目目录>` 验证参考解。

## 启动和复验

```sh
python scripts/run_pi.py --tasks T001 T003 T005 --run pilot-v1
python scripts/check_pi.py pilot-v1
python scripts/run_pi.py --require-50 --preflight
python scripts/run_pi.py --require-50 --run team-v1
python scripts/check_pi.py team-v1
```

带 `--run` 且无 `--preflight` 的命令会调用付费模型。每轮须用新名称，已存在目录拒绝覆盖。`--require-50` 要求 T001–T050 齐备、无重复且使用正式模型、版本与预算。探索实验可用 `--tasks` 或 `--all` 搭配 `--model`、`--max-tool-calls`。正式跑分前由组员完成交叉审核。

## 动态变化与服务

四个基础工具为 `list_dir`、`read_file`、`write_file`、`run_python`。Pi 每次执行工具后，包括普通工具报错，按调用序号串行执行 `task_env.run_step`。支持 `tool_calls`、`staged` 和 `progress`，具体字段见 [harness 说明](../../harness/README.md)。不会直接向模型提供题目元数据、变化脚本或答案。模型通过题面声明的渠道自行观察变化。初始化时只对带固定摘要的输入尝试恢复 Git 检出前的 LF 换行，字节仍不符会拒绝运行。

需要本地模拟服务时，在 `meta.json` 的 `requires` 中加入以下可选字段。示例中的 `tools/orders.py` 必须在该题的 `input/` 内提供。每项服务仅可见自己的私有状态目录，目录名不能冲突。`min_tool_calls` 只声明完成任务至少需要的调用数，不调整全组预算。

```json
{
  "tools": ["read_file", "run_python", "run_service"],
  "services": {"tools/orders.py": ".orders_state"},
  "min_tool_calls": 12
}
```

在题面给出服务参数和权威通知渠道。模型使用 `run_service`，例如 `{"service":"tools/orders.py","argv":["status"]}`。仅接受与原始脚本一致的单文件 Python CLI，按独立进程执行，服务应使用相对路径与标准库。既有 alias、case 服务自动识别。普通工具无法直接访问私有目录。

模型计算使用 WASI Python 3.12，单次线性内存限制 256 MiB，控制台输出截断为 6000 字符。每次执行独立，文件保留，内存变量不保留。无宿主 Bash、子进程、网络、第三方包或宿主环境变量。仅隔离模型生成的计算代码，Pi、扩展和题目的触发与验收脚本仍在宿主机运行。只使用受信任题目。

## 结果判读

`results/pi/<run>/` 下保存配置、逐题 JSON、JSONL 轨迹、工具和触发日志、最终工作区、原始汇总及分类计数。系统提示见配置，轨迹保留公开文本、工具参数、输出、用量及验收结果。发布前检查题目资源和轨迹中的隐私数据。

| outcome | 判读 |
| --- | --- |
| pass / task_failed | 全部阶段按预期触发且模型正常结束，按验收结果记 1 / 0 |
| not_triggered / partial_trigger | 没有触发或仅完成部分变化，单独分析 |
| timeout / max_tool_calls | 运行时限或调用预算用尽 |
| api_error / worker_error / runner_error | 模型接口、执行工具或 Pi 运行异常 |
| trigger_error / verifier_error | 题目触发或验收器异常 |

除正常通过和失败外，判定和分数留空，保留原始验收退出码。报告时同时列出计划数、实际运行数、全部分类计数和有效试次通过率，不能隐去未完成或异常题目。API 出错时停止后续请求。模型是否观察到变化需结合轨迹复核，默认留空。
