/*
   Consultas obligatorias del trabajo final (SOF-108).
   Ejecutar despues de todos los scripts de creacion y carga de datos.
*/
USE FinalClinicaDental;
GO

-- 1. CATALOGO DE SERVICIOS (nombre, precio y disponibilidad) --
SELECT Nombre,
       Precio AS [Precio (RD$)],
       CASE Disponible WHEN 1 THEN N'Sí' ELSE N'No' END AS Disponible
FROM dbo.Servicios
ORDER BY Nombre;
GO

-- 2. AGENDA POR PROFESIONAL (NULL = todos; cambiar por un ID_profesional para uno solo) --
DECLARE @ID_profesional INT = NULL;

SELECT pr.Nombres + N' ' + pr.Apellidos AS Profesional,
       FORMAT(c.Fecha_y_hora, 'yyyy-MM-dd HH:mm') AS [Fecha y hora],
       pa.Nombres + N' ' + pa.Apellidos AS Paciente,
       c.Estado,
       c.Comentario
FROM dbo.Citas c
INNER JOIN dbo.Profesionales pr ON pr.ID_profesional = c.ID_profesional
INNER JOIN dbo.Pacientes pa ON pa.ID_paciente = c.ID_paciente
WHERE c.Activo = 1
  AND (@ID_profesional IS NULL OR c.ID_profesional = @ID_profesional)
ORDER BY Profesional, c.Fecha_y_hora;
GO

-- 3. DETALLE DE UNA FACTURA (cambiar @ID_Factura) --
DECLARE @ID_Factura INT = 1;

SELECT pa.Nombres + N' ' + pa.Apellidos AS Paciente,
       s.Nombre AS Servicio,
       pr.Nombres + N' ' + pr.Apellidos AS [Realizado por],
       CAST(sr.Fecha_realizacion AS DATE) AS Fecha,
       df.Precio_aplicado AS [Precio aplicado],
       f.Total,
       f.Estado
FROM dbo.Facturas f
INNER JOIN dbo.Pacientes pa ON pa.ID_paciente = f.ID_paciente
INNER JOIN dbo.Detalle_factura df ON df.ID_Factura = f.ID_Factura
INNER JOIN dbo.Servicios_realizados sr ON sr.ID_Servicios_realizados = df.ID_Servicios_realizados
INNER JOIN dbo.Servicios s ON s.ID_servicio = sr.ID_servicio
INNER JOIN dbo.Profesionales pr ON pr.ID_profesional = sr.ID_profesional
WHERE f.ID_Factura = @ID_Factura
ORDER BY df.ID_Detalle;
GO

-- 4. TOTAL A PAGAR POR PROFESIONAL EN UN PERIODO --
-- Regla: Precio facturado x Porcentaje de comision / 100, solo facturas Pagada.
DECLARE @Desde DATE = '20261101';
DECLARE @Hasta DATE = '20261130';

-- 4a. Resumen por profesional --
SELECT Profesional,
       COUNT(*) AS Servicios,
       SUM(Precio_facturado) AS [Total facturado (RD$)],
       SUM(Monto_a_pagar) AS [Total a pagar (RD$)]
FROM dbo.vw_pagos_profesionales
WHERE Fecha_realizacion >= @Desde AND Fecha_realizacion < DATEADD(DAY, 1, @Hasta)
GROUP BY ID_profesional, Profesional
ORDER BY Profesional;

-- 4b. Detalle por servicio --
SELECT Profesional, CAST(Fecha_realizacion AS DATE) AS Fecha, Servicio, ID_Factura,
       Precio_facturado, Porcentaje_comision, Monto_a_pagar
FROM dbo.vw_pagos_profesionales
WHERE Fecha_realizacion >= @Desde AND Fecha_realizacion < DATEADD(DAY, 1, @Hasta)
ORDER BY Profesional, Fecha_realizacion;
GO

-- PRUEBAS DE VALIDACION (cada una debe ser rechazada; ejecutar una por una) --
-- A) Segunda cita del mismo profesional en la misma fecha y hora (error de Citas_horario_profesional):
-- INSERT INTO dbo.Citas (ID_paciente, ID_profesional, Fecha_y_hora) SELECT TOP 1 ID_paciente, ID_profesional, Fecha_y_hora FROM dbo.Citas WHERE Estado = 'Programada';
-- B) Facturar otra vez un servicio ya facturado (error de UX_Detalle_servicio_vigente):
-- INSERT INTO dbo.Detalle_factura (ID_Factura, ID_Servicios_realizados, Precio_aplicado) SELECT TOP 1 ID_Factura, ID_Servicios_realizados, Precio_aplicado FROM dbo.Detalle_factura;
-- C) Registrar un servicio en una cita que no esta atendida:
-- INSERT INTO dbo.Servicios_realizados (ID_cita, ID_servicio, ID_profesional, Precio_cobrado, Porcentaje_comision) SELECT TOP 1 c.ID_cita, 1, c.ID_profesional, 800, 30 FROM dbo.Citas c WHERE c.Estado = 'Programada';
