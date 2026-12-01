/*
   Datos de DEMOSTRACION: pacientes (todos ficticios).
   Ejecutar despues de FinalClinicaDental.sql. Se puede ejecutar varias veces sin duplicar.
*/
USE FinalClinicaDental;
GO

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

INSERT INTO dbo.Pacientes
    (Nombres, Apellidos, Cedula, Telefono, Correo, Fecha_de_nacimiento)
SELECT v.Nombres, v.Apellidos, v.Cedula, v.Telefono, v.Correo, v.Fecha_de_nacimiento
FROM (VALUES
    (N'María Fernanda', N'Rodríguez Peña', '00000010011', '8095550101', N'maria.rodriguez@example.com', '19900315'),
    (N'José Luis', N'Martínez Cruz', '00000010022', '8095550102', N'jose.martinez@example.com', '19850722'),
    (N'Ana Gabriela', N'Santos Reyes', '00000010033', '8095550103', N'ana.santos@example.com', '19981104'),
    (N'Carlos Manuel', N'Jiménez Díaz', '00000010044', '8095550104', N'carlos.jimenez@example.com', '19760130'),
    (N'Luisa Elena', N'Fernández Mota', '00000010055', '8095550105', N'luisa.fernandez@example.com', '20010618')
) AS v (Nombres, Apellidos, Cedula, Telefono, Correo, Fecha_de_nacimiento)
WHERE NOT EXISTS (
    SELECT 1 FROM dbo.Pacientes t
    WHERE t.Correo = v.Correo OR t.Cedula = dbo.CambiarCedula(v.Cedula)
);
GO

SELECT * FROM dbo.Pacientes ORDER BY Apellidos, Nombres;
GO
