"""Summarize keyframe holds over a frame interval."""

from decimal import Decimal, InvalidOperation
from fractions import Fraction


def frame(value, name):
    if type(value) is not int or not -10_000_000 <= value <= 10_000_000:
        raise ValueError(f"{name} must be an integer from -10000000 to 10000000")
    return value


def rate(value):
    if type(value) not in (str, int, float, Decimal) or len(str(value)) > 30:
        raise ValueError("rates must be positive frame rates, such as 24 or 30000/1001")
    try:
        if isinstance(value, str) and "/" in value:
            out = Fraction(value)
        else:
            number = Decimal(str(value))
            if not number.is_finite() or not Decimal(".01") <= number <= 1000:
                raise ValueError
            out = Fraction(number)
    except (InvalidOperation, ValueError, ZeroDivisionError):
        raise ValueError(f"invalid frame rate {value}") from None
    if not Fraction(1, 100) <= out <= 1000:
        raise ValueError("frame rates must be from 0.01 to 1000 fps")
    return out


def analyze(document):
    if not isinstance(document, dict):
        raise ValueError("use an object with start_frame, end_frame, rates and tracks")
    start = frame(document.get("start_frame"), "start_frame")
    end = frame(document.get("end_frame"), "end_frame")
    if end <= start:
        raise ValueError("end_frame must be greater than start_frame")
    supplied = document.get("rates")
    if not isinstance(supplied, list) or not supplied:
        raise ValueError("provide a nonempty rates array")
    rates = list(dict.fromkeys(rate(value) for value in supplied))
    tracks = document.get("tracks")
    if not isinstance(tracks, dict) or not tracks:
        raise ValueError("provide at least one named track")

    def length(first, stop, pose):
        frames = stop - first
        return {"pose": pose, "start": first, "end_exclusive": stop, "frames": frames,
                "seconds": {str(fps): round(float(frames / fps), 6) for fps in rates}}

    timeline = {}
    for name, keys in tracks.items():
        if not isinstance(name, str) or not name.strip() or not isinstance(keys, list):
            raise ValueError("each named track must contain an array of keyframes")
        points = {}
        for key in keys:
            if not isinstance(key, dict):
                raise ValueError(f"{name} keyframes must be objects")
            point = frame(key.get("frame"), f"{name} keyframe")
            if not start <= point < end or point in points:
                raise ValueError(f"{name} frame {point} must be unique and within the timeline")
            pose = key.get("pose")
            if not isinstance(pose, str) or not pose.strip():
                raise ValueError(f"{name} frame {point} requires a pose name")
            points[point] = pose.strip()
        first = min(points, default=end)
        spans = [length(start, first, None)] if first > start else []
        boundaries = sorted(points) + [end]
        spans.extend(length(left, right, points[left]) for left, right in zip(boundaries, boundaries[1:]))
        timeline[name] = spans
    return {
        "start_frame": start,
        "end_exclusive": end,
        "total_frames": end - start,
        "rates": [str(value) for value in rates],
        "tracks": timeline,
    }


def show(result):
    rates = result["rates"]
    lines = [f"Timeline: {result['start_frame']} to {result['end_exclusive'] - 1} "
             f"({result['total_frames']} frames, inclusive)", ""]
    for track, spans in result["tracks"].items():
        lines.append(track)
        for span in spans:
            duration = "  ".join(f"{span['seconds'][fps]:.3f}s @ {fps}" for fps in rates)
            label = span["pose"] or "(unkeyed)"
            lines.append(f"  {span['start']:>4}–{span['end_exclusive'] - 1:<4} "
                         f"{label:<13} {span['frames']:>3}f  {duration}")
        lines.append("")
    return "\n".join(lines).rstrip()


def cli():
    import argparse
    from decimal import DecimalException
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="path to a JSON input file")
    parser.add_argument("--json", action="store_true", help="write the report as JSON")
    args = parser.parse_args()

    def unique_object(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError(f"duplicate JSON key {key}")
            out[key] = value
        return out

    def invalid_number(token):
        raise ValueError(f"invalid JSON number {token}")

    try:
        data = json.loads(args.input.read_text(encoding="utf-8"), parse_float=Decimal,
                          parse_constant=invalid_number, object_pairs_hook=unique_object)
        result = analyze(data)
    except (OSError, ValueError, DecimalException, OverflowError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, allow_nan=False) if args.json else show(result))


if __name__ == "__main__":
    cli()
