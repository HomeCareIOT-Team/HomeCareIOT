"""Export this project's YOLO pose weights to an NCNN folder for Raspberry Pi."""

from __future__ import annotations

import argparse
from pathlib import Path

from ultralytics import YOLO


ROOT = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--weights",
        type=Path,
        default=ROOT / "routine_notebooks" / "yolo11n-pose.pt",
        help="Source Ultralytics pose weights",
    )
    parser.add_argument("--imgsz", type=int, default=512, help="Export inference size")
    args = parser.parse_args()
    weights = args.weights if args.weights.is_absolute() else ROOT / args.weights
    if not weights.is_file():
        raise FileNotFoundError(f"YOLO pose weights not found: {weights}")

    exported = YOLO(str(weights)).export(format="ncnn", imgsz=args.imgsz)
    candidates: list[Path] = [weights.with_name(f"{weights.stem}_ncnn_model")]
    if isinstance(exported, (str, Path)):
        exported_path = Path(exported)
        if not exported_path.is_absolute():
            exported_path = (Path.cwd() / exported_path).resolve()
        candidates.insert(0, exported_path)
    exported_path = next(
        (
            candidate for candidate in candidates
            if candidate.is_dir()
            and list(candidate.glob("*.param"))
            and list(candidate.glob("*.bin"))
        ),
        None,
    )
    if exported_path is None:
        raise RuntimeError(
            "NCNN export did not produce a directory containing both .param and .bin files."
        )
    print(f"NCNN model exported successfully: {exported_path}")
    print("Copy this entire directory to the same relative path on the Raspberry Pi:")
    print(f"  routine_notebooks/{exported_path.name}/")
    print("Then start the camera with: python3 run_pi_camera.py")


if __name__ == "__main__":
    main()
