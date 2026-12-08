$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root
$py  = 'C:\python312\python.exe'
$log = Join-Path $root 'logs'
if (-not (Test-Path $log)) { New-Item -ItemType Directory -Path $log | Out-Null }

# 1. 模型服务（8080）
Get-Process llama-server -ErrorAction SilentlyContinue | Stop-Process -Force
Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -like '*demo_server.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Start-Sleep -Seconds 2
Start-Process -FilePath (Join-Path $root 'bin\llama-server.exe') -ArgumentList @(
  '-m', (Join-Path $root '..\1-微调后的模型\GGUF-Q4\model-q4km.gguf'),
  '--alias','Qwen2.5-7B-ecom-v2','-ngl','22','-c','2048','-t','6',
  '--host','127.0.0.1','--port','8080','--repeat-penalty','1.1'
) -RedirectStandardOutput (Join-Path $log 'server.out') -RedirectStandardError (Join-Path $log 'server.err') -WindowStyle Hidden

for ($i=0; $i -lt 25; $i++) {
  Start-Sleep -Seconds 2
  if (Test-NetConnection 127.0.0.1 -Port 8080 -InformationLevel Quiet -WarningAction SilentlyContinue) { break }
}

# 2. 对话页 + 标准答案护栏（8081）
Start-Process -FilePath $py -ArgumentList (Join-Path $root 'demo_server.py') -WorkingDirectory $root `
  -RedirectStandardOutput (Join-Path $log 'demo.out') -RedirectStandardError (Join-Path $log 'demo.err') -WindowStyle Hidden
for ($i=0; $i -lt 15; $i++) {
  Start-Sleep -Seconds 2
  if (Test-NetConnection 127.0.0.1 -Port 8081 -InformationLevel Quiet -WarningAction SilentlyContinue) { break }
}

Start-Process 'http://127.0.0.1:8081/#/chat/c00e5ef5-18df-4791-8647-1ac0cdb98b23'