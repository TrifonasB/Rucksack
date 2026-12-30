# Rucksack: the daily forecast job (docs/forecast-job.md, option B2: the author's PC).
# The season run from 1 October (state saved), then the forecast for today and the 3 days after,
# written to Supabase (forecasts, model_profiles), then the evaluation of the last 7 days
# (forecast_checks) and the snowline map (snowlines). Run by a Windows scheduled task once a day.
# Needs the user environment variables RUCKSACK_SUPABASE_URL and RUCKSACK_SUPABASE_SERVICE_KEY
# (the service key stays on this PC: never in the repository).
# Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root '.venv\Scripts\python.exe'
$logDir = Join-Path $root 'runs\gr\log'
New-Item -ItemType Directory -Force $logDir | Out-Null
$log = Join-Path $logDir ("daily-{0:yyyy-MM-dd}.txt" -f (Get-Date))
Set-Location (Join-Path $root 'trial')

foreach ($name in 'RUCKSACK_SUPABASE_URL', 'RUCKSACK_SUPABASE_SERVICE_KEY') {
  if (-not [Environment]::GetEnvironmentVariable($name)) {
    "$(Get-Date -Format s) missing environment variable $name" | Out-File -Append -Encoding utf8 $log
    exit 2
  }
}

function Invoke-Step($label, [string]$arguments) {
  "$(Get-Date -Format s) $label" | Out-File -Append -Encoding utf8 $log
  # Through cmd: Windows PowerShell 5.1 would re-encode the output as UTF-16 and turn every line
  # Python writes to stderr (warnings) into an error that stops the script
  cmd /c "`"$py`" gr_forecast.py $arguments >> `"$log`" 2>&1"
  if ($LASTEXITCODE -ne 0) {
    "$(Get-Date -Format s) $label FAILED (exit $LASTEXITCODE)" | Out-File -Append -Encoding utf8 $log
    exit $LASTEXITCODE
  }
}

# 8 workers (author, 2026-12-30): 16 cores, shared with the EU queue at night
Invoke-Step 'season run' 'season --workers 8'
Invoke-Step 'forecast' 'forecast --workers 8 --write'
# The daily evaluation (migration 0013): the last 7 days' forecasts beside the testers' reports
Invoke-Step 'check' 'check --write'
# The snowline map (migration 0015): the satellite's snow cover, corrected by the model in the ranges
Invoke-Step 'snow' 'snow --write'
"$(Get-Date -Format s) done" | Out-File -Append -Encoding utf8 $log
