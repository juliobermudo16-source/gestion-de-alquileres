# 6. Modelo de dominio

## 6.1 Diagrama de entidades

```mermaid
classDiagram
    class Propietario {
        +id
        +nombre
        +documento
        +datos_cobro
    }
    class Propiedad {
        +id
        +direccion
        +tipo
        +superficie
        +estado
    }
    class Inquilino {
        +id
        +nombre
        +documento
        +contacto
    }
    class Contrato {
        +id
        +fecha_inicio
        +fecha_fin
        +monto_inicial
        +dia_vencimiento
        +porcentaje_ajuste
        +honorarios_pct
        +estado
    }
    class AjusteContrato {
        +id
        +fecha_vigencia
        +importe_anterior
        +importe_nuevo
        +porcentaje_aplicado
    }
    class Cuota {
        +id
        +periodo
        +importe
        +fecha_vencimiento
        +estado
    }
    class Pago {
        +id
        +fecha
        +importe
        +medio
        +numero_operacion
        +estado
    }
    class Gasto {
        +id
        +fecha
        +importe
        +concepto
    }
    class Liquidacion {
        +id
        +periodo
        +total_cobrado
        +total_gastos
        +honorarios
        +neto
        +estado
    }
    class Reclamo {
        +id
        +descripcion
        +estado
    }
    class Documento {
        +id
        +tipo
        +ruta_privada
    }
    class Usuario {
        +id
        +correo
        +rol
    }
    class EventoAuditoria {
        +id
        +usuario
        +accion
        +entidad
        +valor_anterior
        +valor_nuevo
        +fecha
    }

    Propietario "1" -- "0..*" Propiedad : posee
    Propiedad "1" -- "0..*" Contrato : se alquila por
    Inquilino "1" -- "0..*" Contrato : firma
    Contrato "1" -- "0..*" AjusteContrato : tiene
    Contrato "1" -- "0..*" Cuota : genera
    Cuota "1" -- "0..*" Pago : se cancela con
    Propiedad "1" -- "0..*" Gasto : registra
    Propietario "1" -- "0..*" Liquidacion : recibe
    Propiedad "1" -- "0..*" Reclamo : origina
    Contrato "1" -- "0..*" Documento : adjunta
    Usuario "0..1" -- "0..1" Inquilino : accede como
    Usuario "0..1" -- "0..1" Propietario : accede como
```

## 6.2 Descripción de entidades

| Entidad | Responsabilidad | Reglas clave |
|---|---|---|
| Propietario | Dueño de una o más propiedades | Puede tener cero o más propiedades |
| Propiedad | Inmueble que se alquila | Solo un contrato vigente a la vez (RN-01) |
| Inquilino | Persona que firma contratos | Un documento activo por inquilino (RF-03) |
| Contrato | Condiciones de alquiler | Fechas, monto inicial, día de vencimiento, porcentaje de ajuste, honorarios |
| AjusteContrato | Historial de cambios de importe | Inmutable; cada cambio crea un registro nuevo (RN-05) |
| Cuota | Obligación mensual del inquilino | Una por contrato y período (RF-07); estado derivado de sus pagos |
| Pago | Dinero recibido | Nace como `reportado` al subir un comprobante y solo afecta el saldo al confirmarse. Puede cubrir una o más cuotas; se anula, no se borra (RF-16) |
| Gasto | Costo imputable a una propiedad | Descuenta en la liquidación del período de imputación |
| Liquidación | Resultado mensual para el propietario | Se aprueba antes de publicarse; inmutable tras aprobación (RN-06) |
| Reclamo | Solicitud de mantenimiento | Estados: nuevo, en curso, resuelto, cerrado |
| Documento | Archivo privado asociado a un contrato o inquilino | Se accede solo con URL firmada (RNF-10) |
| Usuario | Credencial y rol de acceso | Un rol por usuario en la primera versión |
| EventoAuditoria | Registro de cambios | Solo inserción (RNF-14, RF-30) |

## 6.3 Estados

**Cuota:** `pendiente` → `parcial` → `pagada`; `pendiente` o `parcial` → `vencida` al cruzar el vencimiento. Una cuota `vencida` puede pasar a `parcial` o `pagada` si recibe pagos.

**Contrato:** `borrador` → `vigente` → `finalizado` / `rescindido`.

**Liquidación:** `borrador` → `aprobada` → `publicada`. Una liquidación aprobada no se modifica: las correcciones van en la siguiente.

**Reclamo:** `nuevo` → `en_curso` → `resuelto` → `cerrado`.

**Pago:** `reportado` → `confirmado` o `rechazado`; `confirmado` → `anulado` (RN-07). Un pago `reportado` o `rechazado` no modifica saldos (RN-12).
