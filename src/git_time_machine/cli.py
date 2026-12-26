import argparse
from datetime import date
from importlib.metadata import version

from .changes import Comparison
from .git_reader import GitError, Repository


def display_changes(comparison, args):
    print(f"{comparison.start or '空树'} -> {comparison.end}")
    if comparison.first_parent:
        print("合并提交，比较基准为第一父提交")
    files = comparison.files()
    if args.file:
        for change in files:
            if args.file == change.path:
                if args.patch:
                    print(comparison.patch(change), end="")
                elif change.added is None:
                    print("二进制文件")
                else:
                    print(comparison.content(change).decode(errors="replace"), end="")
                return
        raise GitError("请使用变更列表中的文件路径")
    if not files:
        print("无差异")
    for change in files:
        counts = (
            "二进制" if change.added is None else f"+{change.added} -{change.removed}"
        )
        before = f"{change.previous_path} -> " if change.previous_path else ""
        print(f"{change.status}  {counts}  {before}{change.path}")
    if args.patch:
        print(comparison.patch(), end="")


def main() -> None:
    parser = argparse.ArgumentParser(prog="git-time-machine")
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {version('git-time-machine')}"
    )
    parser.add_argument("-C", dest="directory", default=".", help="仓库目录")
    commands = parser.add_subparsers(dest="command")
    log = commands.add_parser("log", help="浏览提交历史")
    log.add_argument("--author", default="")
    log.add_argument("--keyword", default="")
    log.add_argument("--since", type=date.fromisoformat)
    log.add_argument("--until", type=date.fromisoformat)
    show = commands.add_parser("show", help="查看单次提交")
    show.add_argument("revision", nargs="?", default="HEAD")
    diff = commands.add_parser("diff", help="比较两个版本")
    diff.add_argument("start")
    diff.add_argument("end")
    for command in (show, diff):
        command.add_argument("--patch", action="store_true", help="显示逐行差异")
        command.add_argument("--file", help="读取已变更文件，路径相对仓库根目录")
    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        return
    try:
        repo = Repository(args.directory)
        if args.command == "log":
            commits = repo.history(
                author=args.author,
                keyword=args.keyword,
                since=args.since,
                until=args.until,
            )
            print(f"{repo.root} | {repo.branch} | {len(commits)} 条提交")
            if not commits:
                print(
                    "无匹配提交"
                    if repo._git(
                        "rev-parse", "-q", "--verify", "HEAD", allow_missing=True
                    )
                    else "空仓库，请先创建首次提交"
                )
            for commit in commits:
                print(
                    f"{commit.oid[:12]} {commit.when:%Y-%m-%d %H:%M} {commit.author}  {commit.title}"
                )
        elif args.command == "show":
            display_changes(Comparison.single(repo, args.revision), args)
        else:
            display_changes(Comparison.between(repo, args.start, args.end), args)
    except (GitError, OSError) as exc:
        parser.error(str(exc))
