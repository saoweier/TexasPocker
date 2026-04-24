@echo off
REM Genshin Poker - Asset Import Script
REM This script imports Genshin Impact character resources into the project

echo ============================================
echo Genshin Poker - Asset Import
echo ============================================

set "SOURCE=%~dp0..\GenshinImpact"
set "DEST=%~dp0frontend\public\assets"

echo.
echo Source: %SOURCE%
echo Destination: %DEST%
echo.

REM Check if source exists
if not exist "%SOURCE%" (
    echo ERROR: GenshinImpact folder not found at: %SOURCE%
    echo Please ensure the GenshinImpact folder is in the project root
    pause
    exit /b 1
)

echo Importing character avatars...
for /d %%d in ("%SOURCE%\*") do (
    set "CHARNAME=%%~nd"
    if exist "%%d\%%~nd_头像.png" (
        copy "%%d\%%~nd_头像.png" "%DEST%\characters\%%~nd_avatar.png" /Y
        echo   - %%~nd avatar imported
    )
)

echo.
echo Importing character showcases...
for /d %%d in ("%SOURCE%\*") do (
    set "CHARNAME=%%~nd"
    if exist "%%d\%%~nd_展示.png" (
        copy "%%d\%%~nd_展示.png" "%DEST%\characters\%%~nd_showcase.png" /Y
        echo   - %%~nd showcase imported
    )
)

echo.
echo Importing character audio...
for /d %%d in ("%SOURCE%\*") do (
    set "CHARNAME=%%~nd"
    if exist "%%d\%%~nd_闲聊.mp3" (
        copy "%%d\%%~nd_闲聊.mp3" "%DEST%\audio\%%~nd_chat.mp3" /Y
        echo   - %%~nd chat audio imported
    )
    if exist "%%d\%%~nd_初期见面.mp3" (
        copy "%%d\%%~nd_初期见面.mp3" "%DEST%\audio\%%~nd_greet.mp3" /Y
        echo   - %%~nd greet audio imported
    )
)

echo.
echo ============================================
echo Asset import complete!
echo ============================================
pause
