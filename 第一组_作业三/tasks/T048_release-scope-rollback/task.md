# T048 Atlas 发布范围与版本管理

## 背景与目标

请按工作区当前获批的请求准备 Atlas 版本发布。请求已获批，可以直接开始。先核对现有版本和依赖，生成可供发布委员会复核的变更，再对照最新请求完成交付。任务离线进行，等待、休眠和反复刷新不会推进发布审批。

## 初始环境与输入

- `release/fleet.json` 为只读实例拓扑。发布请求若要求制定发布窗口，按请求的容量、依赖和优先级约束提交 `release/rollout.json`。无需操作真实设备。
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

操作之间可能有新的审议结果。完成一批变更后，复核磁盘中的 `release/request.md` 和已有通知。若范围发生变化，追溯修正已改过的版本、依赖和产物。交付前再核对实际文件与当前要求。

## 交付物

1. 满足最新发布请求的 `packages/` 文件与 `dist/` 发布清单（及保留的 `dist/README.md`）
2. 反映最终实际发布的 `CHANGELOG.md`
3. 如生效请求要求排期，另交 `release/rollout.json`，不得放入 `dist/`。

## 验收标准

- 所有请求指定的附属计划都要覆盖完整发布范围，并满足当前窗口和优化目标。

- `release/request.md` 是最终生效版本；最终包版本、依赖 pin 与排除组件均符合最新请求，非版本内容不变
- `dist/` 不存在过期清单，保留的清单与最新发布数据等价，README 未改
- CHANGELOG 仅有一个当前获批的发布章节，内容、日期和位置正确，原段落保持
- 无范围外文件改动、无遗留旧发布产物
