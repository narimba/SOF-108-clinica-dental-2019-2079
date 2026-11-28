USE DentalClinicaDB;
GO

-- INSERTAR PACIENTES (probando formato automático de cédula y teléfono)
INSERT INTO Pacientes (Nombres, Apellidos, Cedula, Telefono, Correo, Fecha_de_nacimiento)
VALUES
    (N'María', N'Gómez', '00112345671', '8095551111', N'maria.gomez@correo.com', '1995-04-12'),
    (N'Carlos', N'Pérez', '40298765432', '8295552222', N'carlos.perez@correo.com', '1988-09-23'),
    (N'Lucía', N'Martínez', '00145678912', '8495553333', N'lucia.martinez@correo.com', '2001-01-15');

SELECT * FROM Pacientes
GO

-- INSERTAR PROFESIONALES (con porcentaje de comisión)
INSERT INTO Profesionales (Nombres, Apellidos, Cedula, Telefono, Correo, Fecha_de_nacimiento, Porcentaje_de_comision, Activo)
VALUES
    (N'Dra. Ana', N'Rodríguez', '00111122233', '8095554444', N'ana.rodriguez@clinica.com', '1985-06-10', 30.00, 1),
    (N'Dr. José', N'Sánchez', '40233344455', '8295555555', N'jose.sanchez@clinica.com', '1990-11-05', 35.00, 1);

SELECT * FROM Profesionales
GO

-- INSERTAR CATÁLOGO DE SERVICIOS
INSERT INTO Servicios (Nombre, Precio, Disponible)
VALUES
    (N'Limpieza dental', 2000.00, 1),
    (N'Extracción simple', 3000.00, 1),
    (N'Resina / Empaste', 2500.00, 1),
    (N'Blanqueamiento dental', 6500.00, 1),
    (N'Endodoncia', 8000.00, 0); -- No disponible por ahora


SELECT * FROM Servicios
GO

-- INSERTAR CITAS
-- Cita 1: Atendida (para registrar servicios y generar factura)
INSERT INTO Citas (ID_paciente, ID_profesional, Fecha_y_hora, Estado, Comentario)
VALUES
    (1, 1, '2026-11-10 09:00:00', 'Atendida', N'Revisión general y limpieza'),
    (2, 1, '2026-11-12 10:30:00', 'Programada', N'Control de rutina'),
    (3, 2, '2026-11-14 14:00:00', 'Atendida', N'Molestia en molar inferior');

SELECT * FROM Citas
GO

-- 5. REGISTRAR SERVICIOS REALIZADOS (solo en citas 'Atendidas' y activas)
-- En la Cita 1 (Dra. Ana, ID_profesional = 1) registramos dos servicios: Limpieza (2000) y Extracción (3000)
INSERT INTO Servicios_realizados (ID_cita, ID_servicio, ID_profesional, Fecha_realizacion, Precio_cobrado, Porcentaje_comision, Comentario)
VALUES
    (1, 15, 1, '2026-11-10 09:15:00', 2000.00, 30.00, N'Limpieza completa sin complicaciones'),
    (1, 16, 1, '2026-11-10 09:45:00', 3000.00, 30.00, N'Extracción de premolar'),
    (3, 17, 2, '2026-11-14 14:20:00', 2500.00, 35.00, N'Restauración con resina estética');

SELECT * FROM Servicios_realizados
GO

-- 6. GENERAR FACTURA
EXEC dbo.sp_generar_factura @ID_cita = 1;
EXEC dbo.sp_generar_factura @ID_cita = 3;
GO

SELECT * FROM Facturas

-- Marcar la Factura 1 como 'Pagada' para probar el cálculo de pagos al profesional
UPDATE Facturas
SET Estado = 'Pagada'
WHERE ID_Factura = 1;
GO

SELECT * FROM Detalle_factura