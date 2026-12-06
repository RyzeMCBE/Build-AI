# Build-AI 0.2.0 · generador procedural
Sin API de IA. Python 3.12 recomendado.
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m unittest -v
.venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8765
```
Acceder por túnel SSH: `ssh -N -L 8765:127.0.0.1:8765 usuario@IP_VPS`, abrir http://127.0.0.1:8765.
Configura un spawn cuadrado 64–200, altura 20–64, cuatro temas, semilla y elementos. El texto aplica solo palabras reconocidas; revisa controles. La exportación regenera el volumen y verifica SHA-256 antes de emitir Sponge v2. Importar en EasyEdit con //load nombre y //paste (o //merge para omitir aire). Probar en mundo aislado.
Texturas originales provisionales procedurales, solo cubos, árboles opacos, sin estados geométricos especiales; no incluye activos oficiales ni NPC ni crates funcionales. Three.js desde CDN, se requiere internet en navegador para cargarlo. No hay autenticación ni almacenamiento persistente. Mantener solo en localhost hasta implementar protección.
