# Until Then: traducción al español de Panamá

Traducción fan de **Until Then** (Steam) hecha desde el **inglés original** al español de Panamá / Latinoamérica. Reemplaza el idioma "Español" (de España) que trae el juego:

- todos los diálogos (caps. 1 a 10 y epílogos)
- redes sociales, chats, correos, noticias y webs del teléfono
- interfaz y menús

El repo no incluye archivos del juego. El instalador modifica tu propia copia y se puede deshacer.

## Instalación (Linux, versión nativa)

Necesitas Python 3 (viene con casi todas las distros).

```sh
git clone https://github.com/Fxiz1386/until-then-es-pa.git
cd until-then-es-pa
python3 instalar.py
```

Luego en el juego elige el idioma **Español**.

- Si el juego no está en la carpeta de Steam por defecto: `python3 instalar.py --juego "/ruta/a/Until Then"`
- Probar sin cambiar nada: `python3 instalar.py --simular`
- Deshacer: `python3 instalar.py --restaurar`
- Si Steam actualiza o verifica el juego, se pierde la traducción: vuelve a ejecutar `python3 instalar.py`.

El juego debe estar cerrado. El instalador comprueba cada archivo contra el original: si una actualización del juego cambió alguno, lo omite y avisa.

Si el ejecutable trae un intérprete de NixOS (`/nix/store/...`) y por eso el juego no arranca, el instalador también lo arregla y guarda una copia en `UntilThen.x86_64.nix-backup`.

## Contenido

| Ruta | Qué es |
|---|---|
| `instalar.py` | instalador / desinstalador |
| `lib/` | lectura del `.pck` de Godot y de los diálogos compilados (`.inkb`) |
| `datos/dialogos.json` | diálogos traducidos por archivo e índice |
| `datos/refs.json` | mapa interno para reconstruir los `.inkb` |
| `datos/archivos/` | textos del teléfono (JSON) e interfaz ya traducidos |
| `docs/ESTILO.md`, `docs/GLOSARIO.md` | criterios de traducción y glosario |

## Correcciones

Si ves un error, abre un *issue* con el texto que aparece en pantalla y, si puedes, el capítulo o la escena.

Traducción no oficial, sin relación con Polychroma Games ni Maximum Entertainment. Necesitas tener el juego original.
