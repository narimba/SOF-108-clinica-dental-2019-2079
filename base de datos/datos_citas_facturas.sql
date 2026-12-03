/*
   Datos de DEMOSTRACION: citas, servicios realizados y facturas (todos ficticios).
   Ejecutar DESPUES de datos_pacientes.sql, datos_profesionales.sql y datos_servicios.sql.
   Solo carga datos si la tabla Citas esta vacia.
*/
USE FinalClinicaDental;
GO

IF NOT EXISTS (SELECT 1 FROM dbo.Citas)
BEGIN
    DECLARE @maria  INT = (SELECT ID_paciente FROM dbo.Pacientes WHERE Correo = N'maria.rodriguez@example.com');
    DECLARE @jose   INT = (SELECT ID_paciente FROM dbo.Pacientes WHERE Correo = N'jose.martinez@example.com');
    DECLARE @ana    INT = (SELECT ID_paciente FROM dbo.Pacientes WHERE Correo = N'ana.santos@example.com');
    DECLARE @carlos INT = (SELECT ID_paciente FROM dbo.Pacientes WHERE Correo = N'carlos.jimenez@example.com');
    DECLARE @luisa  INT = (SELECT ID_paciente FROM dbo.Pacientes WHERE Correo = N'luisa.fernandez@example.com');

    DECLARE @laura  INT = (SELECT ID_profesional FROM dbo.Profesionales WHERE Correo = N'laura.gomez@example.com');
    DECLARE @rafael INT = (SELECT ID_profesional FROM dbo.Profesionales WHERE Correo = N'rafael.nunez@example.com');
    DECLARE @sofia  INT = (SELECT ID_profesional FROM dbo.Profesionales WHERE Correo = N'sofia.marte@example.com');
    DECLARE @hector INT = (SELECT ID_profesional FROM dbo.Profesionales WHERE Correo = N'hector.valdez@example.com');

    -- Citas --
    INSERT INTO dbo.Citas (ID_paciente, ID_profesional, Fecha_y_hora, Estado, Comentario)
    VALUES (@maria,  @sofia,  '20261110 09:00', 'Atendida',   N'Limpieza y extracción'),
           (@jose,   @laura,  '20261112 10:00', 'Atendida',   N'Evaluación'),
           (@ana,    @rafael, '20261118 11:00', 'Atendida',   N'Caries'),
           (@maria,  @laura,  '20261212 10:00', 'Programada', N'Seguimiento'),
           (@carlos, @sofia,  '20261210 09:00', 'Programada', N'Control'),
           (@luisa,  @hector, '20261211 15:00', 'Cancelada',  N'No puede asistir');

    DECLARE @c1 INT = (SELECT ID_cita FROM dbo.Citas WHERE ID_profesional = @sofia  AND Fecha_y_hora = '20261110 09:00');
    DECLARE @c2 INT = (SELECT ID_cita FROM dbo.Citas WHERE ID_profesional = @laura  AND Fecha_y_hora = '20261112 10:00');
    DECLARE @c3 INT = (SELECT ID_cita FROM dbo.Citas WHERE ID_profesional = @rafael AND Fecha_y_hora = '20261118 11:00');

    -- Servicios realizados (precio y comision del momento) --
    INSERT INTO dbo.Servicios_realizados (ID_cita, ID_servicio, ID_profesional, Fecha_realizacion, Precio_cobrado, Porcentaje_comision)
    SELECT @c1, s.ID_servicio, p.ID_profesional, '20261110 09:00', s.Precio, p.Porcentaje_de_comision
    FROM dbo.Servicios s CROSS JOIN dbo.Profesionales p
    WHERE p.ID_profesional = @sofia AND s.Nombre IN (N'Limpieza dental', N'Extracción simple')
    ORDER BY s.ID_servicio;

    INSERT INTO dbo.Servicios_realizados (ID_cita, ID_servicio, ID_profesional, Fecha_realizacion, Precio_cobrado, Porcentaje_comision)
    SELECT @c2, s.ID_servicio, p.ID_profesional, '20261112 10:00', s.Precio, p.Porcentaje_de_comision
    FROM dbo.Servicios s CROSS JOIN dbo.Profesionales p
    WHERE p.ID_profesional = @laura AND s.Nombre = N'Consulta y evaluación';

    INSERT INTO dbo.Servicios_realizados (ID_cita, ID_servicio, ID_profesional, Fecha_realizacion, Precio_cobrado, Porcentaje_comision)
    SELECT @c3, s.ID_servicio, p.ID_profesional, '20261118 11:00', s.Precio, p.Porcentaje_de_comision
    FROM dbo.Servicios s CROSS JOIN dbo.Profesionales p
    WHERE p.ID_profesional = @rafael AND s.Nombre = N'Empaste de resina';

    -- Facturas: #1 (Maria, Pagada), #2 (Jose, Pagada), #3 (Ana, Pendiente: no entra en pagos) --
    EXEC dbo.sp_generar_factura @c1, 'Pagada';
    EXEC dbo.sp_generar_factura @c2, 'Pagada';
    EXEC dbo.sp_generar_factura @c3, 'Pendiente';
END
ELSE
    PRINT N'La tabla Citas ya tiene datos: no se cargó nada.';
GO
