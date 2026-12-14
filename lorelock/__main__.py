"""Read-only inventory of authorized local assets."""
import argparse
import hashlib
import json
import os
import stat
from pathlib import Path

def inventory(source: Path, output: Path) -> dict:
    source = source.resolve(strict=True)
    output = output.resolve()
    if not source.is_dir():
        raise ValueError("Source must be a directory")
    if output == source or source in output.parents:
        raise ValueError("Output must be outside the source tree")
    output.mkdir(parents=True, exist_ok=False)
    counts = {"inventoried": 0, "unresolved": 0, "bytes": 0}
    def relative(path):
        return Path(path).relative_to(source).as_posix()
    with (output / "assets.jsonl").open("x", encoding="utf-8", newline="\n") as manifest:
        def emit(record):
            manifest.write(json.dumps({"schema_version": "0.1.0", **record}, ensure_ascii=True) + "\n")
        def failure(path, reason):
            counts["unresolved"] += 1
            emit({"path": relative(path), "status": "unresolved", "reason": reason})
        def walk_error(exc):
            failure(exc.filename or source, type(exc).__name__)
        for root, dirs, files in os.walk(source, topdown=True, onerror=walk_error, followlinks=False):
            dirs.sort()
            files.sort()
            for name in dirs[:]:
                path = Path(root) / name
                try:
                    linked = path.is_symlink() or bool(getattr(path.lstat(), "st_file_attributes", 0) & 1024)
                except OSError as exc:
                    dirs.remove(name)
                    failure(path, type(exc).__name__)
                    continue
                if linked:
                    dirs.remove(name)
                    failure(path, "linked directory")
            for name in files:
                path = Path(root) / name
                try:
                    before = path.lstat()
                    if not stat.S_ISREG(before.st_mode) or getattr(before, "st_file_attributes", 0) & 1024:
                        failure(path, "non-regular or linked file")
                        continue
                    digest = hashlib.sha256()
                    with path.open("rb") as stream:
                        for block in iter(lambda: stream.read(1024 * 1024), b""):
                            digest.update(block)
                    after = path.lstat()
                    if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino):
                        failure(path, "file changed during inventory")
                        continue
                    emit({"path": relative(path), "extension": path.suffix.lower(), "size_bytes": before.st_size, "sha256": digest.hexdigest(), "status": "inventoried"})
                    counts["inventoried"] += 1
                    counts["bytes"] += before.st_size
                except OSError as exc:
                    failure(path, type(exc).__name__)
    report = {"schema_version": "0.1.0", **counts, "coverage_scope": "observed filesystem traversal", "total_eligible_assets": None, "narrative_coverage": None}
    with (output / "coverage.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    return report

def main():
    parser = argparse.ArgumentParser(prog="lorelock", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    cmd = commands.add_parser("inventory", help="Inventory regular files; do not decode them")
    cmd.add_argument("source", type=Path)
    cmd.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = inventory(args.source, args.output)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Inventory failed: {exc}\n")
    print(json.dumps(report, indent=2))
    return 1 if report["unresolved"] else 0

if __name__ == "__main__":
    raise SystemExit(main())
