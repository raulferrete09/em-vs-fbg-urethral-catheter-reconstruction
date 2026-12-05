# Interactive 3D Centerline Reconstruction Supplement

<a href="https://raulferrete09.github.io/em-vs-fbg-urethral-catheter-reconstruction/">
  <img src=".github/preview.gif" alt="Rotating 3D view of the C4 7-EM reconstruction coloured by pointwise error" width="640">
</a>

**[Open the interactive 3D viewer](https://raulferrete09.github.io/em-vs-fbg-urethral-catheter-reconstruction/)**: rotate, zoom and inspect the pointwise error of every phantom, system and acquisition.

This repository contains the reproducibility dataset and interactive 3D pointwise-error viewer associated with the article *Shape Sensing for Urethral Catheter Reconstruction: A Comparative Analysis of Electromagnetic Tracking and Optical Fiber Sensing*.

The viewer compares:

- 4-EM, 7-EM and FBG in synthetic phantoms C1-C4;
- 7-EM and FBG in anatomically derived phantoms U1-U2;
- five independent acquisitions per system and phantom.

The pointwise colour represents the Euclidean distance from each reconstructed point to the nearest point on the matched ground-truth segment. All coordinates and errors are expressed in millimetres.

## Scientific policy

The browser performs no ICP, Kabsch alignment, cropping or metric calculation. The export script freezes the validated article results and writes the aligned geometry and published acquisition-level metrics. This avoids numerical drift between the article, the downloadable files and the interactive view.

## Local use

Requirements: Python with NumPy, pandas and SciPy; Node.js 22 or newer.

```powershell
python scripts/export_dataset.py
npm install
npm run dev
```

For a production check:

```powershell
npm run build
npm run preview
```

## Dataset contents

- `public/data/manifest.json`: index of every interactive case.
- `public/data/<phantom>/<system>/`: browser-ready aligned data.
- `public/downloads/centerlines/`: reconstruction, matched GT, full GT and sensor CSV files.
- `public/downloads/metrics/`: acquisition-level and summary metrics.
- `public/downloads/cad/`: available Unity-exported GT OBJ models.
- `public/checksums.sha256`: file integrity manifest.
- `public/data/export_validation.json`: automated scientific consistency checks.

See [DATA_DICTIONARY.md](DATA_DICTIONARY.md) for field and metric definitions.

The original STEP files are not currently present in the local research archive used by the exporter. Add them before the public release and update `public/downloads/cad/cad_manifest.csv`.

## Publication

See [PUBLISHING_GUIDE_PT.md](PUBLISHING_GUIDE_PT.md) for the complete GitHub Pages and Zenodo workflow.

## Citation

The final DOI and paper details must be inserted into `CITATION.cff` after the Zenodo record is reserved.

## Licensing

The source code is provided under the MIT License. Dataset and CAD redistribution must be approved by the authors and the owning institution before publication; see `DATA_LICENSE.md`.
