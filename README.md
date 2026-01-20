Auto Clicker - Pulsador automático de teclas y ratón

Descripción
---------
Aplicación de escritorio (Python) para grabar y reproducir secuencias de teclado y ratón. Soporta guardar/recuperar perfiles, configurar repeticiones (finitas o infinitas) y pausa entre repeticiones en segundos o milisegundos.

Requisitos
---------
- Python 3.10+
- Windows

Dependencias (instalar con pip):

    pip install -r requirements.txt

Cómo ejecutar (PowerShell)

    python -m src.main

Notas
----
- Las grabaciones se almacenan en JSON en %APPDATA%/AutoClicker/profiles
- Por seguridad, la reproducción puede detenerse con la opción Stop en la interfaz.

Empaquetado (crear .exe)
-------------------------
Recomiendo usar el virtualenv creado por el workspace. Desde PowerShell en la raíz del repo:

    .\.venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    .\build.bat

Si todo va bien, el ejecutable estará en `dist\AutoClicker.exe`.
