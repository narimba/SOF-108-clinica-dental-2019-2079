/*
   Datos de DEMOSTRACION: profesionales (todos ficticios).
   Ejecutar despues de FinalClinicaDental.sql. Se puede ejecutar varias veces sin duplicar.
*/
USE FinalClinicaDental;
GO

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

INSERT INTO dbo.Profesionales
    (Nombres, Apellidos, Cedula, Telefono, Correo, Fecha_de_nacimiento, Porcentaje_de_comision)
SELECT v.Nombres, v.Apellidos, v.Cedula, v.Telefono, v.Correo, v.Fecha_de_nacimiento, v.Porcentaje_de_comision
FROM (VALUES
    (N'Laura Patricia', N'Gómez Arias', '00000020011', '8095550201', N'laura.gomez@example.com', '19840512', 40.00),
    (N'Rafael Alberto', N'Núñez Cabrera', '00000020022', '8095550202', N'rafael.nunez@example.com', '19791123', 35.00),
    (N'Sofía Isabel', N'Marte Quezada', '00000020033', '8095550203', N'sofia.marte@example.com', '19910208', 30.00),
    (N'Héctor David', N'Valdez Pimentel', '00000020044', '8095550204', N'hector.valdez@example.com', '19870917', 35.00),
    (N'Paola Michelle', N'Contreras Báez', '00000020055', '8095550205', N'paola.contreras@example.com', '19960604', 25.00)
) AS v (Nombres, Apellidos, Cedula, Telefono, Correo, Fecha_de_nacimiento, Porcentaje_de_comision)
WHERE NOT EXISTS (
    SELECT 1 FROM dbo.Profesionales t
    WHERE t.Correo = v.Correo OR t.Cedula = dbo.CambiarCedula(v.Cedula)
);
GO

SELECT * FROM dbo.Profesionales ORDER BY Apellidos, Nombres;
GO
