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


## 0.3.0 · Arquitecto híbrido
Modo Plus manual: escribe la descripción, ajusta tamaño y altura, pulsa Preparar instrucciones para ChatGPT, copia el prompt a ChatGPT y pega su JSON en el campo Plano JSON. Genera y revisa el diseño, luego confirma exportación. Para modificar, describe el cambio y prepara otro prompt; se adjunta el último plano aceptado si las dimensiones coinciden. No se conecta a la sesión de ChatGPT.
Los planos permiten cuboides, paredes, cilindros, anillos, pirámides, tejados a dos aguas y elipsoides, con límites estrictos. No se ejecuta código generado.
Modo automático opcional: API oficial de pago, desactivada salvo que el administrador configure OPENAI_API_KEY y BUILD_AI_ADMIN_TOKEN. OPENAI_MODEL opcional (gpt-5.4-mini por defecto). No usar cookies ni credenciales de ChatGPT. Requiere HTTPS real, reverse proxy de confianza en localhost y token independiente. Nunca publicar Uvicorn directamente cuando se active la API. No guardar las claves en Git.
Sign in with ChatGPT para apps privadas remotas requiere elegibilidad/autorización: https://openai.com/form/sign-in-with-chatgpt-interest/


## 0.4.0 — Studio
Interfaz nueva; modo rápido y detallado, trabajos consultados desde la web, modificación del último plano, exportación y captura PNG. El modo detallado se habilita únicamente con HTTPS y contraseña privada. La ejecución local usa el CLI oficial en un usuario dedicado, no lee ni copia archivos de autenticación de root. Uso personal solamente; no compartir la cuenta, ofrecer el motor a terceros ni convertirlo en proxy. La elegibilidad para usar la asignación de ChatGPT en una aplicación remota es independiente de poder ejecutar el CLI. Para publicar a otros usuarios, usar el proveedor de API o la autorización oficial correspondiente.
Instalar el CLI bajo buildstudio e iniciar sesión mediante su comando oficial; configurar BUILD_STUDIO_CODEX con la ruta absoluta del binario y BUILD_STUDIO_PASSWORD con una contraseña aleatoria en /etc/build-studio.env (chmod 600). Instalar deploy/studio.service como build-ai.service. Configurar proxy HTTPS de confianza que reenvíe a 127.0.0.1:8765; no publicar Uvicorn directamente. El usuario web es studio. El código no comparte la cuenta de root ni solicita credenciales en el navegador. El trabajo es temporal en memoria, un proceso simultáneo, límite de 300 s, sandbox read-only y revisión SHA-256.

## 0.4.1 — instalación personal HTTP (opción explícita de pruebas)
Si el propietario ya instaló y autenticó el CLI en root, puede ejecutar el instalador `bash deploy/enable-root-http.sh --accept-insecure-http` desde /opt/Build-AI. Conserva la sesión existente, genera una contraseña independiente, limita los trabajos a uno simultáneo y conserva el sandbox de solo lectura. El servicio restringe el acceso al directorio home a .codex y .local/bin. No se copia la sesión ni se guarda en Git. HTTP transmite la contraseña y el contenido sin cifrar; no es una configuración segura para producción. No compartir el servicio con terceros. La disponibilidad real del CLI bajo systemd debe comprobarse en la VPS. El proveedor de API de pago permanece sujeto a HTTPS.
