"""Export the frozen article results for the interactive 3D supplement.

The browser never aligns centerlines or recomputes article metrics. This script
loads the validated article sources, expresses every case in a shared phantom
frame, and writes display geometry plus the published acquisition-level values.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd


PACKAGE = Path(__file__).resolve().parents[1]
ARTICLE = PACKAGE.parent
ABLATION = ARTICLE / "ablation_study_20261022"
RESULTS = ABLATION / "corrected_new_weights_ablation_20261027"
ARTICLE_RESULTS = ARTICLE / "article_results_new_weights_no_cuts_20261026"
HISTORICAL_GT = (
    ARTICLE
    / "batch_pipeline_v2_aurora_old_all_formats_fixed_crop_corrected_20260830"
    / "Aurora-Old-FixedCrop"
)
RECOVERY_CSV = (
    ABLATION
    / "legacy_4em_recovered_inputs_20261027"
    / "recovered_inputs_and_validation.csv"
)

for path in (ARTICLE, ABLATION):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import generate_article_section_figures as geometry  # noqa: E402
import recover_legacy_4em_and_validate as recovery  # noqa: E402
import refit_article_statistics_updated_em_20261027 as article_metrics  # noqa: E402


PHANTOMS = ("C1", "C2", "C3", "C4", "U1", "U2")
SYSTEMS = {
    "C1": ("4-EM", "7-EM", "FBG"),
    "C2": ("4-EM", "7-EM", "FBG"),
    "C3": ("4-EM", "7-EM", "FBG"),
    "C4": ("4-EM", "7-EM", "FBG"),
    "U1": ("7-EM", "FBG"),
    "U2": ("7-EM", "FBG"),
}
SOURCE_TO_DISPLAY = {
    "Aurora-4": "4-EM",
    "Aurora-7": "7-EM",
    "Optical fiber": "FBG",
}
DISPLAY_TO_SOURCE = {value: key for key, value in SOURCE_TO_DISPLAY.items()}
FORMAT_BY_PHANTOM = {
    "C1": "2E_30",
    "C2": "1E3_2E3_2D2",
    "C3": "1E-2_1D1_2E1_3D-2",
    "C4": "1E-4_1D2_2E3_2D2",
    "U1": "FMA19667",
    "U2": "VH_M_Urethra",
}
GT_ROOT = Path(r"D:\Aurora_Python\Paths\GT")
CAD_SOURCES = {
    phantom: GT_ROOT / fmt / "1mm" / f"{fmt}_unity.obj"
    if phantom.startswith("C")
    else GT_ROOT / fmt / f"{fmt}_GT_1mm.obj"
    for phantom, fmt in FORMAT_BY_PHANTOM.items()
}
CC_BY_4 = "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)"
THIRD_PARTY_MODIFICATIONS = (
    "Modified by the authors: urethra segment isolated, transformed and exported from Unity as OBJ"
)
# Provenance of the anatomically derived ground-truth models (CC BY 4.0 requires attribution).
CAD_PROVENANCE = {
    "U1": {
        "source": "BodyParts3D, Database Center for Life Science (FMA19667, urethra)",
        "source_url": "https://dbarchive.biosciencedbc.jp/en/bodyparts3d/download.html",
        "source_license": CC_BY_4,
        "attribution": "BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International",
        "modifications": THIRD_PARTY_MODIFICATIONS,
    },
    "U2": {
        "source": "HuBMAP CCF 3D Reference Object Library v1.2 (VH_M_Urethra), derived from the NLM Visible Human Male",
        "source_url": "https://github.com/hubmapconsortium/ccf-releases/tree/main/v1.2/models",
        "source_license": CC_BY_4,
        "attribution": (
            "HuBMAP CCF 3D Reference Object Library (Browne K, Schlehlein H, Herr BW II, Quardokus E, "
            "Bueckle A, Börner K), based on the NLM Visible Human Male, licensed under CC BY 4.0"
        ),
        "modifications": THIRD_PARTY_MODIFICATIONS,
    },
}
AUTHORS_PROVENANCE = {
    "source": "Synthetic phantom designed by the authors",
    "source_url": "",
    "source_license": "See DATA_LICENSE.md",
    "attribution": "",
    "modifications": "",
}
METRIC_COLUMNS = {
    "median_mm": "pred_to_matched_gt_median",
    "rmse_mm": "pred_to_matched_gt_rmse",
    "p95_mm": "pred_to_matched_gt_p95",
    "chamfer_mm": "local_chamfer_mean",
    "hausdorff_mm": "local_hausdorff",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=PACKAGE / "public",
        help="Vite public directory to populate.",
    )
    parser.add_argument(
        "--no-cad",
        action="store_true",
        help="Do not copy the existing OBJ ground-truth models.",
    )
    return parser.parse_args()


def reset_generated_directory(path: Path, root: Path) -> None:
    resolved = path.resolve()
    root_resolved = root.resolve()
    if root_resolved not in resolved.parents:
        raise RuntimeError(f"Refusing to clean outside {root_resolved}: {resolved}")
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def round_array(values: np.ndarray, decimals: int = 6) -> list[list[float]]:
    return np.round(np.asarray(values, dtype=float), decimals).tolist()


def cumulative_lengths(points: np.ndarray) -> np.ndarray:
    if len(points) < 2:
        return np.zeros(len(points), dtype=float)
    return np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]


def orthogonal_fit(
    source: np.ndarray, target: np.ndarray
) -> tuple[np.ndarray, np.ndarray, float]:
    """Fit target = source @ rotation.T + translation, allowing reflection."""
    source_center = source.mean(axis=0)
    target_center = target.mean(axis=0)
    left, _, right_t = np.linalg.svd(
        (source - source_center).T @ (target - target_center)
    )
    row_transform = left @ right_t
    rotation = row_transform.T
    translation = target_center - source_center @ rotation.T
    moved = source @ rotation.T + translation
    rmse = float(np.sqrt(np.mean(np.sum((moved - target) ** 2, axis=1))))
    return rotation, translation, rmse


def metric_payload(row: pd.Series) -> dict[str, float]:
    return {
        destination: float(row[source])
        for destination, source in METRIC_COLUMNS.items()
    }


def load_4em_sensors(
    phantom: str,
    acquisition: int,
    archive: dict[str, np.ndarray],
    metadata: dict,
    pred: np.ndarray,
    recovery_rows: pd.DataFrame,
) -> tuple[np.ndarray, dict[str, float | int]]:
    source = recovery_rows[
        (recovery_rows["phantom"] == phantom)
        & (pd.to_numeric(recovery_rows["old_acquisition"]) == acquisition)
    ]
    if len(source) != 1:
        raise RuntimeError(f"Missing recovered 4-EM input for {phantom} acquisition {acquisition}")

    sensor_positions, _ = recovery.sensor_data(Path(source.iloc[0]["sensor_positions_json"]))
    curve_sensor = archive["curve_sensor_frame"]
    curve_historical = archive["curve_historical_frame"]
    curve_indices = np.argmin(
        np.linalg.norm(curve_sensor[:, None, :] - sensor_positions[None, :, :], axis=2),
        axis=0,
    )
    start = int(round(float(metadata["pred_start_fraction"]) * (len(curve_historical) - 1)))
    end = int(round(float(metadata["pred_end_fraction"]) * (len(curve_historical) - 1)))
    keep = (curve_indices >= start) & (curve_indices <= end)

    rotation, translation, transfer_rmse = orthogonal_fit(
        archive["curve_before_realign"], archive["aligned"]
    )
    all_sensors = curve_historical[curve_indices] @ rotation.T + translation
    inside = all_sensors[keep]

    selected: list[np.ndarray] = []
    if len(inside) >= 2:
        pred_indices = np.argmin(
            np.linalg.norm(pred[:, None, :] - inside[None, :, :], axis=2), axis=0
        )
        used: set[int] = set()
        for target in (len(pred) / 3.0, 2.0 * len(pred) / 3.0):
            candidates = [index for index in range(len(inside)) if index not in used]
            chosen = min(candidates, key=lambda index: abs(pred_indices[index] - target))
            used.add(chosen)
            selected.append(inside[chosen])
        selected.sort(key=lambda point: int(np.argmin(np.linalg.norm(pred - point, axis=1))))
    else:
        selected = [pred[len(pred) // 3], pred[(2 * len(pred)) // 3]]

    sensors = np.vstack([pred[0], selected[0], selected[1], pred[-1]])
    return sensors, {
        "source_sensor_or_virtual_point_count": int(len(all_sensors)),
        "source_points_inside_crop": int(np.count_nonzero(keep)),
        "display_sensor_count": int(len(sensors)),
        "frame_transfer_rmse_mm": transfer_rmse,
    }


def load_4em(
    phantom: str, acquisition: int, recovery_rows: pd.DataFrame
) -> tuple[dict[str, np.ndarray], dict]:
    stem = RESULTS / "evaluations_4em" / "A0_full" / f"{phantom}_4-EM_{acquisition}"
    metadata = json.loads(stem.with_suffix(".json").read_text(encoding="utf-8"))
    with np.load(stem.with_suffix(".npz")) as loaded:
        archive = {key: loaded[key].copy() for key in loaded.files}

    full_gt_path = (
        HISTORICAL_GT
        / FORMAT_BY_PHANTOM[phantom]
        / str(acquisition)
        / "aurora_old_gt_centerline.csv"
    )
    full_gt = geometry.resample_polyline(geometry.read_points(full_gt_path), 1200)
    pred = geometry.resample_polyline(archive["aligned"], 1000)
    matched = geometry.resample_polyline(archive["fixed_gt"], 1000)
    sensors, sensor_metadata = load_4em_sensors(
        phantom, acquisition, archive, metadata, pred, recovery_rows
    )
    return {
        "full_gt": full_gt,
        "matched_gt": matched,
        "prediction": pred,
        "sensors": sensors,
    }, {
        "weights": metadata.get("weights", []),
        "requested_start_cut_fraction": metadata.get("requested_start_cut_fraction"),
        "requested_end_cut_fraction": metadata.get("requested_end_cut_fraction"),
        "source_method": "A0_full",
        **sensor_metadata,
    }


def load_7em(phantom: str, acquisition: int) -> tuple[dict[str, np.ndarray], dict]:
    path = (
        ARTICLE_RESULTS
        / "centerlines"
        / "7em"
        / phantom
        / str(acquisition)
        / "reconstruction.npz"
    )
    with np.load(path) as archive:
        pred = geometry.resample_polyline(archive["aligned"], 1000)
        retained_sensors = archive["sensors"].copy()
        sensor_parts = [retained_sensors]
        if np.min(np.linalg.norm(retained_sensors - pred[0], axis=1)) > 1e-6:
            sensor_parts.insert(0, pred[0:1])
        if np.min(np.linalg.norm(retained_sensors - pred[-1], axis=1)) > 1e-6:
            sensor_parts.append(pred[-1:])
        sensors = np.vstack(sensor_parts)
        sensor_order = np.argmin(
            np.linalg.norm(pred[:, None, :] - sensors[None, :, :], axis=2), axis=0
        )
        sensors = sensors[np.argsort(sensor_order)]
        if len(sensors) != 7:
            raise RuntimeError(
                f"{phantom} acquisition {acquisition}: expected 7 sensing locations, "
                f"found {len(sensors)}"
            )
        data = {
            "full_gt": geometry.resample_polyline(archive["gt"], 1200),
            "matched_gt": geometry.resample_polyline(archive["target"], 1000),
            "prediction": pred,
            "sensors": sensors,
        }
    return data, {
        "weights": [5.0, 0.2, 1.666667, 1200.0],
        "source_method": "A0_full",
        "display_sensor_count": int(len(data["sensors"])),
    }


def load_fbg(row: pd.Series) -> tuple[dict[str, np.ndarray], dict]:
    case = geometry.VisualCase(
        label="FBG",
        output_dir=Path(row["output_dir"]),
        system="Optical fiber",
        sensor_indices=[],
    )
    source = geometry.load_visual_data(case)
    return {
        "full_gt": source["gt"],
        "matched_gt": source["matched_gt"],
        "prediction": source["pred"],
        "sensors": source["sensors"],
    }, {"source_method": "validated_fbg_pipeline", "display_sensor_count": 0}


def load_case(
    row: pd.Series, recovery_rows: pd.DataFrame
) -> tuple[dict[str, np.ndarray], dict]:
    phantom = str(row["phantom"])
    acquisition = int(row["insertion"])
    system = SOURCE_TO_DISPLAY[str(row["system"])]
    if system == "4-EM":
        return load_4em(phantom, acquisition, recovery_rows)
    if system == "7-EM":
        return load_7em(phantom, acquisition)
    return load_fbg(row)


def canonicalize(
    cases: list[dict], reference_case: dict
) -> tuple[list[dict], list[float], np.ndarray]:
    reference_gt = reference_case["geometry"]["full_gt"]
    residuals: list[float] = []
    for case in cases:
        data = case["geometry"]
        if case is reference_case:
            residuals.append(0.0)
            continue
        rotation, translation, residual = geometry.ordered_canonical_transform(
            data["full_gt"], reference_gt
        )
        if residual > 0.5:
            rotation, translation, residual = geometry.canonical_transform(
                data["full_gt"], reference_gt
            )
        if residual > 1.0:
            raise RuntimeError(
                f"Canonical residual too high for {case['id']}: {residual:.4f} mm"
            )
        for key in ("full_gt", "matched_gt", "prediction", "sensors"):
            if len(data[key]):
                data[key] = data[key] @ rotation.T + translation
        residuals.append(float(residual))

    center = reference_gt.mean(axis=0)
    for case in cases:
        for key in ("full_gt", "matched_gt", "prediction", "sensors"):
            if len(case["geometry"][key]):
                case["geometry"][key] = case["geometry"][key] - center
    return cases, residuals, center


def computed_metrics(data: dict[str, np.ndarray]) -> dict[str, float]:
    pred_to_gt = geometry.nearest_distances(data["prediction"], data["matched_gt"])
    gt_to_pred = geometry.nearest_distances(data["matched_gt"], data["prediction"])
    return {
        "median_mm": float(np.median(pred_to_gt)),
        "rmse_mm": float(np.sqrt(np.mean(pred_to_gt**2))),
        "p95_mm": float(np.percentile(pred_to_gt, 95.0)),
        "chamfer_mm": float(0.5 * (np.mean(pred_to_gt) + np.mean(gt_to_pred))),
        "hausdorff_mm": float(max(np.max(pred_to_gt), np.max(gt_to_pred))),
    }


def write_prediction_csv(path: Path, data: dict[str, np.ndarray], errors: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    points = data["prediction"]
    frame = pd.DataFrame(
        {
            "point_index": np.arange(len(points)),
            "arc_length_mm": cumulative_lengths(points),
            "x_mm": points[:, 0],
            "y_mm": points[:, 1],
            "z_mm": points[:, 2],
            "error_to_matched_gt_mm": errors,
        }
    )
    frame.to_csv(path, index=False, float_format="%.8f")


def write_points_csv(path: Path, points: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(points, columns=["x_mm", "y_mm", "z_mm"]).to_csv(
        path, index_label="point_index", float_format="%.8f"
    )


def write_case(
    case: dict,
    data_root: Path,
    centerline_root: Path,
    shared_color_cap: float,
    shared_raw_max: float,
) -> dict:
    data = case["geometry"]
    errors = geometry.nearest_distances(data["prediction"], data["matched_gt"])
    system_slug = case["system"].lower()
    relative_json = Path(case["phantom"]) / system_slug / f"acquisition_{case['acquisition']:02d}.json"
    json_path = data_root / relative_json
    json_path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "schema_version": "1.0",
        "id": case["id"],
        "phantom": case["phantom"],
        "format": case["format"],
        "domain": case["domain"],
        "system": case["system"],
        "acquisition": case["acquisition"],
        "units": "mm",
        "frame": f"{case['phantom']}_7-EM_acquisition_01_GT_centered",
        "error_definition": "nearest Euclidean distance from prediction to matched GT segment",
        "metrics": case["metrics"],
        "selection": {
            "representative_by_rmse": case["representative"],
            "best_by_rmse": case["best"],
        },
        "display": {
            "shared_phantom_color_cap_mm": shared_color_cap,
            "shared_phantom_raw_max_mm": shared_raw_max,
        },
        "geometry": {
            "complete_gt_mm": round_array(data["full_gt"]),
            "matched_gt_mm": round_array(data["matched_gt"]),
            "prediction_mm": round_array(data["prediction"]),
            "sensors_mm": round_array(data["sensors"]),
            "prediction_error_mm": np.round(errors, 6).tolist(),
        },
        "provenance": case["provenance"],
    }
    json_path.write_text(
        json.dumps(payload, indent=2, allow_nan=False), encoding="utf-8"
    )

    download_dir = (
        centerline_root
        / case["phantom"]
        / system_slug
        / f"acquisition_{case['acquisition']:02d}"
    )
    write_prediction_csv(download_dir / "prediction_aligned.csv", data, errors)
    write_points_csv(download_dir / "matched_gt_segment.csv", data["matched_gt"])
    write_points_csv(download_dir / "complete_gt.csv", data["full_gt"])
    write_points_csv(download_dir / "sensors.csv", data["sensors"])

    return {
        "id": case["id"],
        "phantom": case["phantom"],
        "format": case["format"],
        "domain": case["domain"],
        "system": case["system"],
        "acquisition": case["acquisition"],
        "representative": case["representative"],
        "best": case["best"],
        "path": relative_json.as_posix(),
        "metrics": case["metrics"],
    }


def copy_cad_files(download_root: Path, include_cad: bool) -> list[dict[str, str]]:
    cad_root = download_root / "cad"
    cad_root.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, str]] = []
    for phantom in PHANTOMS:
        source = CAD_SOURCES[phantom]
        destination = cad_root / phantom / f"{phantom}_GT.obj"
        if include_cad:
            if not source.exists():
                raise FileNotFoundError(source)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        rows.append(
            {
                "phantom": phantom,
                "format": FORMAT_BY_PHANTOM[phantom],
                "obj_file": destination.relative_to(download_root).as_posix(),
                "step_file": "not_yet_provided",
                "units": "mm",
                "coordinate_note": "Unity-exported GT coordinates",
                **CAD_PROVENANCE.get(phantom, AUTHORS_PROVENANCE),
            }
        )
    pd.DataFrame(rows).to_csv(cad_root / "cad_manifest.csv", index=False)
    credits = "\n\n".join(
        f"{phantom}: {item['source']}\n"
        f"  Source: {item['source_url']}\n"
        f"  Licence: {item['source_license']}\n"
        f"  Attribution: {item['attribution']}\n"
        f"  Changes: {item['modifications']}"
        for phantom, item in CAD_PROVENANCE.items()
    )
    (cad_root / "README.txt").write_text(
        "Ground-truth models (OBJ, millimetres, Unity-exported coordinates).\n"
        "C1-C4 are synthetic phantoms designed by the authors.\n"
        "U1 and U2 are derived from third-party anatomical models:\n\n"
        f"{credits}\n\n"
        "The original sources do not endorse this work. See cad_manifest.csv for per-file details.\n",
        encoding="utf-8",
    )
    return rows


def sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def write_checksums(public_root: Path) -> None:
    target = public_root / "checksums.sha256"
    files = sorted(
        path
        for path in public_root.rglob("*")
        if path.is_file() and path != target
    )
    lines = [f"{sha256(path)}  {path.relative_to(public_root).as_posix()}" for path in files]
    target.write_text("\n".join(lines) + "\n", encoding="ascii")


def main() -> None:
    args = parse_args()
    public_root = args.output.resolve()
    public_root.mkdir(parents=True, exist_ok=True)
    data_root = public_root / "data"
    download_root = public_root / "downloads"
    reset_generated_directory(data_root, public_root)
    reset_generated_directory(download_root, public_root)

    metrics = article_metrics.load_updated_data().copy()
    metrics["display_system"] = metrics["system"].map(SOURCE_TO_DISPLAY)
    recovery_rows = pd.read_csv(RECOVERY_CSV)

    manifest_cases: list[dict] = []
    validation_rows: list[dict] = []
    metric_rows: list[dict] = []
    phantom_payloads: list[dict] = []
    canonical_residuals: list[float] = []

    for phantom in PHANTOMS:
        phantom_rows = metrics[metrics["phantom"] == phantom].copy()
        cases: list[dict] = []
        for system in SYSTEMS[phantom]:
            source_system = DISPLAY_TO_SOURCE[system]
            rows = phantom_rows[phantom_rows["system"] == source_system]
            for _, row in rows.sort_values("insertion").iterrows():
                acquisition = int(row["insertion"])
                data, provenance = load_case(row, recovery_rows)
                case = {
                    "id": f"{phantom}_{system}_{acquisition}",
                    "phantom": phantom,
                    "format": FORMAT_BY_PHANTOM[phantom],
                    "domain": "synthetic" if phantom.startswith("C") else "anatomical",
                    "system": system,
                    "acquisition": acquisition,
                    "metrics": metric_payload(row),
                    "geometry": data,
                    "provenance": provenance,
                    "representative": False,
                    "best": False,
                }
                expected_sensor_count = {"4-EM": 4, "7-EM": 7, "FBG": 0}[system]
                if len(data["sensors"]) != expected_sensor_count:
                    raise RuntimeError(
                        f"{case['id']}: expected {expected_sensor_count} displayed sensors, "
                        f"found {len(data['sensors'])}"
                    )
                cases.append(case)

        reference = next(
            case
            for case in cases
            if case["system"] == "7-EM" and case["acquisition"] == 1
        )
        cases, residuals, _ = canonicalize(cases, reference)
        canonical_residuals.extend(residuals)
        for case, residual in zip(cases, residuals):
            case["provenance"]["canonical_frame_residual_mm"] = residual

        for system in SYSTEMS[phantom]:
            system_cases = [case for case in cases if case["system"] == system]
            rmse = np.asarray([case["metrics"]["rmse_mm"] for case in system_cases])
            median_rmse = float(np.median(rmse))
            representative_index = int(np.argmin(np.abs(rmse - median_rmse)))
            best_index = int(np.argmin(rmse))
            system_cases[representative_index]["representative"] = True
            system_cases[best_index]["best"] = True

        all_errors = []
        for case in cases:
            data = case["geometry"]
            errors = geometry.nearest_distances(data["prediction"], data["matched_gt"])
            all_errors.append(errors)
            calculated = computed_metrics(data)
            row = {
                "phantom": phantom,
                "system": case["system"],
                "acquisition": case["acquisition"],
            }
            for metric, published_value in case["metrics"].items():
                row[f"published_{metric}"] = published_value
                row[f"display_geometry_{metric}"] = calculated[metric]
                row[f"absolute_difference_{metric}"] = abs(
                    published_value - calculated[metric]
                )
            validation_rows.append(row)
            metric_rows.append(
                {
                    "phantom": phantom,
                    "format": case["format"],
                    "domain": case["domain"],
                    "system": case["system"],
                    "acquisition": case["acquisition"],
                    **case["metrics"],
                    "representative_by_rmse": case["representative"],
                    "best_by_rmse": case["best"],
                }
            )

        pooled = np.concatenate(all_errors)
        color_cap = float(np.percentile(pooled, 95.0))
        raw_max = float(np.max(pooled))
        for case in cases:
            manifest_cases.append(
                write_case(
                    case,
                    data_root,
                    download_root / "centerlines",
                    color_cap,
                    raw_max,
                )
            )
        phantom_payloads.append(
            {
                "id": phantom,
                "format": FORMAT_BY_PHANTOM[phantom],
                "domain": "synthetic" if phantom.startswith("C") else "anatomical",
                "systems": list(SYSTEMS[phantom]),
                "shared_color_cap_mm": color_cap,
                "raw_error_max_mm": raw_max,
            }
        )

    metrics_frame = pd.DataFrame(metric_rows).sort_values(
        ["phantom", "system", "acquisition"]
    )
    metrics_dir = download_root / "metrics"
    metrics_dir.mkdir(parents=True, exist_ok=True)
    metrics_frame.to_csv(metrics_dir / "metrics_by_acquisition.csv", index=False)

    summary = metrics_frame.groupby(["phantom", "format", "domain", "system"])[
        list(METRIC_COLUMNS)
    ].agg(["mean", "std"])
    summary.columns = [f"{metric}_{stat}" for metric, stat in summary.columns]
    summary.reset_index().to_csv(metrics_dir / "metrics_summary.csv", index=False)
    validation_frame = pd.DataFrame(validation_rows)
    validation_frame.to_csv(
        metrics_dir / "display_geometry_metric_validation.csv", index=False
    )

    if len(manifest_cases) != 80:
        raise RuntimeError(f"Expected 80 public cases, found {len(manifest_cases)}")
    difference_columns = [
        column for column in validation_frame if column.startswith("absolute_difference_")
    ]
    maximum_metric_differences = {
        column.removeprefix("absolute_difference_"): float(validation_frame[column].max())
        for column in difference_columns
    }
    if max(maximum_metric_differences.values()) > 1e-6:
        raise RuntimeError(
            "Display geometry does not reproduce the published metrics: "
            f"{maximum_metric_differences}"
        )

    cad_rows = copy_cad_files(download_root, include_cad=not args.no_cad)
    manifest = {
        "schema_version": "1.0",
        "dataset_version": "1.0.0-draft",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "title": "Interactive 3D centerline reconstruction error supplement",
        "units": "mm",
        "default_case": {"phantom": "C4", "system": "7-EM", "selection": "representative"},
        "error_definition": "prediction to nearest point on the matched GT segment",
        "metric_source": "Current article A0_full acquisition-level dataset",
        "phantoms": phantom_payloads,
        "cases": manifest_cases,
        "cad": cad_rows,
    }
    (data_root / "manifest.json").write_text(
        json.dumps(manifest, indent=2, allow_nan=False), encoding="utf-8"
    )
    validation_summary = {
        "case_count": len(manifest_cases),
        "expected_case_count": 80,
        "maximum_metric_absolute_difference_mm": maximum_metric_differences,
        "maximum_canonical_frame_residual_mm": max(canonical_residuals),
        "displayed_sensor_counts": {"4-EM": 4, "7-EM": 7, "FBG": 0},
        "status": "passed",
    }
    (data_root / "export_validation.json").write_text(
        json.dumps(validation_summary, indent=2, allow_nan=False), encoding="utf-8"
    )
    write_checksums(public_root)

    print(f"Exported {len(manifest_cases)} interactive cases to {public_root}")
    print(f"Copied {len(cad_rows) if not args.no_cad else 0} GT OBJ files")
    print(f"Maximum canonical residual: {max(canonical_residuals):.6f} mm")


if __name__ == "__main__":
    main()
