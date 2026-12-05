# Data dictionary

## Interactive case JSON

Each file in `public/data/<phantom>/<system>/` represents one acquisition.

| Field | Meaning |
| --- | --- |
| `phantom` | C1-C4 for synthetic phantoms; U1-U2 for anatomically derived phantoms. |
| `system` | `4-EM`, `7-EM` or `FBG`. |
| `acquisition` | Independent insertion identifier from 1 to 5. |
| `units` | Millimetres for coordinates, lengths and errors. |
| `frame` | Shared phantom frame based on acquisition 1 of 7-EM, centred at the mean complete-GT position. |
| `complete_gt_mm` | Complete GT centreline shown in light grey. |
| `matched_gt_mm` | GT segment corresponding to the reconstructed section. |
| `prediction_mm` | Aligned reconstruction used for the article analysis. |
| `sensors_mm` | Display positions of the EM sensing locations; empty for FBG. |
| `prediction_error_mm` | Nearest Euclidean distance from each prediction point to the matched GT. |

Canonical frame transforms are used only to present equivalent CAD curves in one visual frame. They do not change any Euclidean metric.

## Published metrics

| Field | Definition |
| --- | --- |
| `median_mm` | Median of prediction-to-matched-GT nearest-neighbour distances. |
| `rmse_mm` | Root mean square of those directional distances. |
| `p95_mm` | 95th percentile of those directional distances. |
| `chamfer_mm` | Mean of the two directional mean nearest-neighbour distances. |
| `hausdorff_mm` | Maximum of the two directional maximum nearest-neighbour distances. |

The values under `metrics` are copied from the acquisition-level dataset used by the final article analysis. They are not calculated in JavaScript.

## Display colour scale

The raw `prediction_error_mm` values are preserved. The default upper colour limit is the pooled P95 of all pointwise errors for the selected phantom. The user may change the colour maximum without changing the underlying values or the published metrics.

## CSV downloads

For every case, the downloads contain:

- `prediction_aligned.csv`: X/Y/Z, arc length and pointwise error;
- `matched_gt_segment.csv`: matched reference section;
- `complete_gt.csv`: complete reference centreline;
- `sensors.csv`: displayed EM sensing locations.

`metrics_by_acquisition.csv` contains the 80 independent acquisition-level observations. `metrics_summary.csv` contains the mean and sample standard deviation over the five acquisitions in each phantom-system cell.
