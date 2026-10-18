#!/usr/bin/env python3
"""Patch the fullscreen function in a makelove love.js archive."""

import argparse
import os
from importlib.resources import files
from pathlib import Path

from .archive import patch_archive


RESOURCE_PACKAGE = "tools.patch_lovejs_fullscreen"


def load_function(name):
    return files(RESOURCE_PACKAGE).joinpath(name).read_text(encoding="utf-8")


def should_patch_archive():
    targets = os.environ.get("MAKELOVE_TARGETS")
    if targets is None:
        return True

    return "lovejs" in (target.strip() for target in targets.split(","))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mode",
        choices=("mouse", "fill"),
        required=True,
        help="fullscreen patch variant",
    )
    parser.add_argument("archive", type=Path, help="path to the love.js ZIP")
    args = parser.parse_args()

    if should_patch_archive():
        if not args.archive.is_file():
            parser.error(f"archive does not exist: {args.archive}")

        replacement = load_function(f"go_fullscreen_{args.mode}.js")
        patch_archive(args.archive, replacement)
