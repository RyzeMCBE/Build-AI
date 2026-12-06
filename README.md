# Build-AI
## Build Studio 0.5.0

En la instalación personal HTTP existente, actualizar como root con un comando:

```sh
cd /opt/Build-AI && git switch bootstrap/web-mvp && git pull --ff-only origin bootstrap/web-mvp && bash deploy/update-root-http.sh
```

El actualizador prueba el código, instala la unidad systemd y comprueba que el servicio
solicita autenticación. Los proyectos y sus revisiones se guardan en SQLite en
`/var/lib/build-studio-projects`. Se conservan hasta veinte revisiones por proyecto;
editar después de deshacer inicia una nueva secuencia desde la revisión seleccionada.
La exportación de un proyecto recupera los bloques exactos de la revisión guardada.
Un trabajo interrumpido recientemente puede retomarse una vez al reiniciar el servicio.

El diseñador puede colocar salas amuebladas, arcos, bóvedas, cúpulas, fuentes, estanques,
árboles y pabellones mediante operaciones con una caja y un material. «Lugares del mapa»
permite localizar plataformas y «Coordenadas» descarga posiciones relativas al origen del
esquemático. Para HCF se comprueban sobre los bloques los accesos cardinales y los puntos
reservados. Alcanzar un punto usa una aproximación de dos bloques de altura con un desnivel
máximo de un bloque. Las colisiones precisas de Bedrock dependen de cada estado.

La prueba del visor en GitHub Actions usa Chromium con una ventana móvil y un proveedor
local simulado. Genera capturas de tres vistas, restaura el proyecto tras una recarga y
compara todos los índices del volumen y la paleta con el NBT descargado. Sus resultados
se guardan en el artefacto `studio-preview`. La conversión de estados al pegar depende de
la versión de EasyEdit y sus tablas. Las texturas del visor son patrones originales.
