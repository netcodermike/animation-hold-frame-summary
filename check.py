"""Check the bundled demo and edge cases."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def invoke(*arguments, success=True):
    result = subprocess.run(
        [sys.executable, "-X", "utf8", "app.py", *arguments, "--json"], cwd=ROOT,
        text=True, encoding="utf-8", capture_output=True, timeout=30,
    )
    if success:
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)
    assert result.returncode == 2 and "error:" in result.stderr.lower(), result


def rejects(payload):
    with TemporaryDirectory() as directory:
        path = Path(directory) / "invalid.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        invoke(str(path), success=False)


report = invoke("sample.json")

assert report["rates"] == ["24", "30000/1001"]
assert report["total_frames"] == 48
main = report["tracks"]["Main pose"]
assert [(span["pose"], span["start"], span["end_exclusive"], span["frames"]) for span in main] == [
    (None, 1, 5, 4), ("Ready", 5, 13, 8), ("Turn", 13, 25, 12), ("Coast", 25, 49, 24)]
assert main[-1]["seconds"] == {"24": 1.0, "30000/1001": 0.8008}
assert report["tracks"]["Fin pose"][1]["frames"] == 12
from app import analyze

empty = analyze({"start_frame": -3, "end_frame": 0, "rates": [30, "60/2"], "tracks": {"Blank": []}})
assert empty["rates"] == ["30"] and empty["tracks"]["Blank"][0]["frames"] == 3
base = {"start_frame": 0, "end_frame": 2, "rates": [24], "tracks": {"A": []}}
rejects({**base, "rates": ["1e1000000"]})
rejects({**base, "tracks": {"A": [{"frame": 2, "pose": "Out"}]}})
rejects({**base, "tracks": {"A": [{"frame": 1, "pose": "One"}, {"frame": 1, "pose": "Two"}]}})

print("Sample and edge cases passed.")
