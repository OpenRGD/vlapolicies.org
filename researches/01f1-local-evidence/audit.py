"""SO-101 evidence inventory for Linux, Python 3.9+. Run with -I -B -S.

Reads regular files only under the selected home snapshot. No robot interface,
network, unpickling, git subprocess, model import, log writes or calibration.
Output is an aggregate inventory unless --private is explicitly selected.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys


REFERENCE = {}
SCHEMA = "VLA-POLICIES-01F.1"
LIMIT = 2 * 1024 * 1024
MAX_ENTRIES = 600
ROLES = ("follower", "leader")
NAMES = {"follower": "robots/so_follower/openrgd_follower.json",
         "leader": "teleoperators/so_leader/openrgd_leader.json"}
JOINTS = ("shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper")
SOURCES = ("lerobot/motors/feetech/feetech.py", "lerobot/motors/motors_bus.py",
           "lerobot/robots/so_follower/so_follower.py", "rgd_lerobot/adapter.py",
           "rgd_lerobot/body.py", "rgd_lerobot/prearm_readonly.py")


class Skip(Exception):
    pass


def components(name):
    parts = name.split("/")
    if any(x in (".", "..", "") or "\x00" in x for x in parts):
        raise Skip("invalid_path")
    return parts


def distinct(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("Duplicate key")
        out[key] = value
    return out


def reject_constant(_):
    raise ValueError("Non-finite number")


def parse(raw):
    obj = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=distinct, parse_constant=reject_constant)
    if type(obj) is not dict:
        raise ValueError("Expected object")
    return obj


class Tree:
    """No-follow component traversal. Inspect O_PATH handles before any reads."""

    def __init__(self, base):
        absolute = os.fspath(base)
        if not absolute.startswith("/") or absolute.split("/")[1] in ("", "sys", "dev", "proc"):
            raise Skip("invalid_root")
        self.base = absolute[1:]
        components(self.base)
        self.notes = Counter()
        self.digests = {}
        self.remaining = 1200
        fd = self.handle(None)
        os.close(fd)

    def handle(self, name):
        parts = components(self.base)
        if name is not None:
            parts.extend(components(name))
        fd = os.open("/", os.O_PATH | os.O_DIRECTORY)
        try:
            for i, part in enumerate(parts):
                nxt = os.open(part, os.O_PATH | os.O_NOFOLLOW, dir_fd=fd)
                os.close(fd)
                fd = nxt
                mode = os.fstat(fd).st_mode
                if stat.S_ISLNK(mode):
                    raise Skip("symlink_skipped")
                if i < len(parts)-1 or name is None:
                    if not stat.S_ISDIR(mode):
                        raise Skip("not_directory")
            return fd
        except BaseException:
            os.close(fd)
            raise

    def inspect(self, name, kind):
        if self.remaining <= 0:
            raise Skip("inspection_limit")
        self.remaining -= 1
        fd = self.handle(name)
        try:
            before = os.fstat(fd)
            if kind == "folder":
                if not stat.S_ISDIR(before.st_mode):
                    raise Skip("not_directory")
                listing = os.open(".", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                try:
                    names = []
                    with os.scandir(listing) as entries:
                        for item in entries:
                            if len(names) >= MAX_ENTRIES:
                                raise Skip("directory_limit")
                            names.append(item.name)
                    return sorted(names)
                finally:
                    os.close(listing)
            if not stat.S_ISREG(before.st_mode):
                raise Skip("nonregular_skipped")
            if kind == "size":
                return before.st_size
            if before.st_size > LIMIT:
                raise Skip("file_limit")
            # The descriptor still references the checked inode if its path was replaced.
            with open("/proc/self/fd/"+str(fd), "rb") as stream:
                raw = stream.read(LIMIT+1)
            after = os.fstat(fd)
            if (len(raw) != before.st_size or before.st_mtime_ns != after.st_mtime_ns or
                    before.st_ctime_ns != after.st_ctime_ns):
                raise Skip("changed_during_read")
            digest = hashlib.sha256(raw).hexdigest()
            self.digests[name] = digest
            if kind == "json":
                return parse(raw)
            return raw
        finally:
            os.close(fd)

    def get(self, name, kind="json"):
        try:
            return self.inspect(name, kind), "seen"
        except FileNotFoundError:
            return None, "not_seen"
        except Skip as exc:
            status = exc.args[0]
        except (ValueError, RecursionError, UnicodeError):
            status = "malformed"
        except OSError:
            status = "unreadable"
        self.notes[status] += 1
        return None, status


def walk_files(tree, root, extensions, depth=2):
    """Fixed depth, fixed directory budget. No helper programs or glob expansion."""
    pending = [(root, 0)]
    visited = 0
    found = []
    while pending:
        parent, level = pending.pop()
        visited += 1
        if visited > 100:
            tree.notes["directory_limit"] += 1
            break
        listing, _ = tree.get(parent, "folder")
        for name in listing or ():
            path = parent+"/"+name
            if name.lower().endswith(extensions):
                size, _ = tree.get(path, "size")
                if size:
                    found.append(path)
                elif size == 0:
                    tree.notes["empty_file"] += 1
            elif level < depth and not name.startswith("."):
                pending.append((path, level+1))
    return found


def calibration(tree, folder, role, expected=None, copy=False):
    key = NAMES[role]
    name = folder+"/"+(key.split("/")[-1] if copy else key)
    data, status = tree.get(name)
    if data is None:
        return {"status": status}
    complete = set(data) == set(JOINTS)
    ids = set()
    for joint, row in data.items():
        if not isinstance(row, dict) or not all(type(row.get(k)) is int for k in
                ("id", "drive_mode", "homing_offset", "range_min", "range_max")):
            complete = False
            break
        ids.add(row["id"])
        complete &= row["range_min"] < row["range_max"]
        if role == "follower" and joint in JOINTS:
            complete &= row["id"] == JOINTS.index(joint)+1
    valid = complete and ids == set(range(1, 7))
    return {"status": "shape_ok" if valid else "shape_anomaly",
            "bytes_vs_reference": ("no_reference" if not expected else
                                   "match" if tree.digests[name] == expected else "different")}


def dataset(tree, root):
    meta, status = tree.get(root+"/meta/info.json")
    if meta is None:
        return {"status": status}
    counts = [meta.get(k) for k in ("total_episodes", "total_frames")]
    valid = all(type(x) is int and 0 <= x < 10**10 for x in counts)
    features = meta.get("features")
    if type(features) is not dict or not all(type(v) is dict for v in features.values()):
        features = {}
    visual = sum(v.get("dtype") in ("video", "image") for v in features.values())
    shards = walk_files(tree, root+"/data", (".parquet",))
    episodes = walk_files(tree, root+"/meta/episodes", (".parquet",))
    videos = walk_files(tree, root+"/videos", (".mp4", ".mkv", ".avi"), 3)
    ok = valid and all(counts) and "observation.state" in features and "action" in features
    return {"status": "metadata_seen" if ok else "metadata_incomplete",
            "episodes": counts[0] if valid else None, "frames": counts[1] if valid else None,
            "reported_counts_match": bool(valid and counts == [1, 448]),
            "visual_features": visual, "data_candidates": len(shards),
            "episode_index_candidates": len(episodes), "video_candidates": len(videos),
            "content_verified": False, "synchronization_verified": False}


def checkout(tree, root, private):
    """Read HEAD and loose or packed local branch references, without invoking Git."""
    head, status = tree.get(root+"/.git/HEAD", "bytes")
    if head is None:
        return {"status": status}
    text = head.strip()
    if text.startswith(b"ref: "):
        ref = text[5:]
        if not re.fullmatch(rb"refs/heads/[A-Za-z0-9._/-]{1,220}", ref):
            return {"status": "unresolved"}
        raw, state = tree.get(root+"/.git/"+ref.decode("ascii"), "bytes")
        if raw is None and state == "not_seen":
            packed, _ = tree.get(root+"/.git/packed-refs", "bytes")
            matches = [line.split()[0] for line in (packed or b"").splitlines()
                       if len(line.split()) == 2 and line.split()[1] == ref]
            raw = matches[0] if len(matches) == 1 else None
        text = (raw or b"").strip()
    if not re.fullmatch(rb"[0-9a-f]{40}(?:[0-9a-f]{24})?", text):
        return {"status": "unresolved"}
    result = {"status": "revision_seen", "working_tree_verified": False}
    if private:
        result["revision"] = text.decode("ascii")
    return result


def version(tree, repo):
    """Report only a literal numeric project version, never evaluate project code."""
    raw, status = tree.get(repo+"/pyproject.toml", "bytes")
    if raw is None:
        return status
    inside = False
    for line in raw.splitlines():
        if line.strip().startswith(b"["):
            inside = line.strip() == b"[project]"
        if inside:
            match = re.fullmatch(rb"""version\s*=\s*["']([0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}(?:\.dev[0-9]{1,4})?)["']""",
                                 line.strip())
            if match:
                return match[1].decode("ascii")
    return "unresolved"


def sources(tree, repo, package, ref):
    tally = Counter()
    for name in SOURCES:
        if not name.startswith(package+"/"):
            continue
        file = repo+"/src/"+name
        _, status = tree.get(file, "bytes")
        if status != "seen":
            tally[status] += 1
        elif name not in ref:
            tally["seen_no_reference"] += 1
        else:
            tally["match" if tree.digests[file] == ref[name] else "different"] += 1
    return dict(tally)


def checkpoints(tree, folder):
    """Check weight-file presence only. Never deserialize or import a model."""
    roots, _ = tree.get(folder, "folder")
    stats = Counter()
    for name in roots or []:
        if name.startswith("."):
            continue
        base = folder+"/"+name+"/checkpoints"
        steps, _ = tree.get(base, "folder")
        for step in steps or ():
            if step != "last" and not re.fullmatch("[0-9]+", step):
                continue
            root = base+"/"+step+"/pretrained_model"
            cfg, _ = tree.get(root+"/config.json")
            if cfg is None:
                continue
            kind = cfg.get("type")
            label = kind if kind in ("act", "smolvla") else "other"
            size, _ = tree.get(root+"/model.safetensors", "size")
            stats[label+("_candidate" if size else "_config_only")] += 1
    return dict(stats)


def previous(tree, folder, reference):
    entries, status = tree.get(folder, "folder")
    if entries is None:
        return {"status": status}
    counts = Counter()
    for name in entries:
        if not name.endswith(".json") or "follower" not in name.lower():
            continue
        key = folder+"/"+name
        obj, _ = tree.get(key)
        if obj is None:
            continue
        if not isinstance(obj.get("readiness"), dict) or not isinstance(obj.get("findings"), list):
            counts["other_json"] += 1
            continue
        counts["records"] += 1
        if tree.digests.get(key) == reference:
            counts["reference_matches"] += 1
        if any(isinstance(v, dict) and v.get("observation_status") == "OBSERVED_MISMATCH"
               for v in obj["findings"]):
            counts["records_with_mismatch"] += 1
    return {"status": "listing_seen", "counts": dict(counts)}


def recover(home, ref, private=False):
    tree = Tree(home)
    work = ref.get("work", "robotics")
    cache = ref.get("cache", ".cache/huggingface/lerobot")
    repo = work+"/lerobot"
    adapter = work+"/"+ref.get("adapter", "rgd-lerobot")
    expected = ref.get("sources", {})
    results = {
        "study": SCHEMA, "scope": "SELECTED_FILES_ONLY", "private": private,
        "calibration": {r: calibration(tree, cache+"/calibration", r, ref.get(r)) for r in ROLES},
        "copies": [{r: calibration(tree, work+"/"+copy, r, ref.get(r), True) for r in ROLES}
                   for copy in ref.get("copy", [])],
        "datasets": [dataset(tree, d) for d in (cache+"/openrgd/so101-smoke",
                     work+"/datasets/openrgd/so101-smoke", work+"/datasets/so101-smoke")],
        "lerobot": {"git": checkout(tree, repo, private), "declared": version(tree, repo),
                    "sources": sources(tree, repo, "lerobot", expected)},
        "adapter": {"git": checkout(tree, adapter, private), "declared": version(tree, adapter),
                    "sources": sources(tree, adapter, "rgd_lerobot", expected)},
        "checkpoint_files": checkpoints(tree, repo+"/outputs/train"),
        "historical_records": previous(tree, work+"/"+ref.get("evidence",
                  "reports/prearm"), ref.get("prior_observation")),
        "hardware_access": False, "hardware_authorized": False, "pilot_ready": False,
        "policy_choice": "WITHHELD"}
    results["inspection_warnings"] = dict(tree.notes)
    if private:
        results["local_digests"] = tree.digests
    return results


def main():
    parser = argparse.ArgumentParser(description="Offline SO-101 file inventory. No hardware commands.")
    parser.add_argument("--home", type=Path, help="absolute home or offline snapshot directory")
    parser.add_argument("--cache", help="relative LeRobot data root beneath the selected home")
    parser.add_argument("--work", help="relative parent of the repositories under the selected home")
    parser.add_argument("--private", action="store_true", help="include local paths and hashes. Keep private.")
    args = parser.parse_args()
    if not sys.platform.startswith("linux") or not hasattr(os, "O_PATH"):
        raise SystemExit("Use this reader on Linux.")
    try:
        ref = dict(REFERENCE)
        for key in ("work", "cache"):
            path = getattr(args, key)
            if path is not None:
                components(path)
                ref[key] = path
        result = recover(args.home or Path.home(), ref, args.private)
    except (OSError, Skip, ValueError, RuntimeError):
        raise SystemExit("Selected home unavailable or unsupported. No evidence conclusion.")
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
