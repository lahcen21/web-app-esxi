@echo off
setlocal
TITLE Project Restructuring Script

echo =================================================================
echo  Ce script va restructurer votre projet en une architecture
echo  microservices.
echo.
echo  ATTENTION: Il va creer, deplacer et supprimer des fichiers.
echo  Assurez-vous d'etre dans le dossier 'app-web'.
echo =================================================================
echo.
choice /C YN /M "Voulez-vous continuer ?"
if %errorlevel% == 2 (
    echo Operation annulee.
    goto :eof
)
echo.

echo --- Creation des dossiers ---
if not exist "api-gateway" mkdir api-gateway
if not exist "auth-service" mkdir auth-service
if not exist "esxi-service" mkdir esxi-service
if not exist "frontend-service" mkdir frontend-service
if not exist "frontend-service\templates" mkdir frontend-service\templates
echo [OK] Dossiers crees.
echo.

echo --- Deplacement des fichiers existants ---
if exist "esxi_inventory.py" (
    move "esxi_inventory.py" "esxi-service\"
    echo [OK] Deplacement de esxi_inventory.py
)
if exist "templates\index.html" (
    move "templates\index.html" "frontend-service\templates\"
    echo [OK] Deplacement de index.html
)
if exist "templates\esxi_details.html" (
    move "templates\esxi_details.html" "frontend-service\templates\"
    echo [OK] Deplacement de esxi_details.html
)
if exist "templates\login.html" (
    move "templates\login.html" "frontend-service\templates\"
    echo [OK] Deplacement de login.html
)
echo.

echo --- Nettoyage des anciens fichiers et dossiers ---
if exist "app.py" del "app.py"
if exist "run.py" del "run.py"
if exist "requirements.txt" del "requirements.txt"
if exist "docker-compose.yml" del "docker-compose.yml"
if exist "index.html" del "index.html"
if exist "nginx.conf" del "nginx.conf"
if exist "Dockerfile" del "Dockerfile"
if exist "templates" rmdir /S /Q "templates"
echo [OK] Nettoyage termine.
echo.

echo --- Creation de la nouvelle structure de fichiers ---
type nul > "docker-compose.yml"
type nul > "api-gateway\Dockerfile"
type nul > "api-gateway\nginx.conf"
type nul > "auth-service\Dockerfile"
type nul > "auth-service\requirements.txt"
type nul > "auth-service\app.py"
type nul > "esxi-service\Dockerfile"
type nul > "esxi-service\requirements.txt"
type nul > "esxi-service\app.py"
type nul > "frontend-service\Dockerfile"
type nul > "frontend-service\requirements.txt"
type nul > "frontend-service\app.py"
echo [OK] Structure de fichiers creee.
echo.

echo =================================================================
echo  La structure du projet a ete mise a jour !
echo.
echo  PROCHAINE ETAPE : Copiez le contenu de chaque fichier que je
echo  vous ai fourni dans le tour precedent dans les nouveaux
echo  fichiers vides qui viennent d'etre crees.
echo =================================================================
echo.
pause
endlocal
