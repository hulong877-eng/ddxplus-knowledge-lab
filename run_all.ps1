# 一键重新生成全部报告与前端模型
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

python -B python-lab/run.py --case 156 --html reports/report.html
python -B python-lab/run.py --case 156 --hide E_123 --html reports/missing.html
python -B python-lab/run.py --case 156 --evaluate --html reports/evaluation.html --json reports/evaluation.json
python -B python-lab/export_model.py

Write-Host "`n完成：reports/report.html、missing.html、evaluation.html、web/model.js"
