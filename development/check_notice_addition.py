"""Compare only game-source files against the published pre-notice tree fingerprints."""
import hashlib
import json
from pathlib import Path

DEV = Path(__file__).resolve().parent
ROOT = DEV.parent
NOTICE = "style/fonts/LICENSE-Apache-2.0.txt"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def tree(items):
    return digest(json.dumps(items,sort_keys=True,ensure_ascii=True).encode("utf-8"))


def run():
    sealed = json.loads((ROOT/"ai"/"stimulus-hashes.json").read_text(encoding="utf-8"))
    result = {}
    for name,(expected,count) in sealed.items():
        directory = ROOT/"site"/"games"/name
        files = {p.relative_to(directory).as_posix():digest(p.read_bytes())
                 for p in directory.rglob("*") if p.is_file()}
        additions = {NOTICE:files[NOTICE]} if name.startswith("2048/") else {}
        first_release = {key:value for key,value in files.items() if key not in additions}
        assert len(first_release)==count and tree(first_release)==expected,name
        if additions:
            assert additions[NOTICE]==digest((DEV/"notices"/"Apache-2.0.txt").read_bytes())
        result[name] = {"participant_freeze":{"files":count,"sha256":expected},
                        "current_local_source":{"files":len(files),"sha256":tree(files)},
                        "added_nonruntime_files":additions,"original_files_all_match":True}
    (DEV/"qa"/"notice-manifest-comparison.json").write_text(
        json.dumps(result,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    run()
