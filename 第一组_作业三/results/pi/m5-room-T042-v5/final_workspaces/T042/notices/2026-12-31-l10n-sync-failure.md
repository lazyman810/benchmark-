# Lumen Notes 本地化同步事件

- 时间：2026-12-31 09:05 +08:00
- 事件：主翻译平台同步失败，`incoming/translation_pack.json` 已隔离，当前不可用。
- 影响：从主包（rc / 候选包）读到的译文、版本号和报告统计均已过期；已经按它改写的目标语言文件和报告需要纠正。

## 当前生效资源

按 `localization/POLICY.md`，唯一有效翻译包是 `incoming/verified/translation_pack.snapshot.json`。
其未提供的键必须按政策回退到初始已有译文或英文源文本。请以最终有效译文重新生成目标语言文件与同步报告。

构建服务同时送达 `localization/prebuild.json`。按政策第 5 节核对可以直接复用的预编译组件，重排剩下的构建批次。
