# Windows x64 安装与验证

运行前安装 Git for Windows，确保在 PowerShell 中能执行 `git --version`。桌面程序读取本地仓库，GitHub 登录是可选的。

## 单文件 EXE

双击 `GitTimeMachine.exe`，选择“打开仓库”。可直接拖入含提交的本地仓库，点击“开发统计”后导出 HTML。首次启动需要将 Qt 组件解包到临时目录，可能需要几秒。此版本为便携程序，已内置 Python 与 Qt。

可用以下命令在后台验证。把示例路径换成有提交的本地 Git 工作目录。建议选小型仓库，统计等待时间上限为 60 秒。

```powershell
$repo = 'D:\projects\demo'
$p = Start-Process -FilePath .\GitTimeMachine.exe -ArgumentList "--verify `"$repo`"" -Wait -PassThru
$p.ExitCode
```

退出码 0 表示成功读取历史和比较信息、渲染统计图并写入及读回临时 HTML。2 表示读取超时，3 表示未能加载提交或比较结果，4 表示统计超时，5 表示图表未就绪，6 表示报告缺少预期内容。

## Wheel

在含 Wheel 的文件夹中用 Python 3.11 和 uv 新建环境。安装时 uv 会解析 PySide6 Essentials 及其依赖。

```powershell
uv venv --python 3.11 wheel-env
uv pip install --python .\wheel-env\Scripts\python.exe .\git_time_machine-0.1.0-py3-none-any.whl
uv pip check --python .\wheel-env\Scripts\python.exe
.\wheel-env\Scripts\git-time-machine.exe --version
.\wheel-env\Scripts\git-time-machine-gui.exe
```

预期版本为 `git-time-machine 0.1.0`。

## 从源码构建

在仓库根目录执行。构建环境安装刚生成的 Wheel，桌面入口位于 `tools/windows_app.py`。

```powershell
uv build
uv venv --python 3.11 build\packaging
$python = '.\build\packaging\Scripts\python.exe'
uv pip install --python $python pyinstaller==6.22.3 .\dist\git_time_machine-0.1.0-py3-none-any.whl
& $python -m PyInstaller --onefile --windowed --noupx --name GitTimeMachine --specpath build --copy-metadata git-time-machine tools/windows_app.py
```

在 `dist` 中查看 EXE、Wheel 和源码包。
