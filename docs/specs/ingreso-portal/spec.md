# Spec: Pantalla de inicio de sesión

- **Estado:** Aprobado (2026-12-06, el usuario pidió implementar el diseño de Stitch "Portal Login Inmobiliario Perú")
- **Requisitos:** RF-28 (parte de acceso), RNF-07, RNF-08
- **Reglas:** RN-08
- **Diseño de referencia:** Stitch, proyecto `projects/15177369258512417273` ("Portal Login Inmobiliario Perú"), pantalla "Inicio de sesión — RentaAndes"

## Problema

La pantalla de ingreso de Django es funcional pero no tiene el diseño aprobado. Hay que aplicar el diseño de Stitch sin copiar partes de prototipo que harían inseguro o engañoso el acceso.

## Comportamiento

- Un solo formulario para administrador, operador e inquilino. El sistema decide a dónde va cada usuario según sus permisos; la pantalla no tiene selector de rol.
- Campos: usuario y contraseña, con botón para mostrar u ocultar la contraseña.
- Si las credenciales no coinciden, la pantalla muestra un mensaje general, sin decir cuál campo falló.
- Al ingresar bien, el usuario va a su pantalla inicial (`/portal/`).
- Mantiene la protección CSRF del formulario.

## Criterios de aceptación

- [x] **CA-N01** La pantalla muestra campos de usuario y contraseña y botón "Ingresar". La contraseña no viene precargada.
- [x] **CA-N02** Con credenciales incorrectas se muestra un mensaje general y no se entra.
- [x] **CA-N03** Con credenciales correctas se redirige a `/portal/`.
- [x] **CA-N04** La pantalla no incluye selector de rol, accesos directos a otras pantallas ni la casilla anti-bots de prototipo.
- [x] **CA-N05** El formulario incluye el token CSRF.

## Fuera de alcance

- Verificación anti-bots real (Turnstile): se agrega al desplegar en Cloudflare (ver comprobantes y portal).
- Enlace "Recuperar acceso": no se muestra hasta implementar la recuperación (RF-28).
- Inicio de sesión con correo: hoy Django autentica con usuario. Ver PA-17.

## Preguntas abiertas

- PA-17: el diseño pide correo electrónico, pero los usuarios se crean con nombre de usuario. ¿Se permite ingresar con correo? Si sí, hay que agregar un backend que busque el usuario por correo.
