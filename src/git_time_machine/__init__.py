"""GitTimeMachine application entry point."""

import argparse
from importlib.metadata import version


def main() -> None:
    parser = argparse.ArgumentParser(prog="git-time-machine")
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {version('git-time-machine')}"
    )
    parser.parse_args()
    parser.print_help()
