@echo off
REM One-time setup for FoodCorner (Windows). Run from inside the FoodCorner folder.
python -m venv .venv || goto :err
call .venv\Scripts\activate.bat
pip install -r requirements.txt || goto :err
python manage.py migrate || goto :err
python manage.py seed_menu || goto :err
echo.
echo Now create your admin login:  python manage.py createsuperuser
echo Then start the site with:      run.bat
goto :eof
:err
echo Setup failed. Check the message above.
