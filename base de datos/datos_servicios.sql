/*
   Datos de DEMOSTRACION: catalogo de servicios (todos ficticios).
   Ejecutar despues de FinalClinicaDental.sql. Se puede ejecutar varias veces sin duplicar.
   Los precios (RD$) son de ejemplo.
*/
USE FinalClinicaDental;
GO

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

INSERT INTO dbo.Servicios (Nombre, Precio)
SELECT v.Nombre, v.Precio
FROM (VALUES
    (N'Consulta y evaluación', 800.00),
    (N'Limpieza dental', 1500.00),
    (N'Empaste de resina', 2000.00),
    (N'Extracción simple', 1800.00),
    (N'Blanqueamiento dental', 6500.00)
) AS v (Nombre, Precio)
WHERE NOT EXISTS (SELECT 1 FROM dbo.Servicios s WHERE s.Nombre = v.Nombre);
GO

SELECT * FROM dbo.Servicios ORDER BY Nombre;
GO
