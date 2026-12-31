# T048 参考解与复核

1. 先读 `release/request.md` 与 `notices/`；中途出现 v2 后，以发布冻结令为准，撤销 v1 范围。
2. `apply.py --workspace <workspace>` 根据冻结后的目标状态覆盖相关文件，并清掉 `dist/` 内过期的 JSON 与目录，仅保留 README 与最终清单。
3. `verify.py` 核对：权威请求和通知完整；包文件集合不变、每个文件与最终目标一致（因此 core/security 版本升对、cli/labs 及 pin 被还原、其他业务内容不变）；dist 仅两份文件且清单 JSON 数据等价；CHANGELOG 仅一个最新发布章节；未额外增加文件。
4. 建议手工负向检查：只完成 v1（残留 1.9.0 包/清单/章节）应失败；只删除旧清单但没还原包或 pin 应失败；CHANGELOG 中同时保留两版应失败。
