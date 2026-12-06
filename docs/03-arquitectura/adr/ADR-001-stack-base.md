# ADR-001: Stack base — Django monolito modular con HTMX

- **Estado:** Propuesta (pendiente de aprobación)
- **Fecha:** 2026-12-06

## Contexto

Necesitamos un sistema de gestión de alquileres con panel administrativo, portal de inquilino y reglas de cálculo, mantenido por un equipo pequeño y con una primera entrega de 2 a 3 semanas.

## Decisión

Usar **Django** como único proyecto para el servidor y la interfaz, con **HTMX** para la interactividad y **Tailwind** para el estilo. Los módulos se organizan como apps de Django con fronteras claras (ver 9.2).

## Alternativas consideradas

| Alternativa | Ventaja | Desventaja | Motivo de descarte |
|---|---|---|---|
| Next.js + Supabase | Portales muy interactivos | Dos lenguajes, más piezas, costo mayor | Los portales no son el eje del producto |
| Django + DRF + SPA | Frontend desacoplado | Más trabajo de API y de estado en el cliente | Complejidad sin beneficio para el alcance actual |

## Consecuencias

- Pocas piezas que operar y un solo repositorio.
- Admin, usuarios y permisos vienen con Django.
- Si más adelante hace falta una app móvil o integraciones masivas, se extrae una API (DRF) sobre los mismos servicios de dominio. Eso sería un ADR nuevo.
