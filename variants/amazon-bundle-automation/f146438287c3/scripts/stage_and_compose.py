#!/usr/bin/env python3
"""Stage downloaded Amazon images and invoke the workspace bundle composer."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


ASIN_RE = re.compile(r"^[A-Z0-9]{10}$")
SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
PACKAGE_FAMILIES = {"ordinary_plastic_box", "blue_yellow_box"}
PCS_RE = re.compile(r"(?<!\d)(\d{1,4})\s*pcs\b", re.IGNORECASE)
TOOL_NAME_MARKERS = ("工具", "电缆剪", "压线钳", "压接钳", "剥线钳", "剪线钳", "crimper", "cutter", "tool")


def infer_packaging_from_internal_name(internal_name: str) -> tuple[str, float] | None:
    """Infer the maintained box family and size from the Feishu product name."""
    name = internal_name.strip()
    if not name:
        return None
    if "蓝黄" in name:
        return "blue_yellow_box", 1.0
    if "盒装" not in name:
        return None
    match = PCS_RE.search(name)
    if not match:
        raise ValueError(
            f"Boxed internal_name must contain a PCS count for scale inference: {name!r}"
        )
    count = int(match.group(1))
    if count <= 120:
        visual_size = 0.8
    elif count <= 400:
        visual_size = 1.0
    else:
        visual_size = 1.12
    return "ordinary_plastic_box", visual_size


def find_project_root(start: Path) -> Path:
    for candidate in [start, *start.parents]:
        if (candidate / "compose_bundle.py").is_file():
            return candidate
    raise RuntimeError("Could not find compose_bundle.py; pass --project-root")


def load_manifest(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Manifest must be a JSON object")
    products = data.get("products")
    if not isinstance(products, list) or not 2 <= len(products) <= 5:
        raise ValueError("Manifest products must contain 2-5 items")
    seen: set[str] = set()
    for index, product in enumerate(products, 1):
        if not isinstance(product, dict):
            raise ValueError(f"Product {index} must be an object")
        asin = str(product.get("asin", "")).upper()
        if not ASIN_RE.fullmatch(asin):
            raise ValueError(f"Product {index} has invalid ASIN: {asin!r}")
        if asin in seen:
            raise ValueError(f"Duplicate ASIN: {asin}")
        seen.add(asin)
        image_path = Path(str(product.get("image_path", "")))
        if not image_path.is_absolute():
            image_path = (path.parent / image_path).resolve()
        if not image_path.is_file() or image_path.suffix.lower() not in SUPPORTED_EXTS:
            raise ValueError(f"Product {asin} image is missing or unsupported: {image_path}")
        scale = float(product.get("scale", 1.0))
        if not 0.2 <= scale <= 1.0:
            raise ValueError(f"Product {asin} scale must be between 0.2 and 1.0")
        product["asin"] = asin
        product["_resolved_image"] = str(image_path)
        product["scale"] = scale
        internal_name = str(product.get("internal_name", "")).strip()
        package_family = str(product.get("package_family", "")).strip()
        if package_family and package_family not in PACKAGE_FAMILIES:
            raise ValueError(
                f"Product {asin} has unsupported package_family: {package_family!r}"
            )
        visual_size = product.get("visual_size")
        if visual_size is not None:
            visual_size = float(visual_size)
            if not 0.5 <= visual_size <= 1.5:
                raise ValueError(f"Product {asin} visual_size must be between 0.5 and 1.5")
        inferred = infer_packaging_from_internal_name(internal_name)
        if inferred:
            inferred_family, inferred_size = inferred
            if package_family and package_family != inferred_family:
                raise ValueError(
                    f"Product {asin} package_family conflicts with Feishu internal_name: "
                    f"{package_family!r} != {inferred_family!r}"
                )
            if visual_size is not None and abs(visual_size - inferred_size) > 0.001:
                raise ValueError(
                    f"Product {asin} visual_size conflicts with Feishu internal_name: "
                    f"{visual_size:g} != {inferred_size:g}"
                )
            package_family = inferred_family
            visual_size = inferred_size
        product["internal_name"] = internal_name
        product["package_family"] = package_family
        product["visual_size"] = visual_size
    return data


def pair_size_weights(products: list[dict[str, Any]]) -> tuple[float, float] | None:
    """Return package-aware size weights only for a known matching box family."""
    if len(products) != 2:
        return None
    family1 = products[0].get("package_family")
    family2 = products[1].get("package_family")
    if not family1 or family1 != family2:
        return None
    sizes = [product.get("visual_size") for product in products]
    if any(size is None for size in sizes):
        return None
    return float(sizes[0]), float(sizes[1])


def item_visual_sizes(products: list[dict[str, Any]]) -> tuple[float, float] | None:
    """Pass box coefficients except for the fixed terminal-box + tool composition."""
    if is_box_tool_pair(products):
        return None
    if len(products) != 2 or not any(product.get("visual_size") is not None for product in products):
        return None
    return tuple(float(product.get("visual_size") or 1.0) for product in products)


def is_box_tool_pair(products: list[dict[str, Any]]) -> bool:
    """Detect the ordinary terminal-box + tool fixed composition invariant."""
    if len(products) != 2:
        return False
    box_indexes = [
        index for index, product in enumerate(products)
        if product.get("package_family") == "ordinary_plastic_box"
    ]
    if len(box_indexes) != 1:
        return False
    other = products[1 - box_indexes[0]]
    name = str(other.get("internal_name", "")).casefold()
    return any(marker.casefold() in name for marker in TOOL_NAME_MARKERS)


def is_blue_yellow_tool_pair(products: list[dict[str, Any]]) -> bool:
    """Blue-yellow terminal box + tool kits use a clean left-right layout."""
    if len(products) != 2:
        return False
    box_indexes = [
        index for index, product in enumerate(products)
        if product.get("package_family") == "blue_yellow_box"
    ]
    if len(box_indexes) != 1:
        return False
    other = products[1 - box_indexes[0]]
    name = str(other.get("internal_name", "")).casefold()
    return any(marker.casefold() in name for marker in TOOL_NAME_MARKERS)


def stage_products(products: list[dict[str, Any]], input_dir: Path) -> None:
    input_dir.mkdir(parents=True, exist_ok=True)
    for old in input_dir.iterdir():
        if old.is_file():
            old.unlink()
    for index, product in enumerate(products, 1):
        source = Path(product["_resolved_image"])
        scale = product["scale"]
        scale_suffix = "" if abs(scale - 1.0) < 0.001 else f"_s{round(scale * 100)}"
        target = input_dir / f"1.{index}{scale_suffix}{source.suffix.lower()}"
        shutil.copy2(source, target)


def main() -> None:
    parser = argparse.ArgumentParser(description="Stage a bundle manifest and run compose_bundle.py")
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--project-root")
    parser.add_argument("--work-dir")
    parser.add_argument("--output")
    parser.add_argument("--threshold", type=int, default=245)
    parser.add_argument("--occupancy", type=float, default=0.88)
    parser.add_argument("--layout", choices=["auto", "side_by_side", "stacked"], default="auto")
    parser.add_argument("--overlap", choices=["auto", "none", "light", "medium"], default="auto")
    parser.add_argument("--no-shadow", action="store_true")
    args = parser.parse_args()

    manifest_path = Path(args.manifest).resolve()
    manifest = load_manifest(manifest_path)
    box_tool_pair = is_box_tool_pair(manifest["products"])
    blue_yellow_tool_pair = is_blue_yellow_tool_pair(manifest["products"])
    if box_tool_pair:
        if args.layout != "auto" or args.overlap != "auto":
            raise ValueError(
                "Box + tool bundles must use --layout auto and --overlap auto "
                "so the box stays upper/back and the tool stays lower/front"
            )
        for product in manifest["products"]:
            product["scale"] = 1.0
    project_root = Path(args.project_root).resolve() if args.project_root else find_project_root(Path(__file__).resolve())
    composer = project_root / "compose_bundle.py"
    record_id = str(manifest.get("record_id") or manifest_path.parent.name or "bundle")
    safe_id = re.sub(r"[^A-Za-z0-9_.-]+", "_", record_id)
    work_dir = Path(args.work_dir).resolve() if args.work_dir else manifest_path.parent / "composer-work"
    input_dir = work_dir / "input"
    output_dir = work_dir / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    staged_products = manifest["products"]
    if blue_yellow_tool_pair:
        staged_products = sorted(
            staged_products,
            key=lambda product: product.get("package_family") != "blue_yellow_box",
        )
    stage_products(staged_products, input_dir)

    effective_layout = "side_by_side" if blue_yellow_tool_pair else args.layout
    effective_overlap = "none" if blue_yellow_tool_pair else args.overlap

    command = [
        sys.executable, str(composer),
        "--input", str(input_dir),
        "--output", str(output_dir),
        "--threshold", str(args.threshold),
        "--occupancy", str(args.occupancy),
        "--layout", effective_layout,
        "--overlap", effective_overlap,
    ]
    if box_tool_pair:
        box_index = next(
            index for index, product in enumerate(manifest["products"], 1)
            if product.get("package_family") in {"ordinary_plastic_box", "blue_yellow_box"}
        )
        command.extend(["--box-tool-box-index", str(box_index)])
    size_weights = pair_size_weights(manifest["products"])
    if size_weights:
        command.extend([
            "--pair-size-weights",
            f"{size_weights[0]:g},{size_weights[1]:g}",
        ])
    visual_sizes = item_visual_sizes(manifest["products"])
    if visual_sizes:
        command.extend([
            "--item-visual-sizes",
            f"{visual_sizes[0]:g},{visual_sizes[1]:g}",
        ])
    if args.no_shadow:
        command.append("--no-shadow")
    print(json.dumps({"command": command}, ensure_ascii=False, indent=2))
    subprocess.run(command, cwd=project_root, check=True)

    generated = output_dir / "1.jpg"
    if not generated.is_file():
        raise RuntimeError(f"Composer did not create expected output: {generated}")
    final_path = Path(args.output).resolve() if args.output else manifest_path.parent / f"{safe_id}-bundle.jpg"
    final_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(generated, final_path)
    print(json.dumps({
        "record_id": record_id,
        "output": str(final_path),
        "products": [p["asin"] for p in manifest["products"]],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
