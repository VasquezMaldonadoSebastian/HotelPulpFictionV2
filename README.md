# PulpFiction 2.0 — Dashboard de Boletas Electrónicas

[![Streamlit App](https://img.shields.io/badge/Demo-Online-FF4B4B?logo=streamlit)](https://hotelpulpfictionv2dashboard.streamlit.app)
[![GitHub](https://img.shields.io/badge/Repo-181717?logo=github)](https://github.com/VasquezMaldonadoSebastian/HotelPulpFictionV2)
[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Dashboard analítico orientado a la detección y corrección de errores en IVA declarado sobre boletas electrónicas. Construido sobre 10,000 registros que replican la estructura real del sistema Transbank chileno, con foco en conciliación fiscal y análisis de medios de pago.

---

## Contexto del Problema

Un error en el sistema de ventas registró el IVA duplicado durante un período prolongado, distorsionando las declaraciones mensuales ante el Servicio de Impuestos Internos (SII).

El proceso manual — descargar boletas una por una desde Transbank, consolidar en Excel, calcular diferencias — tomaba días y era propenso a errores. Se necesitaba automatizar la extracción, estandarizar el análisis y centralizar la información para poder comparar el IVA real contra el declarado.

En los datos sintéticos el incidente se simula así: **durante el verano 2024–25 (diciembre a marzo), las ventas pagadas con tarjeta de crédito y débito registraron el IVA dos veces**. El efectivo nunca se vio afectado y los demás veranos cuadran.

Este proyecto implementa la primera etapa de esa solución: **un pipeline de recopilación y análisis que transforma datos crudos de boletas electrónicas en un dashboard interactivo**, listo para escalar hacia conciliación fiscal y generación de reportes SII.

---

## Demo en Vivo

[https://hotelpulpfictionv2dashboard.streamlit.app](https://hotelpulpfictionv2dashboard.streamlit.app)

### Vistas del Dashboard

| [→ Dashboard en vivo](https://hotelpulpfictionv2dashboard.streamlit.app) |
|:---:|
| ![Conciliación IVA](assets/dashboard-iva.png) |
| **Conciliación IVA:** resumen ejecutivo, cronología del error, IVA correcto vs declarado por mes, exceso por medio de pago y conciliación mensual |
| ![Ventas y medios de pago](assets/dashboard-ventas.png) |
| **Ventas y medios de pago:** ventas netas mensuales, mezcla de pagos, actividad por día y hora, marcas de tarjeta y propinas |

---

## Resultados Clave

| Métrica               | Valor                        |
|-----------------------|:----------------------------:|
| Total facturado       | **$887 MM**                  |
| Registros procesados  | **10,000**                   |
| Período               | Ene 2024 → Jun 2026 (30 m)   |
| IVA correcto (19%)    | **$132.7 MM**                |
| IVA declarado en exceso | **$17.5 MM** (dic 2024 – mar 2025, pagos con tarjeta) |
| Propinas              | $10,358 prom. (54.9% boletas)|
| Validación            | 165 horas inválidas (`HH:60`) corregidas en la migración 001 |

---

## Pipeline

```
Transbank ──► Extracción ──► Transformación ──► Carga ──► Dashboard
(simulado)     (automática)    (estandarización)  (SQLite)   (Streamlit)
```

El flujo replica el proceso real: los datos se extraen desde el sistema transaccional, se normalizan a un esquema uniforme de 28 columnas, se validan contra 13 reglas de integridad, y se cargan en una base de datos consumida directamente por el dashboard.

---

## Dashboard — Secciones

| Vista               | Descripción                                              |
|---------------------|----------------------------------------------------------|
| Conciliación IVA    | Resumen ejecutivo, cronología del error, IVA correcto vs declarado, exceso por medio de pago, conciliación mensual |
| Ventas y medios de pago | Ventas netas mensuales, mezcla de pagos, actividad por día y hora, marcas de tarjeta, propinas |
| Detalle de boletas  | Tabla buscable por N° de boleta con IVA correcto, declarado, diferencia y estado |

Filtros globales: rango de fechas, tipo de pago y marca de tarjeta.

---

## Stack Tecnológico

| Tecnología   | Propósito                     |
|--------------|-------------------------------|
| Python 3.11  | Lenguaje principal            |
| Streamlit    | Framework de dashboard        |
| Plotly       | Gráficos interactivos         |
| Pandas       | Transformaciones y agregaciones|
| SQLite       | Base de datos analítica       |

---

## Inicio Rápido

```bash
git clone https://github.com/VasquezMaldonadoSebastian/HotelPulpFictionV2.git
cd HotelPulpFictionV2
pip install -r requirements.txt
streamlit run dashboard/app.py
```

La base de datos precargada está incluida. No requiere generar datos ni configurar conexiones.

---

## Estructura del Proyecto

```
pulp-fiction-v2/
├── assets/
│   ├── dashboard-iva.png       # Captura vista Conciliación IVA
│   └── dashboard-ventas.png    # Captura vista Ventas y medios de pago
├── dashboard/
│   └── app.py                  # Dashboard Streamlit (3 vistas)
├── data/
│   ├── migrations/
│   │   └── 001_iva_declarado.sql  # IVA declarado (error simulado) + corrección de horas
│   ├── schema.sql              # Esquema de base de datos
│   └── pulp-fiction-v2.db      # Datos precargados (10,000 registros)
├── requirements.txt
└── README.md
```

---

## Notas

> Los datos incluidos son 100% sintéticos. Este proyecto demuestra el modelo de datos, el pipeline analítico y las visualizaciones necesarias para la conciliación de IVA en boletas electrónicas chilenas. En un entorno real, los datos provendrían de la descarga automatizada desde Transbank y contendrían información fiscal real protegida por secreto tributario.

El alcance de este proyecto cubre desde la recepción de datos crudos hasta el dashboard analítico. La etapa de comparación contra declaraciones SII y generación de reportes formales queda fuera del alcance actual.

---

## Licencia

MIT — Libre para usar, modificar y compartir.
