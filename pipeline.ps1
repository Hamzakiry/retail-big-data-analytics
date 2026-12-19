# Exécuter depuis PowerShell sur le PC de développement.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
. ./env-pc.ps1
function Invoke-RetailStep {
    param([scriptblock]$Step)
    & $Step
    if ($LASTEXITCODE -ne 0) { throw "Échec de l'étape $Step" }
}
$env:PYTHONPATH = "$PSScriptRoot/.deps"
Invoke-RetailStep { python prepare.py }
Invoke-RetailStep { ./run.ps1 }
Invoke-RetailStep { python verify.py }
Invoke-RetailStep { ./analytics.ps1 }
Invoke-RetailStep { python warehouse.py }
Invoke-RetailStep { python check_dashboard.py }

