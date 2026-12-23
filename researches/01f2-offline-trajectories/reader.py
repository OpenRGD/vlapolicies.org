"""Read the single selected episode. Build the portable file with pack.py."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import sys
import sysconfig

# Source component for development inside a trusted checkout. Use the
# assembled program for private data. No second filesystem reader.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "01f1-local-evidence"))
try:
    from audit import Tree, Skip, walk_files, LIMIT
finally:
    sys.path.pop(0)

from trajectory import characterize, JOINTS, RATE, N
from notebook import render

ROOT = ".cache/huggingface/lerobot/openrgd/so101-smoke"
VECTORS = ("observation.state", "action")
STUDY = "VLA-POLICIES-01F.2"

# Bounded Parquet selection retained from the companion to 01F.1.
def libraries():
    # Keep -S: no site initialization, user packages or .pth execution.
    for key in ("purelib", "platlib"):
        folder = sysconfig.get_path(key)
        if folder and os.path.isabs(folder) and folder not in sys.path:
            sys.path.append(folder)
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except Exception:
        raise Skip("pyarrow_unavailable_in_this_environment") from None
    return pa, pq


def one_file(tree, folder):
    root = ROOT + "/" + folder
    before = tree.notes.copy()
    files = walk_files(tree, root, (".parquet",))
    if tree.notes != before or len(files) != 1:
        raise Skip("expected_one_" + ("data" if folder == "data" else "episode") + "_file")
    match = re.fullmatch(r"/chunk-([0-9]{1,8})/file-([0-9]{1,8})\.parquet",
                         files[0][len(root):])
    if not match:
        raise Skip("unrecognized_v3_layout")
    raw, status = tree.get(files[0], "bytes")
    if raw is None:
        raise Skip(status)
    return raw, tuple(map(int, match.groups()))


def columns(pa, pq, raw, names, max_rows):
    if not raw.startswith(b"PAR1") or not raw.endswith(b"PAR1"):
        raise Skip("invalid_parquet_envelope")
    reader = pq.ParquetFile(pa.BufferReader(raw), thrift_string_size_limit=LIMIT,
                            thrift_container_size_limit=100000)
    try:
        meta = reader.metadata
        if not (0 < meta.num_rows <= max_rows and meta.num_row_groups <= 512
                and 0 < meta.num_columns <= 512):
            raise Skip("parquet_size_or_shape_outside_scope")
        if sum(meta.row_group(i).total_byte_size for i in range(meta.num_row_groups)) > 8 * LIMIT:
            raise Skip("parquet_uncompressed_size_limit")
        available = reader.schema_arrow.names
        if len(available) != len(set(available)) or not set(names).issubset(available):
            raise Skip("required_columns_missing_or_ambiguous")
        if any(meta.row_group(i).column(j).file_path
               for i in range(meta.num_row_groups) for j in range(meta.num_columns)):
            raise Skip("external_parquet_reference")
        table = reader.read(columns=list(names), use_threads=False, use_pandas_metadata=False)
        if set(table.column_names) != set(names) or table.num_rows != meta.num_rows:
            raise Skip("unexpected_decoded_shape")
        table.validate(full=True)
        return table.to_pydict()
    finally:
        reader.close()


def finite(x):
    return type(x) in (float, int) and math.isfinite(x)


def integer_eq(x, target):
    return type(x) is int and x == target


def names_check(features):
    found = []
    for key in VECTORS:
        names = features[key].get("names")
        if not isinstance(names, list) or not all(isinstance(s, str) for s in names):
            return "not_available"
        found.append(tuple(i.removesuffix(".pos") for i in names))
    if found[0] != found[1]:
        return "state_action_order_differs"
    if found[0] == JOINTS:
        return "same_expected_order"
    return "same_other_order" if sorted(found[0]) == sorted(JOINTS) else "unrecognized_labels"


def timeline(times, fps):
    good = all(finite(t) and 0 <= t <= 1e10 for t in times)
    result = {"finite_nonnegative_in_scope": good, "strictly_increasing": False}
    if not good or len(times) < 2:
        return result
    dt = [b - a for a, b in zip(times, times[1:])]
    result.update(strictly_increasing=min(dt) > 0,
                  span_s=round(times[-1] - times[0], 7),
                  min_step_ms=round(min(dt) * 1000, 5),
                  max_step_ms=round(max(dt) * 1000, 5))
    if finite(fps) and 0.01 <= fps <= 10000:
        # Diagnostic only. Recorded time can be generated from frame_index.
        deviations = [abs((t - times[0]) * fps - i) for i, t in enumerate(times)]
        result.update(declared_fps=fps, max_nominal_grid_error_ms=round(
            max(deviations) * 1000 / fps, 5),
            at_or_beyond_half_frame=sum(d >= 0.5 for d in deviations))
    return result


def episode(tree, out):
    info, status = tree.get(ROOT + "/meta/info.json")
    if info is None:
        raise Skip("info_" + status)
    features = info.get("features")
    if not isinstance(features, dict) or not all(isinstance(f, dict) for f in features.values()):
        raise Skip("unrecognized_features")
    if not set(VECTORS).issubset(features):
        raise Skip("state_or_action_not_declared")
    out["visual_features"] = sum(f.get("dtype") in ("video", "image") for f in features.values())
    out["joint_labels"] = names_check(features)
    raw, data_id = one_file(tree, "data")
    index_raw, meta_id = one_file(tree, "meta/episodes")
    pa, pq = libraries()
    data = columns(pa, pq, raw, VECTORS + ("index", "frame_index", "episode_index",
                                           "task_index", "timestamp"), 4096)
    n = len(data["index"])
    out["decoded_rows"] = n
    expected = {"episode_index": 0, "length": n, "dataset_from_index": 0,
                "dataset_to_index": n, "data/chunk_index": data_id[0],
                "data/file_index": data_id[1], "meta/episodes/chunk_index": meta_id[0],
                "meta/episodes/file_index": meta_id[1]}
    idx = columns(pa, pq, index_raw, expected, 64)
    out["episode_rows"] = len(idx["episode_index"])
    fps = info.get("fps")
    out["timestamps"] = timeline(data["timestamp"], fps)
    if fps != RATE or type(fps) not in (int, float):
        raise Skip("different_nominal_rate")
    checks = {
        "one_episode_448_rows": integer_eq(info.get("total_episodes"), 1)
            and integer_eq(info.get("total_frames"), n) and n == N,
        "episode_zero": all(integer_eq(x, 0) for x in data["episode_index"]),
        "frame_order": all(integer_eq(x, i) for i, x in enumerate(data["frame_index"])),
        "global_order": all(integer_eq(x, i) for i, x in enumerate(data["index"])),
        "episode_bounds": out["episode_rows"] == 1 and all(
            integer_eq(idx[k][0], v) for k, v in expected.items() if "/" not in k),
        "file_references": out["episode_rows"] == 1 and all(
            integer_eq(idx[k][0], v) for k, v in expected.items() if "/" in k),
        "task_indices_nonnegative": all(type(x) is int and x >= 0 for x in data["task_index"]),
        "single_task": len(set(data["task_index"])) == 1,
        "increasing_time": out["timestamps"]["strictly_increasing"],
        "declared_fps_in_scope": "declared_fps" in out["timestamps"],
        "nearest_nominal_frame": out["timestamps"].get("at_or_beyond_half_frame") == 0,
        "expected_labels": out["joint_labels"] == "same_expected_order",
        "no_visual_features_declared": out["visual_features"] == 0,
    }
    for key in VECTORS:
        short = key.rsplit(".", 1)[-1]
        valid = sum(isinstance(row, list) and len(row) == 6 and all(map(finite, row))
                    for row in data[key])
        out[short + "_finite_six_rows"] = valid
        checks[short + "_shape_and_values"] = valid == n and features[key].get("shape") == [6] and type(features[key]["shape"][0]) is int
    out["review"] = [k for k, ok in checks.items() if not ok]
    if out["review"]:
        raise Skip("review")
    # Compare every stored timestamp to the nominal sequence, not just extrema.
    out["timestamps"]["exact_f32_grid"] = all(
        t == struct.unpack("<f", struct.pack("<f", i / RATE))[0]
        for i, t in enumerate(data["timestamp"]))
    out["timestamps"]["exact_f64_grid"] = all(
        t == i / RATE for i, t in enumerate(data["timestamp"]))
    return data["observation.state"], data["action"]


def receipt():
    return {"study": STUDY, "scope": "LOCAL_DESCRIPTIVE_ONLY",
            "hardware_access": False, "hardware_authorized": False, "pilot_ready": False,
            "policy_choice": "WITHHELD", "dataset_origin_verified": False,
            "physical_rate_verified": False, "synchronization_verified": False,
            "coordinate_system_verified": False, "applied_action_verified": False,
            "physical_tracking": None, "physical_latency": None, "physical_units": None,
            "calibration_checked": False, "new_trials": 0}


def verify_again(home, first):
    # A second bounded read catches common replacements between files. No
    # historical digest is assumed. The result is not an atomic snapshot.
    second = Tree(home)
    if len(first.digests) != 3 or first.notes:
        raise Skip("unexpected_selection")
    second.inspect(ROOT + "/meta/info.json", "bytes")
    for folder in ("data", "meta/episodes"):
        one_file(second, folder)
    if second.notes or first.digests != second.digests:
        raise Skip("input_changed")


def inspect_episode(home, *, html=False):
    result = receipt()
    info = {}
    try:
        tree = Tree(home)
        state, action = episode(tree, info)
        metrics = characterize(state, action)
        verify_again(home, tree)
        result.update(status="described", checks=info, sources_stable_on_reread=True,
                      **metrics)
        if html:
            # Only the optional private rendering has a local identifier.
            fingerprints = sorted(tree.digests.values())
            ref = hashlib.sha256("\n".join(fingerprints).encode("ascii")).hexdigest()
            return render(result, state, action, local_ref=ref)
        return result
    except Skip as exc:
        # Only fixed error codes, never a path, exception string, or raw value.
        err = exc.args[0]
    except (OSError, RuntimeError, TypeError, ArithmeticError, ValueError, KeyError):
        err = "reader_or_numeric_error"
    except Exception:
        err = "unsupported_environment_or_data"
    failed = receipt()
    failed.update(status="withheld", reason=err, review=info.get("review", []))
    return failed


def main():
    if not (sys.platform.startswith("linux") and sys.flags.isolated and sys.flags.no_site
            and sys.dont_write_bytecode and sys.version_info >= (3, 9)
            and sys.argv[1:] in ([], ["--html"])):
        raise SystemExit("Linux, Python 3.9+. python -I -B -S SO101-01F2.py [--html]")
    page = sys.argv[1:] == ["--html"]
    result = inspect_episode(Path.home(), html=page)
    if isinstance(result, str):
        sys.stdout.buffer.write(result.encode("utf-8"))
    else:
        print(json.dumps(result, separators=(",", ":"), allow_nan=False),
              file=sys.stderr if page else sys.stdout)
        if result["status"] != "described":
            raise SystemExit(2)
