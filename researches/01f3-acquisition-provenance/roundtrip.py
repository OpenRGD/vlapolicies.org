"""Optional synthetic integration using selected upstream definitions and temporary Parquet.
No device constructors, package entry points, physical SDKs, training or recorded inputs.
Use under the reproduction instructions, outside the upstream checkout.
"""
import ast
import contextlib
import dataclasses
import logging
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace as NS
import sys
import types

from bindings import check, definitions, one, require, select
from experiment import N, RATE, Channel, SCENARIOS, curve, signal, simulate, winners

MOTORS = ("shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper")
BODY = "robots/so_follower/so_follower.py"
LEADER = "teleoperators/so_leader/so_leader.py"
FORMAT = "datasets/feature_utils.py"
WRITER = "datasets/dataset_writer.py"
DATA = "datasets/lerobot_dataset.py"


def load_functions(src, ns):
    """Isolate only allowlisted functions from digest-checked sources. Strip decorators."""
    scope = ns.__dict__

    def run(nodes):
        module = ast.Module(body=nodes, type_ignores=[])
        import __future__
        compiled = compile(module, "<pinned functions>", "exec",
                           flags=__future__.annotations.compiler_flag, dont_inherit=True)
        exec(compiled, scope)

    def bind(file, names, owner=None):
        body = definitions(src, file)
        if owner:
            body = one(body, owner, ast.ClassDef).body
        functions = []
        for name in names.split():
            f = one(body, name)
            f.decorator_list = []
            functions.append(f)
        run(functions)
        return {f.name: scope[f.name] for f in functions}

    # The newer revision calls a CycleTimer around the same phases.
    if "src/lerobot/utils/cycle_timer.py" in src:
        body = definitions(src, "utils/cycle_timer.py")
        run([one(body, k, ast.ClassDef) for k in ("_SectionStat", "_CadenceStats", "CycleTimer")])
    body = definitions(src, "utils/constants.py")
    ns.DEFAULT_FEATURES = ast.literal_eval(next(
        x.value for x in body if isinstance(x, ast.Assign) and ast.unparse(x.targets[0]) == "DEFAULT_FEATURES"))
    bind("scripts/lerobot_record.py", "record_loop")
    bind("utils/feature_utils.py", "build_dataset_frame")
    bind(FORMAT, "get_hf_features_from_features validate_frame validate_features_presence "
         "validate_feature_dtype_and_shape validate_feature_numpy_array validate_episode_buffer")
    bind("datasets/io_utils.py", "embed_images")
    robot = type("FakeFollower", (), bind(BODY, "get_observation send_action", "SOFollower"))
    ns.Teleoperator = type("FakeLeader", (), bind(LEADER, "get_action", "SOLeader"))
    writer = type("Writer", (), bind(WRITER, "_create_episode_buffer add_frame save_episode "
                  "_save_episode_data _wait_image_writer close_writer", "DatasetWriter"))
    dataset = type("Dataset", (), bind(DATA, "_require_writer add_frame save_episode", "LeRobotDataset"))
    return robot, writer, dataset


def run_case(env, classes, folder, mode):
    np = env.np
    events, reads, submissions = [], [], []
    follower_type, writer_type, dataset_type = classes
    marker = mode == "sentinel"
    model = "next_read" if marker else mode
    channels = [Channel(model) for _ in MOTORS]
    wave = ("smooth", "step") * 3
    action_rows = list(zip(*(signal(k) for k in wave)))
    step = [0]
    elapsed = [0.0]
    env.time = NS(perf_counter=lambda: elapsed[0])

    def sleep(requested):
        require(0 < requested <= 1 / RATE + 1e-10, "pacing")
        elapsed[0] += requested + 0.0002
        step[0] += 1
        require(step[0] <= N, "unexpected clock count")

    def get_state(name, **options):
        require(name == "Present_Position", "observation register")
        events.append("state")
        values = [ch.read() for ch in channels]
        reads.append(values)
        return dict(zip(MOTORS, values))

    def get_action(name, **options):
        require(name == "Present_Position", "teleop register")
        events.append("leader")
        return dict(zip(MOTORS, action_rows[step[0]]))

    def transmit(name, goals):
        require(name == "Goal_Position", "target register")
        events.append("send")
        submissions.append([goals[k] for k in MOTORS])
        for ch, key in zip(channels, MOTORS):
            ch.send(goals[key])

    env.precise_sleep = sleep
    follower, leader = follower_type(), env.Teleoperator()
    follower.name, follower.cameras = "so_follower", {}
    follower.config = leader.config = NS(num_read_retries=0, max_relative_target=None)
    follower.bus = NS(sync_read=get_state, sync_write=transmit)
    leader.bus = NS(sync_read=get_action)
    if marker:
        send = follower.send_action

        def marked(action):
            return {k: v + 16 for k, v in send(action).items()}
        follower.send_action = marked
    ds, writer = dataset_type(), writer_type()
    fields = {k: dict(shape=(6,), names=[j + ".pos" for j in MOTORS], dtype="float32")
              for k in ("observation.state", "action")}
    ds.features = dict(fields, **env.DEFAULT_FEATURES)
    ds.fps = RATE
    ds.writer = writer
    ds._is_finalized = False
    writer._meta = NS(fps=RATE, features=ds.features, total_episodes=0, total_frames=0, episodes=None,
                      video_keys=[], depth_keys=[], image_keys=[], data_path="synthetic.parquet",
                      get_task_index=lambda x: 0, save_episode_tasks=lambda x: None,
                      save_episode=lambda *args: None)
    writer._root = folder
    writer.episode_buffer = writer._streaming_encoder = writer._pq_writer = None
    writer.image_writer = writer._latest_episode = None
    writer._recorded_frames = 0
    writer._batch_encoding_size = 1
    add = ds.add_frame

    def append(row):
        events.append("append")
        require(set(row) == {"action", "observation.state", "task"}, "unexpected feature")
        add(row)
    ds.add_frame = append
    robot_processor = lambda pair: {k: v + 8 for k, v in pair[0].items()} if marker else pair[0]
    env.record_loop(follower, {"exit_early": False}, RATE, lambda pair: pair[0],
                    robot_processor, lambda obs: obs, dataset=ds, teleop=leader,
                    control_time_s=15, single_task="synthetic")
    require(step[0] == N and events == ["state", "leader", "send", "append"] * N, "phase order")
    require(not (folder / "synthetic.parquet").exists(), "unexpected early Parquet")
    try:
        ds.save_episode()
    finally:
        writer.close_writer()
    table = env.pq.ParquetFile(folder / "synthetic.parquet")
    try:
        out = table.read(use_threads=False).to_pydict()
    finally:
        table.close()
    require(out["frame_index"] == out["index"] == list(range(N)), "lost frame")
    require(out["task_index"] == out["episode_index"] == [0] * N, "episode mapping")
    reference = np.asarray(action_rows)
    np.testing.assert_array_equal(out["timestamp"], (np.arange(N) / RATE).astype("float32"))
    np.testing.assert_array_equal(out["action"], reference.astype("float32"))
    np.testing.assert_array_equal(out["observation.state"], np.asarray(reads, dtype="float32"))
    np.testing.assert_array_equal(submissions, reference + (8 if marker else 0))
    if marker:
        require(out["action"][0][0] == 0 and submissions[0][0] == 8, "pre-send source")
        return "pre-robot-processor action retained"
    peaks = []
    for j, kind in enumerate(wave):
        x = [v[j] for v in out["observation.state"]]
        u = [v[j] for v in out["action"]]
        require((x, u) == simulate(kind, model), "model vs stored values")
        peaks.append(winners(curve(x, u)))
    return peaks


def integration(directory, revision):
    src = select(directory, revision)
    trace = check(src)
    for key in ("HF_HUB_OFFLINE", "HF_DATASETS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY"):
        os.environ[key] = "1"
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        os.environ["HF_HOME"] = str(root / "hf")
        os.environ["HF_DATASETS_CACHE"] = str(root / "hf" / "datasets")
        import datasets
        from datasets.table import embed_table_storage
        import numpy as np
        import pyarrow.parquet as pq

        datasets.disable_progress_bars()
        env = types.ModuleType("_offline_recording_bindings")
        sys.modules[env.__name__] = env
        try:
            env.__dict__.update(dict(np=np, pq=pq, datasets=datasets, embed_table_storage=embed_table_storage,
                dataclasses=dataclasses, contextlib=contextlib, logging=logging, logger=logging.getLogger("offline"),
                torch=NS(Tensor=type("NotATensor", (), {})), ACTION="action", OBS_STR="observation",
                is_valid_numpy_dtype_string=lambda d: d in ("float32", "int64"),
                is_language_column=lambda k: False, compute_episode_stats=lambda *a: {}))
            classes = load_functions(src, env)
            print(revision, trace)
            for mode in SCENARIOS + ("sentinel",):
                folder = root / mode
                folder.mkdir()
                print(revision, mode, run_case(env, classes, folder, mode))
        finally:
            del sys.modules[env.__name__]
    print("SYNTHETIC ONLY | Parquets=5 | rows=2240 | hardware=0")
