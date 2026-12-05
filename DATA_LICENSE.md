# Dataset licence decision required

The MIT licence in `LICENSE` applies only to the source code.

Before public release, the authors and the owning institution must confirm a licence for:

- aligned reconstruction centerlines;
- ground-truth centerlines and CAD models;
- acquisition-level metrics;
- the anatomically derived U1 and U2 models.

CC BY 4.0 is a common option for openly reusable research data, but it must not be applied until the authors confirm that they own the required redistribution rights. Record any third-party source and licence separately in the CAD manifest.

## Third-party ground-truth models

U1 and U2 are modified versions of third-party models licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Whatever licence is chosen for this dataset, these models remain subject to the attribution below. Changes made by the authors: urethra segment isolated, transformed and exported from Unity as OBJ. The original sources do not endorse this work.

- **U1 (FMA19667)**: BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International. Source: https://dbarchive.biosciencedbc.jp/en/bodyparts3d/download.html
- **U2 (VH_M_Urethra)**: HuBMAP CCF 3D Reference Object Library v1.2 (Browne K, Schlehlein H, Herr BW II, Quardokus E, Bueckle A, Börner K), based on the NLM Visible Human Male, licensed under CC BY 4.0. Source: https://github.com/hubmapconsortium/ccf-releases/tree/main/v1.2/models
