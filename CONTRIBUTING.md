# Cómo trabajamos

Tres herramientas, cada una con un uso:

- El **issue** dice qué hay que hacer.
- El **tablero** muestra en qué va cada uno.
- El **pull request** (PR) es la entrega.

¿Qué te toca esta semana? Mira [`tareas/sprint-1-cierre.md`](tareas/sprint-1-cierre.md).

## 1. Issues: una pieza, un issue

- Cada pieza del sprint tiene un issue con la etiqueta `pieza` y la del sprint (`sprint-1`, `sprint-2`...). Dice qué construir, el archivo, el contrato y **cuándo está hecho**.
- El issue tiene un responsable. Si no puedes con tu pieza, avísalo en el issue o en el grupo **antes** del viernes.
- Las dudas sobre una pieza van como comentario en su issue, así la respuesta queda para todos.
- Si encuentras un error en algo que no es tuyo, abre un issue nuevo explicando qué pasa y cómo reproducirlo.
- Las preguntas reales sobre la normativa van con la plantilla «Pregunta» (etiqueta `pregunta`).

## 2. Tablero: en qué va cada uno

Tablero: https://github.com/users/Mr-Percival/projects/1 (también en la pestaña *Projects* del repositorio). Si lo ves como tabla, cámbialo a columnas en *View 1* → *Layout* → *Board*.

| Columna | Quién mueve la tarjeta | Cuándo |
|---|---|---|
| Por hacer | Nicolás | Al abrir el sprint |
| En curso | Tú | Cuando empiezas a trabajar |
| En revisión | Tú | Cuando abres el PR |
| Hecho | Automático | Cuando se une el PR que cierra el issue |

Para mover una tarjeta, arrástrala de columna (o abre el issue y cambia *Status* en el panel derecho, sección *Projects*). Si no te deja, es porque aún no tienes acceso: muévela cuando te unas o avisa en tu issue.

## 3. Pull requests: así se entrega

Nada entra a `main` sin PR. Lo que no está en `main` el viernes a las 8 p. m. no cuenta.

### Paso 1. Tu copia de trabajo (una sola vez)

**Si eres colaborador del repositorio** (aceptaste la invitación que llegó a tu correo):

```bash
git clone https://github.com/Mr-Percival/rag-legal-unal.git
cd rag-legal-unal
```

**Si no eres colaborador:** en GitHub, botón **Fork** (arriba a la derecha) → *Create fork*. Eso crea una copia en tu cuenta. Luego:

```bash
git clone https://github.com/<tu-usuario>/rag-legal-unal.git
cd rag-legal-unal
git remote add upstream https://github.com/Mr-Percival/rag-legal-unal.git
```

Comprueba que todo corre (Python 3.11 o superior):

```bash
pip install -r requirements.txt
python evaluar.py rag.buscar_simple
```

### Paso 2. Una rama por pieza

```bash
git checkout main
git pull                    # si trabajas desde un fork: git pull upstream main
git checkout -b <tu-nombre>/<pieza>      # por ejemplo: kelineth/bm25
```

No trabajes directo sobre `main`.

### Paso 3. Trabaja, prueba y mide

- Crea o edita **solo los archivos de tu pieza**. Si necesitas cambiar algo común (`rag/datos.py`, `evaluar.py`, `requirements.txt`), dilo en el PR.
- Si usas una librería nueva, agrégala a `requirements.txt`.
- Escribe al menos una prueba en `tests/test_<tu_pieza>.py`.
- Si tu pieza busca: `python evaluar.py rag.<tu_modulo>` debe superar a `rag.buscar_simple`. Con `--fallos` ves qué preguntas falla.

Guarda tu avance seguido:

```bash
git add rag/buscar_bm25.py tests/test_buscar_bm25.py
git commit -m "BM25: primera versión, recall@5 = 41,4 %"
git push -u origin <tu-nombre>/<pieza>
```

### Paso 4. Abre el PR

1. Al hacer `push`, GitHub muestra un botón amarillo **Compare & pull request** en la página del repositorio. Si no aparece: pestaña *Pull requests* → *New pull request* → escoge tu rama (o tu fork) como origen y `main` de `Mr-Percival/rag-legal-unal` como destino.
2. Llena la plantilla: qué pieza es, tu número, cómo se corre y notas. Deja `Closes #<número de tu issue>` arriba (en inglés: GitHub no reconoce «Cierra»); así el issue se cierra solo cuando se una el PR.
3. Mueve tu tarjeta a *En revisión*.

Puedes abrir el PR antes de terminar, como **borrador** (*Create draft pull request*), para pedir opinión a mitad de camino.

### Paso 5. Revisión y unión

- Nicolás (u otro integrante) revisa, comenta y aprueba.
- Si piden cambios, haz los cambios en la misma rama, `commit` y `push`: el PR se actualiza solo. No abras otro PR.
- Cuando se une, el issue se cierra y la tarjeta pasa a *Hecho*. Después puedes borrar la rama.

### Si `main` cambió mientras trabajabas

```bash
git checkout main && git pull            # en fork: git pull upstream main
git checkout <tu-rama>
git merge main
```

Si hay conflictos, git marca las líneas en los archivos; resuélvelas, `git add`, `git commit` y `git push`. Si te trabas, pregunta en tu issue.

## 4. Reglas cortas

- Un PR por pieza, pequeño y con al menos una prueba.
- Sin llaves de API, datos personales ni material con derechos de autor: el repositorio es público. Las llaves van en variables de entorno (por ejemplo `GEMINI_API_KEY`).
- No subas archivos pesados generados (modelos, vectores, cachés): se recalculan al correr.
- Puedes programar con IA. Dilo en el PR y entiende cada línea: el viernes la explicas tú.
- Las decisiones importantes del proyecto quedan en [`decisiones.md`](decisiones.md).

## 5. El viernes

Cada uno muestra su pieza corriendo y su número en 5 minutos, desde `main`. Se muestran código y números, no diapositivas.

## Si te trabas

Veinte minutos por tu cuenta; después, comentario en tu issue o mensaje al grupo de WhatsApp.
