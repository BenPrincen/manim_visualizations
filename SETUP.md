# WACV Slides

## Manim environment

This project uses [Manim Community](https://www.manim.community/) for visualizations, via a conda environment.

### Setup

Create the conda environment:

```bash
conda env create -f environment.yml
```

Activate it:

```bash
conda activate manim
```

Verify:

```bash
manim --version   # Manim Community v0.19.1
```

### Reproducibility

`environment.yml` in the project root defines the environment. To recreate it on another machine:

```bash
conda env create -f environment.yml
```

To update an existing environment from the file:

```bash
conda env update -f environment.yml --prune
```

### Optional: LaTeX

For rendering math (equations, formulas in animations), install a LaTeX distribution (e.g. TeX Live or MiKTeX). Manim will use it if available; all other dependencies are handled by conda.

### Running a scene

With the `manim` environment activated, from the project directory:

```bash
manim -pql scene_name script.py
```

Replace `script.py` with a file that defines a Scene and `scene_name` with the scene class name.
