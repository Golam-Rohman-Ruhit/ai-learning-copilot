@echo off
rem AI Learning Copilot — detached service launcher (survives reboots and sessions).
cd /d C:\Users\Asus\PycharmProjects\thesis
start "ai-copilot-stack" /min .venv\Scripts\python.exe scripts\run_all.py
ping 127.0.0.1 -n 9 >nul
start "ai-copilot-tunnel" /min cloudflared.exe tunnel --edge-ip-version 4 --protocol http2 --config .cloudflared\config.yml run
