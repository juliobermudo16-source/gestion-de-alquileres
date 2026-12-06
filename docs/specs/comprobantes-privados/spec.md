# Spec: Documentos privados y comprobantes de pago

- **Estado:** Aprobado (2026-12-06, el usuario eligió continuar con esta funcionalidad)
- **Requisitos:** RF-06, RF-12, RNF-10
- **Reglas:** RN-09, RN-12
- **Casos de uso:** UC-07, UC-18
- **Decisiones:** ADR-006 (almacenamiento privado en Cloudflare R2 al desplegar); en local se usa una carpeta privado fuera de la web, detrás de la misma interfaz

## Problema

El inquilino transfiere y necesita adjuntar el comprobante para que el operador lo valide. Hoy el reporte no tiene archivo. Los contratos y los DNI también deben guardarse, pero solo personas autorizadas pueden verlos.

## Comportamiento

- **Almacenamiento privado:** los archivos se guardan en una carpeta que no está servida por la web. No hay URL pública.
- **Tipos y tamaño:** se aceptan PDF, PNG y JPEG de hasta 5 MB. El tipo se verifica por el contenido del archivo, no por la extensión.
- **Comprobante de pago (RF-12):** al reportar una transferencia, el inquilino **debe** adjuntar el comprobante. El archivo queda vinculado al pago reportado. Si el archivo no es válido, no se crea el pago.
- **Descarga:** el sistema entrega una URL firmada que vence a los 5 minutos (RNF-10). Al abrirla, se vuelve a verificar la sesión y la autorización.
- **Quién descarga:** el staff, y el inquilino dueño del contrato o del pago. Los demás reciben 404, para no revelar que el documento existe.

## Criterios de aceptación

- [x] **CA-A01** Un archivo guardado queda dentro de la carpeta privada, no en la carpeta pública de medios.
- [x] **CA-A02** Se aceptan PDF, PNG y JPEG verificados por su contenido. Un archivo con otra extensión o contenido distinto se rechaza.
- [x] **CA-A03** Un archivo mayor a 5 MB se rechaza.
- [x] **CA-A04** El inquilino dueño descarga su documento con una URL firmada vigente.
- [x] **CA-A05** Una URL firmada vencida (más de 5 minutos) responde 404.
- [x] **CA-A06** Un inquilino que no es dueño recibe 404.
- [x] **CA-A07** Sin sesión, la descarga redirige a la pantalla de ingreso.
- [x] **CA-A08** Una URL con la firma alterada responde 404.
- [x] **CA-A09** El staff descarga cualquier documento.
- [x] **CA-A10** Reportar una transferencia sin comprobante se rechaza y no crea pago. Con comprobante válido, crea el pago y el documento vinculado (RF-12).
- [x] **CA-A11** "Mis pagos" muestra un enlace "Ver comprobante" en cada pago que tiene comprobante. El enlace es una URL firmada que el inquilino dueño puede abrir. Un pago sin comprobante no muestra enlace.

## Cambio respecto a la spec del portal

- CA-I05 de [portal del inquilino](../portal-inquilino/spec.md) ahora incluye el comprobante adjunto. Las pruebas del portal se actualizan en la misma entrega.

## Fuera de alcance

- Subir contratos y DNI desde la interfaz del operador (la carga por admin ya está disponible; la pantalla se rediseña con Stitch).
- Cifrado en reposo adicional al del proveedor de almacenamiento.
- Copia de seguridad de los archivos (RNF-05 cubre solo la base de datos).

## Preguntas abiertas

- PA-16: ¿La vigencia de la URL firmada de 5 minutos alcanza para el operador que descarga el comprobante desde una conexión lenta? Si no alcanza, se sube a 10 minutos, dentro de RNF-10 solo si se cambia el requisito.
