"""Compare supplied archive bytes without extraction, driver imports or hardware I/O."""
import hashlib
from io import BytesIO
import json
from pathlib import PurePosixPath
import stat
from zipfile import ZipFile


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def unique(items):
    result = {}
    for key, value in items:
        require(key not in result, "Duplicate JSON field")
        result[key] = value
    return result


def decode(data):
    return json.loads(data, object_pairs_hook=unique)


def payload(obj, exclude=()):
    keep = {key: value for key, value in obj.items() if key not in exclude}
    return sha(json.dumps(keep, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                          allow_nan=False).encode("utf-8"))


def members(data, prefix=""):
    """Read bounded collections of regular members in memory. Never unpack."""
    require(len(data) <= 16*1024*1024, "Archive size")
    result = {}
    with ZipFile(BytesIO(data)) as archive:
        info = archive.infolist()
        require(len(info) <= 1000 and sum(x.file_size for x in info) <= 32*1024*1024,
                "Expanded archive size")
        for item in info:
            name = item.filename
            parts = name.rstrip("/").split("/")
            kind = stat.S_IFMT(item.external_attr >> 16)
            require(name == item.orig_filename and "\\" not in name
                    and all(p not in ("", ".", "..") for p in parts), "Ambiguous archive path")
            if item.is_dir():
                continue
            require(name.startswith(prefix) and kind in (0, stat.S_IFREG), "Unexpected archive entry")
            key = name[len(prefix):]
            require(key and key not in result, "Duplicate archive member")
            result[key] = archive.read(item)
    return result


def bundle_digest(files):
    """Use the original producer's component-wise path order and byte digests."""
    h = hashlib.sha256()
    for path in sorted(files, key=PurePosixPath):
        h.update(path.encode("utf-8")+b"\0"+sha(files[path]).encode("ascii")+b"\n")
    return h.hexdigest()


def check_manifest(files, expected):
    require(bool(expected) and set(files) == set(expected), "Manifest membership differs")
    require(all(sha(files[k]) == v for k, v in expected.items()), "Manifest digest differs")
    return len(expected)


def projection_digest(record):
    value = payload(record, ("projection_id", "projection_payload_sha256",
                             "projection_commitment_scope"))
    require(record.get("projection_id") == "sha256:"+value and
            record.get("projection_payload_sha256") == value, "Projection digest differs")
    return value


def check_chain(bundle, paths, reconciled, commissioned, safety, validation, projection,
                classification, observation):
    """Follow named commitments. The observation itself is not authenticated."""
    src = projection["canonical_source"]
    digest = bundle_digest(bundle)
    require(digest == src["bundle_sha256"] == reconciled["source"]["bundle_sha256"],
            "Bundle mismatch")
    check_manifest({k: bundle[v] for k, v in paths.items()}, src["source_file_sha256"])
    require(safety["source_commitments"]["commissioned_actuation_profile_sha256"] ==
            payload(commissioned), "Commissioned profile differs")
    require(safety["source_commitments"]["reconciled_readiness_sha256"] ==
            payload(reconciled), "Readiness differs")
    require(validation["source_commitments"]["grounded_runtime_safety_profile_sha256"] ==
            payload(safety), "Runtime reference differs")
    refs = projection["source_commitments"]
    require(refs["reconciled_readiness_canonical_payload_sha256"] == payload(reconciled),
            "Projection readiness differs")
    for key, record in (("grounded_runtime_safety", safety),
                        ("grounded_runtime_validation", validation)):
        require(payload(record, ("profile_sha256",)) == record["profile_sha256"] ==
                refs[key+"_self_profile_sha256"], "Profile digest differs")
        require(refs[key+"_canonical_payload_sha256"] == payload(record), "Payload differs")
    value = projection_digest(projection)
    for record in (classification, observation):
        ref = record["projection_binding"]
        require(ref["projection_payload_sha256"] == value and ref["projection_id"] == "sha256:"+value,
                "Wrong projection reference")
    return {"bundle_members": len(bundle), "named_sources": len(paths),
            "consistent_references": True, "observation_authenticated": False,
            "hardware_authorized": False}
