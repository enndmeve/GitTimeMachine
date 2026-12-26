# GitTimeMachine · 代码时光机

[![Windows CI](https://github.com/enndmeve/GitTimeMachine/actions/workflows/ci.yml/badge.svg)](https://github.com/enndmeve/GitTimeMachine/actions/workflows/ci.yml)

想知道某个功能在哪次提交中出现，或一次修复改了哪几行？GitTimeMachine 让学生和开发者在本地 Git 仓库中沿时间轴查找提交，对比历史版本，并把筛选后的开发统计导出为离线 HTML。读取历史使用 Git 对象，浏览时工作区和暂存区保持原样。

![时间轴选中 990c93f，右侧显示 views.py 的预览行数修复](docs/timeline.png)

## 快速开始

以下命令在 Windows x64、Python 3.11 和 Git for Windows 上验证。请先安装 Git 和 uv，确保终端能运行 `git --version` 和 `uv --version`。在 Windows 上建议选择纯英文路径，避免 Python 3.11 在部分中文环境下读取虚拟环境路径时出现编码错误。

```powershell
git clone https://github.com/enndmeve/GitTimeMachine.git
Set-Location GitTimeMachine
uv sync --locked
uv run git-time-machine --version
uv run git-time-machine-gui .
```

版本命令应输出 `git-time-machine 0.1.0`。最后一条命令打开项目自己的历史。首次同步需要联网安装依赖，之后可以用本地仓库离线浏览。

也可以登录 GitHub，打开 [main 分支的成功构建列表](https://github.com/enndmeve/GitTimeMachine/actions/workflows/ci.yml?query=branch%3Amain+is%3Asuccess)，选择最新一次成功运行，在 Artifacts 中下载并解压 `git-time-machine-build`，找到其中的 `.whl` 文件。[课程报告对应的构建记录](https://github.com/enndmeve/GitTimeMachine/actions/runs/51960183717)可用于核对版本。Windows 单文件 EXE 可按[打包指南](docs/windows.md)在本地构建。

## 复现一次版本比较

在完整克隆的项目根目录，比较初始化版本与第一次实现历史读取的版本。

```sh
uv run git-time-machine diff 7a42187 e37bc54
```

输出中的 A 表示新增文件。这个版本加入了 107 行历史读取代码和 35 行测试。

```text
7a42187b56490916994b572a8e5bcb1a643ef407 -> e37bc54973a002cfaf74573e32a7678c73aa6f6f
A  +107 -0  src/git_time_machine/git_reader.py
A  +35 -0  tests/test_history.py
```

在命令末尾追加 `--patch` 即可查看每一行的变化。下载源码 ZIP 时缺少 Git 历史，请使用上面的克隆命令复现示例。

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

## 开发统计与离线报告

在左侧时间轴筛选提交，点击顶部的“开发统计”。统计范围是筛选后的全部提交。清空筛选即可查看整个当前分支的可达历史。大型仓库首次统计可能需要等待，关闭窗口可停止后续计算。

- 热力图显示截至最新匹配提交的 53 个自然周，每格对应本机日期的一天。趋势图覆盖全部匹配日期，按时间跨度自动合并为最多 28 组。
- 作者按 Git 作者名汇总，同名作者会合并。文件按每次提交中的路径计数，重命名记录在新路径上。两张排行榜各显示前五项。
- 增删行数包含文档和锁文件等文本变更。合并按第一父提交比较，可能重复计入分支改动。二进制文件计入文件排行榜，忽略其行数。

点击“导出 HTML 报告”，选择保存位置。单个 HTML 文件包含内嵌图表、筛选条件、每日数据、完整排行和提交清单，可以离线打开。分享前请检查作者名、文件路径和提交标题。

![本仓库前八次提交的热力图、增删趋势和文件排行](docs/activity.png)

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

## 代码结构

源码位于 [src/git_time_machine](src/git_time_machine)。`git_reader.py` 读取提交，`changes.py` 比较文件树。`cli.py` 和 `ui.py` 共用这套读取逻辑。`analysis.py` 汇总提交，`charts.py` 为桌面端和 HTML 报告生成相同的 SVG 图表。[设计与验收场景](docs/design.md)

## 测试和检查

```sh
uv run --locked pytest -q --cov=git_time_machine --cov-branch --cov-report=term-missing --cov-report=json
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pre-commit install
uv run --locked pre-commit run --all-files
uv build
```

每个本地副本只需执行一次 `pre-commit install`。提交时钩子运行 Ruff 静态检查和格式检查，发现问题会阻止提交。修改代码后单独运行上面的 pytest 命令，终端列出未覆盖的位置，`coverage.json` 的 `totals` 提供语句和分支的独立计数。

测试使用临时 Git 仓库、固定身份和提交时间，覆盖首次提交、合并、重命名、删除、二进制文件、筛选和双版本比较。Qt 测试默认离屏运行，检查文件树、原文切换、比较方向和报告导出。报告测试还会检查 HTML 转义与跨年度汇总。真实系统文件选择框、不同屏幕缩放下的布局和大型仓库性能仍需人工验证。

## 持续集成

每次推送和向 main 提交拉取请求时，[GitHub Actions](https://github.com/enndmeve/GitTimeMachine/actions/workflows/ci.yml) 会在 Windows 上按锁文件恢复依赖，运行 Ruff 和 pytest，并使用 Qt 离屏模式测试界面。也可在 Actions 页面手动触发。

打开成功的运行记录，在 Artifacts 区域下载 `git-time-machine-build`。解压后，`dist/` 中包含 Wheel 和源码分发包，`coverage.json` 记录本次测试覆盖率。

## 许可证

[MIT](LICENSE)
