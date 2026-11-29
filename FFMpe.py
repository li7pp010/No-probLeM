import subprocess


def _rotation_filter(rotation: str, triple: bool) -> str | None:
    if rotation == "right":
        return (
            "transpose=1"
            if not triple
            else "transpose=1,transpose=1,transpose=1"
        )
    if rotation == "left":
        return (
            "transpose=2"
            if not triple
            else "transpose=2,transpose=2,transpose=2"
        )
    return None


def to_animation(
    input_path: str,
    output_path: str,
    rotation: str,
    mirror: bool,
    triple: bool,
) -> None:
    filters = []
    rotation_filter = _rotation_filter(rotation, triple)
    if rotation_filter:
        filters.append(rotation_filter)
    if mirror:
        filters.append("hflip")
    filters.append("scale='trunc(iw/2)*2':'trunc(ih/2)*2'")
    cmd = ["ffmpeg", "-y", "-i", input_path, "-an", "-c:v", "libx264"]
    if filters:
        cmd += ["-vf", ",".join(filters)]
    cmd += ["-pix_fmt", "yuv420p", "-f", "mp4", output_path]
    subprocess.run(cmd, check=True, capture_output=True)


def to_video_note(
    input_path: str,
    output_path: str,
    rotation: str,
    mirror: bool,
    triple: bool,
    anchor: str,
    axis: str,
) -> None:
    filters = []
    rotation_filter = _rotation_filter(rotation, triple)
    if rotation_filter:
        filters.append(rotation_filter)
    if mirror:
        filters.append("hflip")
    size = "trunc(min(iw,ih)/2)*2"
    if axis == "horizontal":
        x = (
            "(iw-ow)"
            if anchor == "top"
            else "0" if anchor == "bottom" else "(iw-ow)/2"
        )
        y = "(ih-oh)/2"
    else:
        x = "(iw-ow)/2"
        y = (
            "0"
            if anchor == "top"
            else "ih-oh" if anchor == "bottom" else "(ih-oh)/2"
        )
    filters += [
        f"crop='{size}':'{size}':'{x}':'{y}'",
        "scale=640:640",
        "setsar=1",
    ]
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", input_path, "-t", "60",
            "-vf", ",".join(filters), "-c:v", "libx264",
            "-pix_fmt", "yuv420p", "-f", "mp4", output_path,
        ],
        check=True,
        capture_output=True,
    )


def to_voice(input_path: str, output_path: str) -> None:
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", input_path, "-vn",
            "-c:a", "libopus", "-f", "ogg", output_path,
        ],
        check=True,
        capture_output=True,
    )


def ediT_cUT(
    input_path: str, output_path: str, start: float, end: float
) -> None:
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", input_path,
            "-ss", str(start), "-to", str(end),
            "-c", "copy", output_path,
        ],
        check=True,
        capture_output=True,
    )
