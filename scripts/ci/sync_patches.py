#!/usr/bin/env python3
"""sync_patches.py — Lumo-Browser (Windows) から Lumo-Browser-Linux へ
A分類パッチと資産を取り込むスクリプト（計画書 §6.2）。

使い方:
  python3 sync_patches.py verify
      SYNC.json の記録と Linux 側コピーの実ハッシュを突き合わせる。
      ずれているファイルがあれば drift として報告し、終了コード 2 で終わる。
      build-stage-linux の setup 先頭でもこの検証が走る想定。

  python3 sync_patches.py import --source <Lumo-Browser のチェックアウト> \
      --commit <取り込み元コミット SHA>
      指定コミット時点のソースから A分類ファイルを取り込む。
      drift ガード: Linux 側コピーの現行ハッシュが「SYNC.json の記録」とも
      「取り込み元の新しいハッシュ」とも違う場合は、Linux 側で独自に
      書き換えられた痕跡とみなして取り込みを中止する（上書きで消さない）。

B分類は Linux リポ側が正本のため、このスクリプトでは取り込まない
（SYNC.json に未作成／移植メモとして記録するだけ）。
C分類と対象外は Linux リポに置かない。
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SYNC_PATH = REPO_ROOT / "scripts/ci/lumo_patches/SYNC.json"


def sha256_of(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def blob_sha_of(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def load_sync():
    return json.loads(SYNC_PATH.read_text(encoding="utf-8"))


def save_sync(sync):
    SYNC_PATH.write_text(
        json.dumps(sync, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def cmd_verify(_args):
    sync = load_sync()
    problems = []
    checked = 0
    registered_patches = set()
    seen_numbers = {}
    for e in sync["entries"]:
        p = REPO_ROOT / e["path"]
        if e["kind"] == "patch":
            number = Path(e["path"]).name[:4]
            if number in seen_numbers:
                problems.append(
                    f"duplicate patch number {number}: "
                    f"{seen_numbers[number]} and {e['path']}")
            seen_numbers[number] = e["path"]
        if e["status"] == "skipped":
            # Skipped patches (Windows-only / excluded by owner
            # decision, e.g. the startup lock 0019) must not be
            # present: branding applies every *.patch it finds,
            # so a stray copy would silently enter the build.
            if p.is_file():
                problems.append(
                    f"skipped patch present on disk: {e['path']}")
            continue
        if e["kind"] == "patch":
            registered_patches.add(e["path"])
        # Both synced (A) and created (B) entries carry a
        # recorded sha256; check both. B entries used to be
        # skipped here, so a corrupted or edited B patch passed
        # the setup gate unnoticed.
        if not p.is_file():
            problems.append(f"missing: {e['path']}")
            continue
        checked += 1
        actual = sha256_of(p.read_bytes())
        if actual != e["sha256"]:
            problems.append(
                f"drift: {e['path']} recorded={e['sha256'][:12]} "
                f"actual={actual[:12]}")
    # The patch directory must contain exactly the registered
    # patches: an unregistered *.patch would be applied by
    # branding without ever having been reviewed or recorded.
    patch_dir = REPO_ROOT / "scripts/ci/lumo_patches"
    on_disk = {
        str(p.relative_to(REPO_ROOT))
        for p in patch_dir.glob("*.patch")
    }
    for extra in sorted(on_disk - registered_patches):
        problems.append(f"unregistered patch on disk: {extra}")
    if problems:
        print("SYNC CHECK FAILED:")
        for p in problems:
            print(" ", p)
        return 2
    print(f"SYNC OK: {checked} files match SYNC.json "
          f"(source {sync['source_repo']}@{sync['source_commit'][:12]})")
    return 0


def cmd_import(args):
    source = Path(args.source).resolve()
    sync = load_sync()
    updates = []
    for e in sync["entries"]:
        if e["class"] != "A" or e["status"] != "synced":
            continue
        src_file = source / e["path"]
        if not src_file.is_file():
            print(f"import aborted: source file missing: {src_file}")
            return 2
        new_data = src_file.read_bytes()
        new_hash = sha256_of(new_data)
        dest = REPO_ROOT / e["path"]
        local_hash = sha256_of(dest.read_bytes()) if dest.is_file() else None
        if (local_hash is not None and local_hash != e["sha256"]
                and local_hash != new_hash):
            print(f"import aborted: drift detected in {e['path']}")
            print(f"  recorded={e['sha256'][:12]} local={local_hash[:12]} "
                  f"source={new_hash[:12]}")
            print("  The Linux copy was modified locally; refusing to "
                  "overwrite. Resolve the drift manually first.")
            return 2
        if local_hash != new_hash:
            updates.append((e, new_data, new_hash))
    for e, data, new_hash in updates:
        dest = REPO_ROOT / e["path"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        e["sha256"] = new_hash
        e["source_blob_sha"] = blob_sha_of(data)
        e["source_commit"] = args.commit
        print(f"updated: {e['path']}")
    sync["source_commit"] = args.commit
    save_sync(sync)
    print(f"import done: {len(updates)} files updated, "
          f"source commit {args.commit}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("verify")
    imp = sub.add_parser("import")
    imp.add_argument("--source", required=True,
                     help="Lumo-Browser (Windows) のチェックアウトパス")
    imp.add_argument("--commit", required=True,
                     help="取り込み元コミット SHA")
    args = ap.parse_args()
    if args.cmd == "verify":
        return cmd_verify(args)
    return cmd_import(args)


if __name__ == "__main__":
    sys.exit(main())
