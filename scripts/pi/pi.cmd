@echo off
setlocal
set "PI_CODING_AGENT_DIR=%~dp0..\..\tmp\pi-agent"
"%~dp0..\..\tmp\pi-cli\node_modules\.bin\pi.cmd" %*
