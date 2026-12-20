@echo off
rem Doble clic: abre el panel del proyecto en el navegador (http://localhost:8501).
rem Para cerrarlo, cierra esta ventana negra.
title Panel calidad del aire CyL (cierra esta ventana para apagarlo)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" panel
