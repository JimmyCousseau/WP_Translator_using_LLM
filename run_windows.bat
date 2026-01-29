@echo off
chcp 65001 > nul
echo ========================================
echo   Lancement de l'application
echo ========================================
echo.

REM Vérifier si l'environnement virtuel existe
if not exist venv (
    echo [ERREUR] L'environnement virtuel n'existe pas
    echo Veuillez d'abord exécuter install_windows.bat
    pause
    exit /b 1
)

REM Vérifier si translator.py existe
if not exist translator.py (
    echo [ERREUR] Le fichier translator.py est introuvable
    echo Assurez-vous que translator.py est dans le même dossier que ce script
    pause
    exit /b 1
)

REM Activer l'environnement virtuel
echo [INFO] Activation de l'environnement virtuel...
call venv\Scripts\activate.bat

REM Définir les variables d'environnement
set HF_HOME=%CD%\models
set PYTHONUNBUFFERED=1

echo [INFO] Variables d'environnement configurées
echo   HF_HOME=%HF_HOME%
echo.

REM Lancer l'application
echo [INFO] Démarrage de l'application sur le port 5000...
echo [INFO] L'application sera accessible sur http://localhost:5000
echo.
echo Appuyez sur Ctrl+C pour arrêter l'application
echo.
echo ========================================
echo.

python translator.py

REM Si l'application se termine, attendre avant de fermer
echo.
echo ========================================
echo L'application s'est arrêtée
echo ========================================
pause
