# ADR-007: PDF con reportlab en lugar de WeasyPrint

- **Estado:** Aprobada (2026-12-06)
- **Reemplaza:** la fila de PDF con WeasyPrint en [ADR-006](ADR-006-servicios-gratuitos.md) y en la [arquitectura de alto nivel](../01-arquitectura-alto-nivel.md)

## Contexto

WeasyPrint necesita las librerías nativas de GTK (Pango, cairo, gobject). En Windows no se instalan con `pip`: hay que instalar un runtime aparte. En local, eso bloquea a quien desarrolla; en Render, obliga a un paquete de sistema que no se controla desde el repositorio.

## Decisión

Usar **reportlab** (BSD, gratuito, solo Python). Genera el PDF sin dependencias nativas y funciona igual en Windows, en Linux y en Render.

## Consecuencias

- Los PDF se dibujan con coordenadas y plantillas de reportlab, no con HTML y CSS. Es más trabajo por cada diseño nuevo, pero el resultado es estable.
- Se agrega `reportlab` a `requirements.txt`. `pypdf` queda en `requirements-dev.txt` solo para leer el PDF en las pruebas.
- Si en el futuro se necesita HTML a PDF con diseño complejo, se puede reconsiderar WeasyPrint en un contenedor con sus dependencias.

## Alternativas descartadas

- **WeasyPrint:** requiere GTK en Windows y paquetes de sistema en Render.
- **Generar HTML y pedir al navegador que imprima:** no sirve para un documento que se archiva o se envía.
