# GitTimeMachine · 代码时光机

通过桌面时间轴或命令行回顾本地 Git 提交，比较两个版本，查看文件原文和逐行差异。统计与报告导出仍在规划中。[设计与验收场景](docs/design.md)

## 本地开发

准备 Git、Python 3.11 和 uv，在仓库根目录运行以下命令。

```sh
uv sync --locked
uv run git-time-machine --version
```

预期输出为 `git-time-machine 0.1.0`。

## 桌面浏览

在有图形桌面的环境中运行以下命令，可选传入本地仓库目录。

```sh
uv run git-time-machine-gui
uv run git-time-machine-gui .
```

1. 点击“打开仓库”或拖入仓库目录，左栏显示当前 HEAD 可达的提交。可按标题、作者、起止日期筛选。
2. 选择一次提交，展开中间的文件树，在右侧切换“差异”和“原文”。删除的文件显示删除前的内容。预览最多显示 5000 行。
3. 选中较早的提交，点击“将选中提交设为比较起点”，再点另一条提交。通过“交换方向”反向比较，“结束比较”恢复单次提交视图。

Git 读取在后台执行。浏览历史时无需切换分支。外部产生新提交后点击“刷新”重新载入。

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
