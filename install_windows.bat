@echo off
chcp 65001 > nul
echo ========================================
echo   Installation de l'application
echo ========================================
echo.

REM Vérifier si Python est installé
python --version > nul 2>&1
if %errorlevel% neq 0 (
    echo [ERREUR] Python n'est pas installé ou n'est pas dans le PATH
    echo Veuillez installer Python 3.11 ou supérieur depuis https://www.python.org/downloads/
    echo N'oubliez pas de cocher "Add Python to PATH" pendant l'installation
    pause
    exit /b 1
)

echo [OK] Python détecté
python --version
echo.

REM Vérifier la version de Python
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo Version Python: %PYTHON_VERSION%
echo.

REM Créer un environnement virtuel
echo [1/5] Création de l'environnement virtuel...
if exist venv (
    echo Environnement virtuel déjà existant, suppression...
    rmdir /s /q venv
)
python -m venv venv
if %errorlevel% neq 0 (
    echo [ERREUR] Échec de la création de l'environnement virtuel
    pause
    exit /b 1
)
echo [OK] Environnement virtuel créé
echo.

REM Activer l'environnement virtuel
echo [2/5] Activation de l'environnement virtuel...
call venv\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo [ERREUR] Échec de l'activation de l'environnement virtuel
    pause
    exit /b 1
)
echo [OK] Environnement virtuel activé
echo.

REM Mettre à jour pip
echo [3/5] Mise à jour de pip...
python -m pip install --upgrade pip
if %errorlevel% neq 0 (
    echo [ERREUR] Échec de la mise à jour de pip
    pause
    exit /b 1
)
echo [OK] pip mis à jour
echo.

REM Vérifier si requirements.txt existe
if not exist requirements.txt (
    echo [ERREUR] Le fichier requirements.txt est introuvable
    echo Assurez-vous que le fichier requirements.txt est dans le même dossier que ce script
    pause
    exit /b 1
)

REM Installer les dépendances
echo [4/5] Installation des dépendances depuis requirements.txt...
echo Cela peut prendre plusieurs minutes...
pip install --prefer-binary -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERREUR] Échec de l'installation des dépendances
    pause
    exit /b 1
)
echo [OK] Dépendances installées
echo.

REM Créer le dossier pour les modèles
echo [5/5] Création du dossier pour les modèles...
if not exist models (
    mkdir models
)
echo [OK] Dossier models créé
echo.

REM Définir les variables d'environnement
set HF_HOME=%CD%\models
set PYTHONUNBUFFERED=1

echo ========================================
echo   Installation terminée avec succès !
echo ========================================
echo.
echo Variables d'environnement configurées:
echo   HF_HOME=%HF_HOME%
echo   PYTHONUNBUFFERED=%PYTHONUNBUFFERED%
echo.
echo Pour lancer l'application, utilisez le script: run_windows.bat
echo.
pause
