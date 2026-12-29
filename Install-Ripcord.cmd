@echo off
rem Double-click this. It runs install.ps1: the copy beside it if there is one, or the one on GitHub.
title Install Ripcord
if exist "%~dp0install.ps1" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
) else (
  powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/Adyanullah-Khan/ripcord/main/install.ps1 | iex"
)
if not defined RIPCORD_QUIET pause
