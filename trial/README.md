# Trials

Experiments that test assumptions before anything enters the rule system ([docs/assumptions.md](../docs/assumptions.md)).

## Vardousia 2025 — SNOWPACK through the AWSOME chain (D-35)

Results: [docs/case-studies/vardousia-2025.md](../docs/case-studies/vardousia-2025.md).

### Setup (Windows)

1. Install SNOWPACK 3.7.0 (Windows installer from SLF's GitLab; default path `C:\Program Files\Snowpack\bin\snowpack.exe`).
2. Clone the AWSOME tools into `vendor/awsome/` (git-ignored):
   ```
   git clone https://gitlab.com/avalanche-warning/snow-cover/model-chains/openavy/opensmeteo.git vendor/awsome/opensmeteo
   git clone https://gitlab.com/avalanche-warning/snow-cover/model-chains/openavy/openavy.git vendor/awsome/openavy
   git clone https://gitlab.com/avalanche-warning/snow-cover/postprocessing/snowpacktools.git vendor/awsome/snowpacktools
   ```
   Versions used: opensmeteo `add474f`, openavy `642ecb6`, snowpacktools `cf91feb`.
3. Apply the local fix to snowpacktools (AVAPRO reads a fractional threshold as an integer; reported upstream via contacts.md):
   ```
   git -C vendor/awsome/snowpacktools apply ../../../trial/patches/snowpacktools-propthrshnap-float.patch
   ```
4. Python environment:
   ```
   python -m venv .venv
   .venv/Scripts/python -m pip install -r trial/requirements.txt
   ```

### Run

```
.venv/Scripts/python trial/vardousia_trial.py      # fetch Open-Meteo, run 8 variants × 10 slopes
.venv/Scripts/python trial/vardousia_report.py     # profiles on the accident morning
.venv/Scripts/python trial/vardousia_avapro.py     # avalanche problems 20–27 Dec
.venv/Scripts/python trial/vardousia_punstable.py  # layer instability + whole-profile weak-layer search
```

`vardousia_punstable.py` needs AWSOME's `punstable` and `pwl` (versions `f24aeaa`, `b148dea`), cloned into `vendor/awsome/` and installed with `pip install ./vendor/awsome/punstable ./vendor/awsome/pwl`.

Outputs go to `runs/` (git-ignored).

### Adaptations to the AWSOME tools (all in Rucksack code, see the scripts)

- Open-Meteo is queried with the band `elevation`, so temperatures are corrected to 2,000 and 2,300 m (`opensmeteo` doesn't send it).
- `openavy` writes MeteoIO settings for a newer MeteoIO than the 2.11 in SNOWPACK 3.7.0; the trial removes the `duplicates` time filter and uses the older precipitation-summing syntax.
- SNOWPACK's input is closed, because on Windows it waits for a keypress after an error.
- Runs start one day after the data, because SNOWPACK reads precipitation one step back.
- Time-series output is switched on in SMET format, which AVAPRO reads.
- Each aspect is simulated separately: `openavy`'s wind-drift mode needs the NVE SNOWPACK branch (assumption A-11).
