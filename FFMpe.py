from asyncio import create_subprocess_exec
from subprocess import PIPE, CalledProcessError

from Reply import DOWN, FLIP, LEFT, RIGHT, SIDE, UP

POS = {
    (UP, False): "y=0",
    (DOWN, False): "y=ih-oh",
    (UP, True): "x=iw-ow",
    (DOWN, True): "x=0",
}
TURN = {
    (RIGHT, False): "transpose=1",
    (LEFT, False): "transpose=2",
    (RIGHT, True): "transpose=2",
    (LEFT, True): "transpose=1",
}


async def run_ffmpeg(path, ext, *args):
    src = path.with_suffix("")
    path.replace(src)
    out = path.with_suffix(ext)
    proc = await create_subprocess_exec(
        "ffmpeg", "-y", "-i", str(src), *args, str(out), stderr=PIPE
    )
    _, err = await proc.communicate()
    if proc.returncode:
        raise CalledProcessError(
            proc.returncode, "ffmpeg", stderr=err.decode(errors="replace")
        )
    src.unlink()
    return out


def build_transforms(on, side=False):
    flip = FLIP in on
    turns = [
        TURN[t, flip]
        for t in (RIGHT, LEFT)
        if t in on
        for _ in range(3 if side else 1)
    ]
    if side and not turns:
        turns = [TURN[RIGHT, flip]] * 3
    return (["hflip"] if flip else []) + turns


async def convert_to_voice(path):
    return await run_ffmpeg(path, ".ogg", "-vn", "-c:a", "libopus", "-f", "ogg")


async def convert_to_note(path, on=(), mute=False):
    s = r"min(iw\,ih)"
    pos = "".join(f":{POS[t, SIDE in on]}" for t in (UP, DOWN) if t in on)
    parts = [f"crop={s}:{s}{pos}", "scale=640:640", "setsar=1"] + build_transforms(on)
    opts = ("-an",) if mute else ()
    return await run_ffmpeg(
        path,
        ".mp4",
        "-t",
        "60",
        "-vf",
        ",".join(parts),
        *opts,
        "-c:v",
        "libx264",
        "-f",
        "mp4",
    )


async def convert_to_anim(path, on=(), ratio=""):
    vf = build_transforms(on, SIDE in on)
    if ratio == "16:9":
        pos = "".join(f":{POS[t, False]}" for t in (UP, DOWN) if t in on)
        vf = [f"crop=iw:iw*9/16{pos}"] + vf
    elif ratio == "9:16":
        vf = ["crop=ih*9/16:ih"] + vf
    vf_str = ",".join(vf)
    opts = ("-vf", vf_str) if vf_str else ()
    return await run_ffmpeg(
        path, ".mp4", "-an", *opts, "-c:v", "libx264", "-f", "mp4"
    )
