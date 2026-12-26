# GitTimeMachine · 代码时光机

面向想复盘开发过程的学生和开发者。计划用桌面时间轴浏览本地 Git 提交，比较两个版本，查看修改统计并导出离线报告。[设计与验收场景](docs/design.md)

当前版本提供命令行入口和测试环境。历史读取和桌面界面正在规划中。

## 本地开发

准备 Git、Python 3.11 和 uv，在仓库根目录运行以下命令。

```sh
uv sync --locked
uv run git-time-machine --version
```

预期输出为 `git-time-machine 0.1.0`。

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
