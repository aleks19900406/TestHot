#!/usr/bin/env python3

from __future__ import annotations

import argparse
import os
from typing import List, Optional, Sequence, Tuple

import cv2
import numpy as np


SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def ensure_uint8_bgr(img: np.ndarray, name: str = "image") -> np.ndarray:
    """
    Normalize input image into uint8 BGR format.

    Accepts:
    - grayscale: H x W
    - BGR: H x W x 3
    - BGRA: H x W x 4
    - float or integer arrays

    Returns:
    - uint8 BGR image with shape H x W x 3
    """
    if not isinstance(img, np.ndarray):
        raise TypeError(f"{name} must be a numpy.ndarray, got {type(img).__name__}")

    if img.ndim not in (2, 3):
        raise ValueError(
            f"{name} must have shape HxW, HxWx3, or HxWx4; got shape {img.shape}"
        )

    if img.size == 0:
        raise ValueError(f"{name} is empty")

    if img.dtype != np.uint8:
        if np.issubdtype(img.dtype, np.floating):
            max_val = float(np.nanmax(img))
            min_val = float(np.nanmin(img))
            if min_val >= 0.0 and max_val <= 1.0:
                img = (img * 255.0).round()
            img = np.clip(img, 0, 255).astype(np.uint8)
        elif np.issubdtype(img.dtype, np.integer):
            img = np.clip(img, 0, 255).astype(np.uint8)
        else:
            raise TypeError(f"{name} has unsupported dtype: {img.dtype}")

    if img.ndim == 2:
        return cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)

    channels = img.shape[2]
    if channels == 3:
        return img
    if channels == 4:
        return cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)

    raise ValueError(
        f"{name} must have 1, 3, or 4 channels; got shape {img.shape}"
    )


def load_image(path: str) -> np.ndarray:
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if img is None:
        raise FileNotFoundError(f"Could not read image: {path}")
    return ensure_uint8_bgr(img, name=path)


def get_image_paths_from_dir(directory: str) -> List[str]:
    if not os.path.isdir(directory):
        raise ValueError(f"Not a directory: {directory}")

    paths: List[str] = []
    for name in sorted(os.listdir(directory)):
        full_path = os.path.join(directory, name)
        if not os.path.isfile(full_path):
            continue

        ext = os.path.splitext(name)[1].lower()
        if ext in SUPPORTED_EXTS:
            paths.append(full_path)

    if not paths:
        raise ValueError(f"No supported image files found in directory: {directory}")

    return paths


def to_gray(img: np.ndarray) -> np.ndarray:
    if img.ndim == 2:
        return img
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def edge_map(gray: np.ndarray) -> np.ndarray:
    """
    Return normalized edge magnitude map as float32 in [0, 1].
    """
    gray = gray.astype(np.uint8, copy=False)

    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    mag = cv2.magnitude(gx, gy)

    max_mag = float(mag.max())
    if max_mag > 0.0:
        mag /= max_mag
    return mag


def safe_center_crop(
    img: np.ndarray,
    left_frac: float = 0.08,
    right_frac: float = 0.08,
) -> np.ndarray:
    h, w = img.shape[:2]
    x0 = int(round(w * left_frac))
    x1 = int(round(w * (1.0 - right_frac)))

    x0 = max(0, min(x0, w))
    x1 = max(0, min(x1, w))

    if x1 <= x0:
        return img
    return img[:, x0:x1]


def normalized_score(a: np.ndarray, b: np.ndarray) -> float:
    """
    Correlation-like similarity score.
    Higher is better.
    """
    if a.shape != b.shape:
        raise ValueError(f"normalized_score requires same shapes, got {a.shape} vs {b.shape}")

    a = a.astype(np.float32, copy=False).ravel()
    b = b.astype(np.float32, copy=False).ravel()

    a_mean = float(a.mean())
    b_mean = float(b.mean())
    a_std = float(a.std())
    b_std = float(b.std())

    if a_std < 1e-6 or b_std < 1e-6:
        return -1.0

    return float(np.mean(((a - a_mean) / a_std) * ((b - b_mean) / b_std)))


def find_best_overlap(
    top_img: np.ndarray,
    bottom_img: np.ndarray,
    min_overlap: Optional[int] = None,
    max_overlap: Optional[int] = None,
) -> Tuple[Optional[int], float]:
    """
    Find how much of bottom_img's top overlaps top_img's bottom.
    Returns:
        (overlap_height, confidence_score)
    """
    if top_img.shape[1] != bottom_img.shape[1]:
        raise ValueError(
            f"Images must have same width, got {top_img.shape[1]} and {bottom_img.shape[1]}"
        )

    top_crop = safe_center_crop(top_img)
    bottom_crop = safe_center_crop(bottom_img)

    top_gray = to_gray(top_crop)
    bottom_gray = to_gray(bottom_crop)

    top_edges = edge_map(top_gray)
    bottom_edges = edge_map(bottom_gray)

    h1 = top_edges.shape[0]
    h2 = bottom_edges.shape[0]
    limit = min(h1, h2)

    if limit < 2:
        return None, -1.0

    if min_overlap is None:
        min_overlap = max(40, int(limit * 0.12))
    if max_overlap is None:
        max_overlap = int(limit * 0.92)

    min_overlap = max(1, min(min_overlap, limit))
    max_overlap = max(1, min(max_overlap, limit))

    if min_overlap > max_overlap:
        min_overlap = max_overlap

    best_k: Optional[int] = None
    best_score = -999.0

    for k in range(min_overlap, max_overlap + 1):
        a = top_edges[h1 - k:h1, :]
        b = bottom_edges[0:k, :]

        score = normalized_score(a, b)

        # Slight preference for larger overlaps when scores are nearly identical.
        score += 0.0002 * k

        if score > best_score:
            best_score = score
            best_k = k

    return best_k, best_score


def choose_seam_in_overlap(img_a: np.ndarray, img_b: np.ndarray, overlap: int) -> int:
    """
    Choose a seam row inside the overlap where cutting is least noticeable.

    Returns seam index relative to overlap:
      rows [0:seam] come from img_a
      rows [seam:overlap] come from img_b
    """
    if overlap <= 0:
        return 0

    h, _ = img_a.shape[:2]

    a_overlap = img_a[h - overlap:h, :]
    b_overlap = img_b[:overlap, :]

    a_gray = to_gray(a_overlap)
    b_gray = to_gray(b_overlap)

    a_edges = edge_map(a_gray)
    b_edges = edge_map(b_gray)

    diff = np.abs(a_gray.astype(np.float32) - b_gray.astype(np.float32)) / 255.0
    edge_strength = (a_edges + b_edges) * 0.5

    row_cost = diff.mean(axis=1) * 1.3 + edge_strength.mean(axis=1) * 0.7

    lo = max(5, int(overlap * 0.15))
    hi = min(overlap - 5, int(overlap * 0.85))

    if hi <= lo:
        return overlap // 2

    seam = lo + int(np.argmin(row_cost[lo:hi]))
    return seam


def alpha_blend_rows(a: np.ndarray, b: np.ndarray, blend_rows: int) -> np.ndarray:
    """
    Blend two equally-sized vertical strips row by row.
    """
    if a.shape != b.shape:
        raise ValueError(f"Blend inputs must have same shape, got {a.shape} vs {b.shape}")

    if blend_rows <= 0:
        return b.copy()

    h = a.shape[0]
    blend_rows = min(blend_rows, h)

    out = np.empty_like(a)
    for i in range(h):
        alpha = i / max(1, blend_rows - 1)
        alpha = min(max(alpha, 0.0), 1.0)
        out[i] = (
            a[i].astype(np.float32) * (1.0 - alpha) +
            b[i].astype(np.float32) * alpha
        ).astype(np.uint8)

    return out



def images_are_duplicates(
    img_a: np.ndarray,
    img_b: np.ndarray,
    similarity_threshold: float = 0.85,
    per_pixel_threshold: float = 6.0,
) -> tuple[bool, float]:
    """
    Return (is_duplicate, similarity).

    similarity ∈ [0, 1]
    Images are considered duplicates if similarity >= similarity_threshold.

    per_pixel_threshold:
        Allowed mean RGB difference per pixel before counting it as different.
    """
    img_a = ensure_uint8_bgr(img_a, "img_a")
    img_b = ensure_uint8_bgr(img_b, "img_b")

    if img_a.shape != img_b.shape:
        return False, 0.0

    img_a = img_a.astype(np.int16)
    img_b = img_b.astype(np.int16)

    diff = np.abs(img_a - img_b)

    # povprečna razlika po RGB
    per_pixel_diff = diff.mean(axis=2)

    # piksel štejemo kot "različen" šele, ko povprečna razlika preseže prag
    diff_ratio = (per_pixel_diff > per_pixel_threshold).mean()

    similarity = 1.0 - diff_ratio

    return similarity >= similarity_threshold, similarity




def remove_consecutive_duplicate_images(
    images: Sequence[np.ndarray],
    similarity_threshold: float = 0.85,  # 0.85 = 85% podobnost
) -> List[np.ndarray]:
    """
    Remove consecutive duplicate images while preserving order.

    Two images are considered duplicates if their similarity
    is >= similarity_threshold (default: 85%).

    Examples:
        [A, B, C, C, C] -> [A, B, C]
        [A, B, B, C]    -> [A, B, C]
    """
    if not images:
        return []

    prepared = [
        ensure_uint8_bgr(img, name=f"images[{i}]")
        for i, img in enumerate(images)
    ]

    unique_images = [prepared[0]]

    for i, img in enumerate(prepared[1:], start=1):
        is_duplicate, similarity = images_are_duplicates(
            unique_images[-1],
            img,
            similarity_threshold=similarity_threshold,
        )

        #print(
        #    f"Primerjava slik [{i-1}] in [{i}]: "
        #    f"podobnost = {similarity * 100:.2f}%"
        #)

        if is_duplicate:
            continue

        unique_images.append(img)

    return unique_images


def stitch_pair(
    img_a: np.ndarray,
    img_b: np.ndarray,
    min_confidence: float = 0.38,
) -> np.ndarray:
    """
    Stitch two images vertically.
    If overlap confidence is low, stack them directly.
    """
    img_a = ensure_uint8_bgr(img_a, "img_a")
    img_b = ensure_uint8_bgr(img_b, "img_b")

    if img_a.shape[1] != img_b.shape[1]:
        raise ValueError(
            f"Images must have same width, got {img_a.shape[1]} and {img_b.shape[1]}"
        )

    overlap, score = find_best_overlap(img_a, img_b)

    if overlap is None or score < min_confidence:
        return np.vstack([img_a, img_b])

    seam = choose_seam_in_overlap(img_a, img_b, overlap)

    h1, _ = img_a.shape[:2]
    top_part = img_a[:h1 - overlap, :]
    overlap_a = img_a[h1 - overlap:h1, :]
    overlap_b = img_b[:overlap, :]
    bottom_part = img_b[overlap:, :]

    blend = 8
    if seam >= blend and (overlap - seam) >= blend:
        pre = overlap_a[seam - blend:seam, :]
        post = overlap_b[seam:seam + blend, :]
        blended = alpha_blend_rows(pre, post, blend)

        merged_overlap = np.vstack([
            overlap_a[:seam - blend, :],
            blended,
            overlap_b[seam + blend:, :],
        ])
    else:
        merged_overlap = np.vstack([
            overlap_a[:seam, :],
            overlap_b[seam:, :],
        ])

    return np.vstack([top_part, merged_overlap, bottom_part])


def stitch_image_arrays(
    images: Sequence[np.ndarray],
    min_confidence: float = 0.38,
    deduplicate_consecutive: bool = True,
    duplicate_similarity_threshold: float = 0.85,
) -> np.ndarray:
    """
    Stitch a sequence of images already loaded as numpy arrays.

    If deduplicate_consecutive=True, consecutive images with similarity
    >= duplicate_similarity_threshold are removed before stitching.
    """
    if not images:
        raise ValueError("No input images provided.")

    prepared = [
        ensure_uint8_bgr(img, name=f"images[{i}]")
        for i, img in enumerate(images)
    ]

    if deduplicate_consecutive:
        prepared = remove_consecutive_duplicate_images(
            prepared,
            similarity_threshold=duplicate_similarity_threshold,
        )

    if not prepared:
        raise ValueError("No usable images remain after duplicate removal.")

    widths = {img.shape[1] for img in prepared}
    if len(widths) != 1:
        raise ValueError(
            f"All input images must have the same width. Got widths: {sorted(widths)}"
        )

    result = prepared[0]
    for img in prepared[1:]:
        result = stitch_pair(result, img, min_confidence=min_confidence)

    return result


def stitch_images_from_paths(
    paths: Sequence[str],
    min_confidence: float = 0.38,
    deduplicate_consecutive: bool = True,
    duplicate_similarity_threshold: float = 0.85,
) -> np.ndarray:
    """
    Path-based wrapper for stitch_image_arrays.
    """
    if not paths:
        raise ValueError("No input image paths provided.")

    images = [load_image(p) for p in paths]

    return stitch_image_arrays(
        images,
        min_confidence=min_confidence,
        deduplicate_consecutive=deduplicate_consecutive,
        duplicate_similarity_threshold=duplicate_similarity_threshold,
    )



def save_image(path: str, image: np.ndarray, jpeg_quality: int = 95) -> None:
    out_ext = os.path.splitext(path)[1].lower()

    if out_ext in {".jpg", ".jpeg"}:
        ok = cv2.imwrite(path, image, [int(cv2.IMWRITE_JPEG_QUALITY), jpeg_quality])
    elif out_ext == ".png":
        ok = cv2.imwrite(path, image, [int(cv2.IMWRITE_PNG_COMPRESSION), 3])
    else:
        raise ValueError("Output must end with .jpg, .jpeg, or .png")

    if not ok:
        raise IOError(f"Failed to write output: {path}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Stitch vertically scrolling screenshots from a directory into one image."
    )
    parser.add_argument("image_dir", help="Path to directory containing input images in order")
    parser.add_argument("-o", "--output", default="stitched.jpg", help="Output file path")
    parser.add_argument("-q", "--quality", type=int, default=95, help="JPEG quality for .jpg output")
    parser.add_argument(
        "--min-confidence",
        type=float,
        default=0.38,
        help="Minimum overlap confidence before falling back to plain stacking",
    )
    parser.add_argument(
        "--no-dedup",
        action="store_true",
        help="Disable consecutive duplicate image removal",
    )
    parser.add_argument(
        "--duplicate-pixel-tolerance",
        type=int,
        default=0,
        help="Per-pixel tolerance for duplicate detection",
    )
    parser.add_argument(
        "--duplicate-max-diff-ratio",
        type=float,
        default=0.0,
        help="Allowed fraction of differing pixels for duplicate detection",
    )
    args = parser.parse_args()

    image_paths = get_image_paths_from_dir(args.image_dir)

    result = stitch_images_from_paths(
        image_paths,
        min_confidence=args.min_confidence,
        deduplicate_consecutive=not args.no_dedup,
        duplicate_pixel_tolerance=args.duplicate_pixel_tolerance,
        duplicate_max_diff_ratio=args.duplicate_max_diff_ratio,
    )

    save_image(args.output, result, jpeg_quality=args.quality)

    print(f"Loaded {len(image_paths)} image(s) from: {args.image_dir}")
    print(f"Saved stitched image: {args.output}")


if __name__ == "__main__":
    main()
