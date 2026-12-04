"""Build and review animation clips offline from art, video, and explicit anchors."""

import argparse
from fractions import Fraction
from pathlib import Path

from ai_matte import ai_masks
from motion_io import extract, load_source
from sprites import prepare, validate
from tracking import guides, track


def color(value):
    value = value.removeprefix("#")
    if len(value) != 6:
        raise argparse.ArgumentTypeError("Expected an RGB hex color, e.g. 28ad67")
    try:
        return tuple(bytes.fromhex(value))
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Expected an RGB hex color, e.g. 28ad67") from exc


def frame_rate(value):
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as exc:
        raise argparse.ArgumentTypeError("Expected an FPS such as 12 or 24000/1001") from exc


def parser_for_tools():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    convert = commands.add_parser("extract", help="Decode video or copy still frames, preserving source time")
    convert.add_argument("input", type=Path)
    convert.add_argument("out", type=Path)
    convert.add_argument("--fps", type=frame_rate)
    convert.add_argument("--crop", type=int, nargs=4, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"))
    edit = commands.add_parser("annotate", help="Click to author or edit source-space point keys")
    edit.add_argument("source", type=Path)
    edit.add_argument("anchors", type=Path)
    tracker = commands.add_parser("track", help="Interpolate or track point keys with optical flow")
    tracker.add_argument("source", type=Path)
    tracker.add_argument("anchors", type=Path)
    tracker.add_argument("out", type=Path)
    guide = commands.add_parser("guides", help="Render joint guide maps and export editable angles")
    guide.add_argument("source", type=Path)
    guide.add_argument("tracks", type=Path)
    guide.add_argument("out", type=Path)
    guide.add_argument("--root")
    guide.add_argument("--rest", type=int, default=0)
    guide.add_argument("--overlay", action="store_true")
    matte = commands.add_parser("ai-matte", help="Generate reviewable masks with a local ONNX model")
    matte.add_argument("source", type=Path)
    matte.add_argument("model", type=Path)
    matte.add_argument("out", type=Path)
    matte.add_argument("--size", type=int, default=512)
    matte.add_argument("--output-index", type=int, default=-1)
    matte.add_argument("--normalization", choices=("imagenet", "unit"), default="imagenet",
                       help="ImageNet normalization or RGB 0–1 with black padding")
    matte.add_argument("--probabilities", action="store_true", help="Output tensor already has a sigmoid")
    clip = commands.add_parser("prepare", help="Register frames, pack atlases and write clip metadata")
    clip.add_argument("source", type=Path)
    clip.add_argument("out", type=Path)
    clip.add_argument("--name", required=True)
    clip.add_argument("--direction", required=True)
    clip.add_argument("--loop", action="store_true")
    clip.add_argument("--size", required=True, type=int, nargs=2, metavar=("WIDTH", "HEIGHT"))
    clip.add_argument("--pivot", required=True, type=float, nargs=2, metavar=("X", "Y"))
    root = clip.add_mutually_exclusive_group(required=True)
    root.add_argument("--anchor", type=float, nargs=2, metavar=("X", "Y"))
    root.add_argument("--tracks", type=Path)
    clip.add_argument("--ground", default="ground")
    clip.add_argument("--scale", type=float, default=1.0)
    clip.add_argument("--masks", type=Path)
    background = clip.add_mutually_exclusive_group()
    background.add_argument("--key", type=color)
    background.add_argument("--plate", type=Path)
    clip.add_argument("--threshold", type=float, nargs=2, default=(7, 46), metavar=("TRANSPARENT", "OPAQUE"))
    clip.add_argument("--known-background", action="store_true", help="Recover straight RGB when using masks plus a known key or plate")
    clip.add_argument("--refine-key", type=int, default=0, metavar="PIXELS",
                      help="Narrow the rough matte against the known background")
    clip.add_argument("--hole", type=int, nargs=2, action="append", metavar=("X", "Y"),
                      help="Include a closed background hole in --refine-key, in source pixels")
    clip.add_argument("--padding", type=int, default=8)
    clip.add_argument("--max-atlas", type=int, default=2048)
    clip.add_argument("--events", type=Path)
    clip.add_argument("--review", action="store_true", help="Also save registered transparent frames and an animated WebP")
    check = commands.add_parser("validate", help="Check a clip and its actual PNG atlases")
    check.add_argument("clip", type=Path)
    return parser


def main():
    parser = parser_for_tools()
    args = parser.parse_args()
    try:
        if args.command == "extract":
            out = extract(args.input, args.out, fps=args.fps, crop=args.crop)
        elif args.command == "validate":
            clip = validate(args.clip)
            print(f"Valid: {len(clip['frames'])} frames, {len(clip['atlases'])} atlas pages, {clip['durationMs']:.3f} ms")
            return
        else:
            source = load_source(args.source)
            if args.command == "annotate":
                from annotate import annotate
                annotate(source, args.anchors)
                return
            if args.command == "track":
                out = track(source, args.anchors, args.out)
            elif args.command == "guides":
                out = guides(source, args.tracks, args.out, root=args.root, rest=args.rest, overlay=args.overlay)
            elif args.command == "ai-matte":
                out = ai_masks(source, args.model, args.out, size=args.size,
                              probabilities=args.probabilities, output_index=args.output_index,
                              normalization=args.normalization)
            else:
                out = prepare(source, args)
        print(out)
    except (ValueError, KeyError, TypeError, OSError, ImportError) as exc:
        parser.exit(2, f"{args.command}: {exc}\n")


if __name__ == "__main__":
    main()
