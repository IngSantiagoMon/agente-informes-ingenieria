# Agente de informes de ingeniería

Genera automáticamente un **informe de control de calidad del concreto** en Word a partir de un Excel con resultados de ensayos de resistencia a compresión: valida los datos, evalúa el criterio de aceptación de NSR-10 (C.5.6.3.3), crea gráficas y redacta el análisis y las conclusiones con IA (Claude).

Lo que a mano toma de 15 a 30 minutos por informe (copiar datos, calcular promedios, armar gráficas, redactar) se resuelve en **menos de 1 segundo** y con el mismo formato siempre.

![Gráfica de ejemplo](ejemplos/grafica_promedios.png)

## Qué hace

1. **Carga y valida** el archivo (`.xlsx` o `.csv`): columnas obligatorias, fechas, valores numéricos y resistencias positivas.
2. **Analiza** cada mezcla a la edad de diseño (28 días): promedio, desviación estándar, coeficiente de variación, mínimos y porcentaje de ensayos ≥ f'c.
3. **Aplica el criterio de aceptación**:
   - cada promedio de 3 ensayos consecutivos ≥ f'c;
   - ningún ensayo individual por debajo de f'c − 3,5 MPa (f'c ≤ 35 MPa) o de 0,90·f'c (f'c > 35 MPa).
4. **Genera gráficas**: promedio por mezcla frente a f'c y control en el tiempo con promedio móvil y límites.
5. **Redacta** el análisis, las conclusiones y las recomendaciones:
   - con **Claude** (API de Anthropic) si hay una clave configurada;
   - con **redacción por reglas** si no hay clave o la API falla, para que el informe siempre se genere.
6. **Construye el informe .docx**: objeto, criterio, tabla resumen, gráficas, incumplimientos detallados, conclusiones y anexo con todos los resultados.

Ejemplo de salida: [`ejemplos/informe_ejemplo.docx`](ejemplos/informe_ejemplo.docx) (datos ficticios).

## Instalación

```bash
git clone https://github.com/IngSantiagoMon/agente-informes-ingenieria.git
cd agente-informes-ingenieria
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Uso

```bash
# 1. Crear datos de ejemplo (opcional)
python datos/generar_datos_ejemplo.py

# 2. Generar el informe sin IA
python -m agente_informes datos/ensayos_ejemplo.xlsx -o salida/informe.docx --sin-ia

# 3. Generar el informe con redacción por IA
#    (Windows PowerShell: $env:ANTHROPIC_API_KEY="tu_clave")
export ANTHROPIC_API_KEY=tu_clave
python -m agente_informes datos/ensayos_ejemplo.xlsx -o salida/informe.docx \
    --proyecto "Edificio Torre Norte" --autor "Tu nombre"
```

Opciones: `--edad` (edad de diseño en días, por defecto 28), `--proyecto`, `--autor`, `--sin-ia`.

### Formato del Excel

| muestra | elemento | mezcla | fecha_vaciado | edad_dias | fc_especificado_mpa | resistencia_mpa |
|---|---|---|---|---|---|---|
| C21-01-28 | Losa N1 | C21-Losas | 2025-08-04 | 28 | 21 | 25.5 |

## Estructura

```
agente_informes/
├── carga.py      # lectura y validación del Excel/CSV
├── analisis.py   # estadística y criterio de aceptación NSR-10
├── graficas.py   # gráficas con matplotlib
├── redactor.py   # redacción con Claude o por reglas (respaldo)
├── informe.py    # construcción del .docx con python-docx
└── __main__.py   # línea de comandos
datos/            # generador de datos de ejemplo
tests/            # pruebas con pytest
ejemplos/         # informe y gráfica de ejemplo
```

## Pruebas

```bash
pytest -q
```

## Tecnologías

Python · pandas · matplotlib · python-docx · API de Anthropic (Claude) · pytest

## Contexto

Este proyecto reconstruye, con datos ficticios y código nuevo, el tipo de automatización que desarrollé profesionalmente: un agente que genera informes de ingeniería de forma automática y que ahorraba alrededor de 10 minutos por informe.

> Herramienta de apoyo: la evaluación final de la conformidad del concreto corresponde al ingeniero responsable según la norma vigente.

## Autor

**David Santiago Moncayo Basante** — Ingeniero Electrónico, M.Sc. en Ingeniería Electrónica y de Computadores (Universidad de los Andes).
[LinkedIn](https://www.linkedin.com/in/davidsantiagomoncayobasante)
