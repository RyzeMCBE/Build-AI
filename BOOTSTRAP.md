# Build-AI · primera prueba
Python 3.12 recomendado. Instalar: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.
Pruebas: `.venv/bin/python -m unittest -v`.
Ejecutar: `.venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8765`.
Acceder por túnel SSH: `ssh -N -L 8765:127.0.0.1:8765 usuario@IP_VPS` y abrir http://127.0.0.1:8765.
Escena fija de prueba, colores provisionales, exportación Sponge v2 experimental. No hay IA, texturas oficiales, autenticación ni persistencia todavía. Three.js se carga desde CDN. No exponer a Internet directamente.
