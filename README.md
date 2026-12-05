# Interactive 3D Centerline Reconstruction Supplement

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24869734.svg)](https://doi.org/10.5281/zenodo.24869734)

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
- `public/downloads/cad/`: ground-truth phantom models (OBJ, millimetres).
- `public/checksums.sha256`: file integrity manifest.
- `public/data/export_validation.json`: automated scientific consistency checks.

See [DATA_DICTIONARY.md](DATA_DICTIONARY.md) for field and metric definitions.

## Citation

If you use this dataset or viewer, please cite the associated article and the archived dataset ([doi:10.5281/zenodo.24869734](https://doi.org/10.5281/zenodo.24869734), which always resolves to the latest version). Citation metadata is provided in [CITATION.cff](CITATION.cff) (GitHub: *Cite this repository*).

## Licensing

- **Source code**: [MIT License](LICENSE).
- **Data and models** (centerlines, metrics, ground-truth models and viewer data): [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/); see [DATA_LICENSE.md](DATA_LICENSE.md).

### Third-party models

The anatomically derived phantoms U1 and U2 were modified by the authors (urethra segment isolated, transformed and exported from Unity as OBJ) from the following sources, both licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The original sources do not endorse this work.

- **U1**: [BodyParts3D](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/download.html) (FMA19667, urethra). BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International. Mitsuhashi N, Fujieda K, Tamura T, Kawamoto S, Takagi T, Okubo K. BodyParts3D: 3D structure database for anatomical concepts. *Nucleic Acids Res.* 2009;37:D782–D785.
- **U2**: [HuBMAP CCF 3D Reference Object Library v1.2](https://github.com/hubmapconsortium/ccf-releases/tree/main/v1.2/models) (VH_M_Urethra), Browne K, Schlehlein H, Herr BW II, Quardokus E, Bueckle A, Börner K, based on the NLM Visible Human Male.

Per-file provenance is listed in `public/downloads/cad/cad_manifest.csv`.
