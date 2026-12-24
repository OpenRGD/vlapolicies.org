"""Read an exact upstream source selection. Source inspection never imports LeRobot."""
import ast
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIN = "efcac211e5a23ab86f4f13736242ee1cc0aa9fe213004db7bf14536800dd6433"


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def manifest():
    data = (HERE / "sources.json").read_bytes()
    require(hashlib.sha256(data).hexdigest() == PIN, "source manifest changed")
    return json.loads(data)


def select(directory, revision):
    """Use exactly the bytes checked in memory. An unchecked checkout is never executed."""
    selected = {}
    root = Path(directory)
    for name, digest in manifest()[revision]["sha256"].items():
        f = root / name
        require(f.is_file() and not f.is_symlink() and f.stat().st_size <= 1024**2, "file: " + name)
        data = f.read_bytes()
        require(hashlib.sha256(data).hexdigest() == digest, "source mismatch: " + name)
        selected[name] = data.decode("utf-8")
    return selected


def definitions(files, subpath):
    return ast.parse(files["src/lerobot/" + subpath], filename=subpath).body


def one(nodes, name, kind=ast.FunctionDef):
    hits = [n for n in nodes if isinstance(n, kind) and n.name == name]
    require(len(hits) == 1, "unique definition needed for " + name)
    return hits[0]


def check(files):
    script = definitions(files, "scripts/lerobot_record.py")
    loop = one(script, "record_loop")
    calls = [(n.lineno, ast.unparse(n.func), [ast.unparse(v) for v in n.args])
             for n in ast.walk(loop) if isinstance(n, ast.Call)]
    calls.sort()
    trace = [(lineno, name) for lineno, name, args in calls if name in
             {"robot.get_observation", "teleop.get_action", "robot.send_action", "dataset.add_frame"}]
    require([name for _, name in trace] ==
            ["robot.get_observation", "teleop.get_action", "robot.send_action", "dataset.add_frame"],
            "review data flow")
    require([args[1] for _, name, args in calls if name == "build_dataset_frame"] ==
            ["obs_processed", "action_values"], "review feature sources")
    require(not any(isinstance(n, ast.Name) and n.id == "_sent_action" and
                    isinstance(n.ctx, ast.Load) for n in ast.walk(loop)), "review returned action")
    module = definitions(files, "datasets/dataset_writer.py")
    writer = one(module, "DatasetWriter", ast.ClassDef)
    add = one(writer.body, "add_frame")
    require(any(isinstance(n, ast.Assign) and ast.unparse(n) ==
                "timestamp = frame_index / self._meta.fps" for n in ast.walk(add)), "review timestamp")
    return trace
