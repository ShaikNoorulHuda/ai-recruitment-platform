@echo off
setlocal
REM Builds TalentOS-AI-share.zip on your Desktop - send that one file to a friend.
REM Heavy/private things are left out (installed libraries, caches, your database);
REM the friend recreates them by double-clicking setup.bat.

echo Building share package... (about a minute)

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$src='%~dp0'; $stage=Join-Path $env:TEMP 'talentos-share'; $zip=Join-Path ([Environment]::GetFolderPath('Desktop')) 'TalentOS-AI-share.zip';" ^
  "if (Test-Path $stage) { Remove-Item $stage -Recurse -Force };" ^
  "robocopy $src $stage /E /XD venv node_modules .next .pytest_cache __pycache__ uploads /XF talentos.db test_talentos.db .secret_key *.zip /NFL /NDL /NJH /NJS | Out-Null;" ^
  "if (Test-Path $zip) { Remove-Item $zip -Force };" ^
  "Compress-Archive -Path (Join-Path $stage '*') -DestinationPath $zip;" ^
  "Remove-Item $stage -Recurse -Force;" ^
  "Write-Host ('Created: ' + $zip)"

echo.
echo Send the file "TalentOS-AI-share.zip" from your Desktop to your friend.
echo Tell them: unzip it, read README-FRIEND.txt, double-click setup.bat once,
echo then start-backend.bat + start-frontend.bat.
pause
