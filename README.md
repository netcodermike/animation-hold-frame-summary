# Animation Hold Frame Summary

Calculate holds and timing at chosen frame rates from synthetic keyframe maps, including trailing holds.

![Terminal capture of the synthetic sample](docs/demo.webp)

## Run

Use Python 3.11 or later. From the project directory, run the sample and its checks.

```sh
python app.py sample.json
python check.py
```

Add the `--json` option for structured output.

## Input and interpretation

Provide a first frame, an exclusive ending frame, a list of rates, and an object of named tracks. A keyframe uses a frame number and a pose name. Keys are sorted within a track. A pose holds until the next keyframe or the end of the timeline. A track's first key can be later than the start, in which case the initial interval appears as unkeyed.

Use an exact rate such as 30000/1001 to avoid replacing it with the short decimal 29.97. The JSON report gives frame counts and durations rounded to six decimal places. On screen, first and last frame numbers shown for a hold are inclusive.
