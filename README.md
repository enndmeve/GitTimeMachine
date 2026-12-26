# GitTimeMachine · 代码时光机

面向想复盘开发过程的学生和开发者。计划用桌面时间轴浏览本地 Git 提交，比较两个版本，查看修改统计并导出离线报告。[设计与验收场景](docs/design.md)

当前版本提供命令行历史浏览、筛选、文件回看和双版本比较。桌面界面、统计与报告导出仍在规划中。

## 本地开发

准备 Git、Python 3.11 和 uv，在仓库根目录运行以下命令。

```sh
uv sync --locked
uv run git-time-machine --version
```

预期输出为 `git-time-machine 0.1.0`。

## 从提交记录找到代码变化

在本项目根目录运行以下命令。第一条列出当前 HEAD 可达的提交，第二条显示最近一次提交的文件变动，第三条对比最近两个版本。

```sh
uv run git-time-machine log
uv run git-time-machine show HEAD
uv run git-time-machine diff HEAD^ HEAD --patch
```

查看其他仓库时，在子命令前加 `-C` 和目录路径。以下示例假设相邻目录有一个名为 demo 的仓库。

```sh
uv run git-time-machine -C ../demo log --author Alice --keyword fix --since 2026-01-01 --until 2026-01-31
uv run git-time-machine -C ../demo show HEAD --file README.md
```

作者和标题按子串匹配，忽略大小写。日期按本机时区计算，包含起止日。可用提交号替换 HEAD 或 HEAD^。比较顺序为起点到终点，工作区和暂存区的修改不参与比较。

文件列表中的 A、M、D、R 分别表示新增、修改、删除、重命名。使用 `--file` 指定列表里的仓库相对路径，重命名时用新路径，删除时显示原内容。加上 `--patch` 查看逐行差异。首次提交以空树为基准，合并提交以第一父提交为基准。二进制文件仅标明类型。

## 测试和检查

```sh
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv build
```

测试在临时目录中创建独立的 Git 仓库，用固定的测试身份和时间生成样例提交。

## 许可证

[MIT](LICENSE)
