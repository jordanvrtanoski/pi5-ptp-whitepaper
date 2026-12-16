# Whitepaper: A GPS-Disciplined PTP Grandmaster on a Raspberry Pi 5
LaTeX source, raw data and analysis. The software itself is in the repository `pi5-ptp-grandmaster`.

## Build
You need Docker and `make`.
```
make            # build/whitepaper.pdf
make analysis   # only the numbers and figures, prints every number
make clean
```
The first build downloads the LaTeX tools (about 5 minutes, 2 GB). After that the build runs without network access.

## How it fits together
- `data/`: recordings, described in [data/README.md](data/README.md)
- `analysis/analyse.py`: computes tables, figures and one LaTeX macro for each number from `data/`
- `whitepaper.tex`, `sections/`, `references.bib`: the text. Numbers appear as macros such as `\cycMax`. A few results that exist only as printed output are typed in by hand.
- `code-version.tex`: the commit of the software that the text describes

To use your own measurements, replace the files in `data/` and run `make`. The start times of the single tests are read from the files in `data/recorded/`, so exchange them together, and set your test date in `utc()` in `analyse.py`.
