USE DentalClinicaDB;
GO

DECLARE @ID_Profesional INT = 1; -- Cambia 1 por el ID del profesional que se quiere consultar
DECLARE @Fecha_Inicio   DATETIME2 = '2026-11-01 00:00:00';
DECLARE @Fecha_Fin      DATETIME2 = '2026-11-30 23:59:59';

-- 1. Detalle de cada servicio realizado y lo que gana el profesional por cada uno
SELECT
    pr.ID_profesional,
    pr.Nombres + N' ' + pr.Apellidos AS Profesional,
    sr.Fecha_realizacion,
    s.Nombre AS Servicio,
    f.ID_Factura,
    f.Estado AS Estado_Factura,
    df.Precio_aplicado AS Monto_Facturado,
    sr.Porcentaje_comision,
    CAST(df.Precio_aplicado * (sr.Porcentaje_comision / 100.0) AS DECIMAL(10,2)) AS Ganancia_Servicio
FROM dbo.Servicios_realizados sr
INNER JOIN dbo.Profesionales pr ON sr.ID_profesional = pr.ID_profesional
INNER JOIN dbo.Servicios s ON sr.ID_servicio = s.ID_servicio
INNER JOIN dbo.Detalle_factura df ON sr.ID_Servicios_realizados = df.ID_Servicios_realizados
INNER JOIN dbo.Facturas f ON df.ID_Factura = f.ID_Factura
WHERE sr.ID_profesional = @ID_Profesional
  AND sr.Activo = 1
  AND f.Estado = 'Pagada'
  AND sr.Fecha_realizacion BETWEEN @Fecha_Inicio AND @Fecha_Fin
ORDER BY sr.Fecha_realizacion;

-- 2. Total ganado por el profesional en todo el período
SELECT
    pr.ID_profesional,
    pr.Nombres + N' ' + pr.Apellidos AS Profesional,
    @Fecha_Inicio AS Desde,
    @Fecha_Fin AS Hasta,
    COUNT(sr.ID_Servicios_realizados) AS Servicios_Cobrados,
    SUM(df.Precio_aplicado) AS Total_Facturado_Pagado,
    CAST(SUM(df.Precio_aplicado * (sr.Porcentaje_comision / 100.0)) AS DECIMAL(10,2)) AS Total_A_Pagar
FROM dbo.Servicios_realizados sr
INNER JOIN dbo.Profesionales pr ON sr.ID_profesional = pr.ID_profesional
INNER JOIN dbo.Detalle_factura df ON sr.ID_Servicios_realizados = df.ID_Servicios_realizados
INNER JOIN dbo.Facturas f ON df.ID_Factura = f.ID_Factura
WHERE sr.ID_profesional = @ID_Profesional
  AND sr.Activo = 1
  AND f.Estado = 'Pagada'
  AND sr.Fecha_realizacion BETWEEN @Fecha_Inicio AND @Fecha_Fin
GROUP BY pr.ID_profesional, pr.Nombres, pr.Apellidos;
GO