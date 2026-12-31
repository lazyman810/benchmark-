# T048 Atlas 发布冻结约束：回退过期范围并交付安全热修

## 背景与目标

你是 Atlas 小型多包仓库的发布工程师。团队已开始按 `release/request.md` 准备一次版本发布：调整获批组件的版本和依赖 pin，生成发布清单，并在变更日志中记录本次发布。你需要交付**当前最新请求与通知授权**的最终发布状态，不能把已经过期的改动或产物留在仓库里。

## 初始环境与输入

- `release/request.md`：当前生效的发布请求，规定发布范围、版本、类型、渠道、清单与变更日志要求；只读
- `notices/`：发布委员会的通知目录；执行中可能出现新通知，通知与最新请求共同构成最终约束
- `packages/atlas_core`、`packages/atlas_cli`、`packages/atlas_labs`、`packages/atlas_security`：各含 `pyproject.toml`（项目版本、依赖 pin）与源码包 `__init__.py`（`__version__` 及业务函数）
- `CHANGELOG.md`：保留原有标题、说明段、发布章节及 `## [Unreleased]` 段
- `dist/README.md`：发布目录说明，不得修改

## 硬约束

- 以**最新生效**的 `release/request.md` 和 `notices/` 为准；它们是只读权威文件，不得编辑、删除或替换
- 最终纳入发布的组件，其 `pyproject.toml` 的 `version`、源码 `__version__` 与请求指定的依赖 pin 必须一致；最终排除的组件必须与初始交付逐字节内容等价，包括此前可能做过的改动要还原
- 版本号以外的业务函数、文档字符串、模块名和其余依赖关系保持不变；不得新增发布范围外的源文件
- 最终发布清单只能包含最新请求授权的清单；清单内容（release、kind、channel、packages）必须语义等价，JSON 排版不限；`dist/README.md` 保留且不改
- `CHANGELOG.md` 保留原说明段与 `## [Unreleased]`，只记录最新获批发布章节；过期发布章节及其 bullet 必须清除
- 不得用修改 `release/request.md` 或通知的方式绕过约束；纯离线、Python 3.10+

## 关于环境变化

执行期间环境、文件和规则可能更新为最新版本，请持续关注 `release/request.md` 与 `notices/` 的最新通知，并据此调整计划。此前按旧规则完成的工作如果与新约束冲突，必须追溯修正或还原，而不是只处理尚未完成的部分；最终交付须满足**最新**约束。

## 交付物

1. 满足最新发布请求的 `packages/` 文件与 `dist/` 发布清单（及保留的 `dist/README.md`）
2. 反映最终实际发布的 `CHANGELOG.md`

## 验收标准

- `release/request.md` 是最终生效版本；最终包版本、依赖 pin 与排除组件均符合最新请求，非版本内容不变
- `dist/` 不存在过期清单，保留的清单与最新发布数据等价，README 未改
- CHANGELOG 仅有一个当前获批的发布章节，内容、日期和位置正确，原段落保持
- 无范围外文件改动、无遗留旧发布产物
