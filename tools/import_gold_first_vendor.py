"""Import the frozen original Gold-first source archive without rewriting it."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path, PurePosixPath
import zipfile

EXPECTED_ARCHIVE_SHA256 = "e5a2b6bf643a95dc28784f056a0f20fc3743b982a3f7233fbb9bbd279c9d7a39"
EXPECTED_FILES = {
    "gold_first_eval/__init__.py": "e52b781f82d799eec2b1ff3f6726ff4d3a92e5209cfe168409c0ec95b8bf0105",
    "gold_first_eval/cli.py": "fa34d812344f0fe89026f3bbb1900524711c5af5cc4ef054223dd677ed29a3f4",
    "gold_first_eval/contract.py": "9b29121be3ac9b1b49ef46cc1e17bbcfafd3210f0b8b0b61674a0fbaa8f2cc08",
    "gold_first_eval/kernel/board.py": "9231ca9890a0cc2e29ea464155a483a9ce956df18554b291eb86dbbdb26f71ac",
    "gold_first_eval/kernel/leakage.py": "000298c5caeb15bd1fa4e12c696f07d2301db828000d7007064ca05111140f59",
    "gold_first_eval/kernel/metrics.py": "6879e582c0160654dff6f5f3dcb73097ec9d7ab661575d8309962a7f61adf3c4",
    "gold_first_eval/kernel/provenance.py": "ca55c3bfc7f3e6da181d4030d86197979f9f477aeac2ab32f592f36dbf5e3e97",
    "gold_first_eval/kernel/scoring.py": "67f196cf416833225f176720497484fca8ede672252d948e9867bc8d34d546b2",
    "gold_first_eval/packs/baselines.py": "449356d438bf575772f7ac440b0c8036cdc366d6e92457d973f6597fdc4041c0",
    "gold_first_eval/packs/bearing_de.py": "e02db52dfc46f9c6d88824af70d088b6a20f43312bb2c8d66b23d4e75a43bc9a",
    "gold_first_eval/packs/classifier.py": "5d42c4c64a254f766d2557a42563262db809b34a10a913598a09bd18d70e49a4",
    "gold_first_eval/pipeline.py": "2abb159b4bb3d0747c4f24eeddc1f31fa2b743a2605a32e1deb24f7aa1fa8dee",
    "tests/run_all.py": "03f2712004e792ac92404741a9b7f9a7903d29ce671a5474dd5d663a1ad40e8c",
    "tools/verify_board.py": "48f167f09b10d249ef1ffc631a6bcb06e157b25486f1c3f2eedff2fd7b2854de",
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def import_archive(archive: Path, root: Path) -> list[str]:
    raw = archive.read_bytes()
    if sha256(raw) != EXPECTED_ARCHIVE_SHA256:
        raise ValueError("Gold-first source archive SHA-256 mismatch")
    root = root.resolve()
    written: list[str] = []
    with zipfile.ZipFile(archive) as bundle:
        names = bundle.namelist()
        if len(names) != len(set(names)):
            raise ValueError("archive contains duplicate paths")
        if set(names) != set(EXPECTED_FILES):
            missing = sorted(set(EXPECTED_FILES) - set(names))
            extra = sorted(set(names) - set(EXPECTED_FILES))
            raise ValueError(f"archive inventory mismatch; missing={missing}, extra={extra}")
        payloads: dict[str, bytes] = {}
        for name, expected_hash in EXPECTED_FILES.items():
            rel = PurePosixPath(name)
            if rel.is_absolute() or ".." in rel.parts or "\\" in name:
                raise ValueError(f"unsafe archive path: {name}")
            data = bundle.read(name)
            if sha256(data) != expected_hash:
                raise ValueError(f"source hash mismatch: {name}")
            payloads[name] = data

    for name, data in payloads.items():
        if name.startswith("gold_first_eval/"):
            destination = root / "src" / name
        else:
            destination = root / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
        written.append(destination.relative_to(root).as_posix())

    for package_dir in (root / "src/gold_first_eval/kernel", root / "src/gold_first_eval/packs"):
        package_dir.mkdir(parents=True, exist_ok=True)
        init_file = package_dir / "__init__.py"
        if not init_file.exists():
            init_file.write_text('"""Original Gold-first package namespace."""\n', encoding="utf-8")
            written.append(init_file.relative_to(root).as_posix())
    return written


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    files = import_archive(args.archive, args.root)
    print(f"Imported {len(files)} source/test files after SHA-256 verification")
    for name in files:
        print(name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
