# 两个真实发布包对照

在仓库根目录运行。首次下载两个固定提交的 README 和两个 PyPI wheel，每份文件均有 SHA-256；总计约 1.3 MB。第二条命令会在离线模式读取缓存，重新核对相同输入。

```shell
python examples/replay.py --cache examples/.examples-cache
python examples/replay.py --cache examples/.examples-cache --offline
```

| 对照 | README 中的命令 | 在指定 wheel 中看到什么 | 工具退出码 |
| --- | --- | --- | --- |
| PyPA build 1.2.2.post1 | 第 26 行 `python -m build` | `build/__main__.py` 在 wheel 内 | 0 |
| KB Arena 0.11.0 与后续源码文档 | 第 140 行 `python -m kb_arena.benchmark.dated_replay` | 该模块缺失 | 1 |

回放脚本会核对两个退出码及行号，均符合时回放本身以 0 退出。另一台机器也可下载相同文档与 wheel 复验。[固定 URL 与文件摘要](cases.json)

第一项使用同一版本的文档和 wheel。第二项还原一个常见使用路径：从 PyPI 安装，再阅读源码仓库首页。KB Arena 的功能在 0.11.0 发布后加入，因此该结果提示使用者确认文档适用的版本。记录对应历史版本；读者可以换用新 wheel 重新检查。[build README 第 26 行](https://github.com/pypa/build/blob/2f667024a90718da24c5bdfdb264944436adf82e/README.md#L26) · [build 发行文件](https://pypi.org/project/build/1.2.2.post1/#files) · [KB Arena README 第 140 行](https://github.com/xmpuspus/kb-arena/blob/484c27a3272b89106248764d88e8e549bf130ad0/README.md#L140) · [KB Arena 发行文件](https://pypi.org/project/kb-arena/0.11.0/#files)
