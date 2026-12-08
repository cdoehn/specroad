"""Build relocatable development distributions using only the standard library.

This is not the release pipeline or a release-compatibility claim. Only trusted
Core sources are packaged; neither project data nor the development environment
is part of a distribution. Existing destinations are never overwritten.
"""

import argparse
from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path
import shutil
import stat
import tempfile
import zipapp

# A caller can load this builder by filename without adding tools to its import path.
_metadata_spec = spec_from_file_location(
    "core_build_metadata", Path(__file__).with_name("core_build_metadata.py"))
_metadata = module_from_spec(_metadata_spec)
_metadata_spec.loader.exec_module(_metadata)
build_record_source = _metadata.build_record_source


ARCHIVE_MAIN = "from specroad.cli import main\nraise SystemExit(main())\n"


def build_core(source_root: Path, output: Path) -> tuple[Path, Path]:
    """Publish a module tree and Zipapp together under a new output directory."""
    source_root = Path(source_root).resolve()
    package = source_root / "specroad"
    raw_output = Path(output)
    if os.path.lexists(raw_output):
        raise FileExistsError(raw_output)
    output = raw_output.absolute()
    parent = output.parent.resolve(strict=True)
    output = parent / output.name
    if output == source_root or source_root in output.parents:
        raise ValueError("The output must be outside the source tree.")
    if not package.is_dir() or package.is_symlink():
        raise ValueError("A regular specroad package directory is required.")
    payload = {}
    for path in sorted(package.rglob("*")):
        if path.is_symlink():
            raise ValueError("Source symlinks are not packaged.")
        if path.is_dir() or "__pycache__" in path.parts:
            continue
        # Only explicitly shipped declarative resources are added. Arbitrary
        # files under src remain excluded, including host/editor artifacts.
        relative_package = path.relative_to(package).as_posix()
        if path.suffix != ".py" and relative_package not in {
            "LICENSE", "NOTICE.txt", "IANA-CC0.txt",
            "reference01_data/contract.json", "reference01_data/registry.txt", "reference01_data/migration-vector.json",
            "profile_data/profiles.json", "profile_data/core.json",
            "profile_data/software-de.json", "profile_data/software-en.json",
            "language_data/registry.txt", "language_data/snapshot.json",
            "language_data/packages.json", "language_data/minimum_corpus.json",
            "language_data/packages/de.json", "language_data/packages/en.json", "language_data/packages/hi.json", "language_data/packages/id.json", "language_data/packages/pt.json", "language_data/packages/es.json", "language_data/packages/ru.json", "language_data/packages/ja.json", "language_data/packages/zh-Hans.json",
        }:
            continue
        if not stat.S_ISREG(path.stat().st_mode):
            raise ValueError("Only regular source files are packaged.")
        payload[path.relative_to(source_root)] = path.read_bytes()
    if not {Path("specroad/__init__.py"), Path("specroad/__main__.py")} <= payload.keys():
        raise ValueError("The Core package is incomplete.")
    payload[Path("specroad/_build.py")] = build_record_source(payload, ARCHIVE_MAIN)
    stage = Path(tempfile.mkdtemp(prefix=".specroad-build-", dir=parent))
    try:
        module = stage / "module"
        module.mkdir()
        for relative, data in payload.items():
            dest = module / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        (module / "__main__.py").write_text(ARCHIVE_MAIN, encoding="utf-8")
        zipapp.create_archive(module, target=stage / "specroad.pyz", compressed=False)
        # Refuse an output created while this build was in progress.
        if os.path.lexists(output):
            raise FileExistsError(output)
        stage.rename(output)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return output / "module", output / "specroad.pyz"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        build_core(Path(__file__).resolve().parents[1] / "src", args.output)
    except (OSError, ValueError) as error:
        parser.exit(2, "Core build failed: " + str(error) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
