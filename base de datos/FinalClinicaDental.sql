/*
Ricardo Almonte
Matricula: 2019-2079
SOF-108 Base de datos

Proyecto final: base de datos de una clinica dental.
*/

CREATE DATABASE FinalClinicaDental;
GO

USE FinalClinicaDental;
GO


/* ---------------------------------------------------------------------
   TABLAS
   ----------------------------------------------------------------------*/

-- Pacientes --
CREATE TABLE dbo.Pacientes (
    ID_paciente INT IDENTITY(1,1) PRIMARY KEY, -- esta es la clave primaria
    Nombres NVARCHAR(60) NOT NULL,
    Apellidos NVARCHAR(60) NOT NULL,
    Cedula VARCHAR(13) NULL,
    Telefono VARCHAR(12) NULL,
    Correo NVARCHAR(80) NULL,
    Fecha_de_nacimiento DATE NULL,
    Fecha_de_registro DATETIME2(0) NOT NULL DEFAULT SYSDATETIME(),

    CONSTRAINT CK_Pacientes_nacimiento CHECK (Fecha_de_nacimiento <= CAST(GETDATE() AS DATE))
);
GO

-- Cedula y correo son opcionales, pero no se pueden repetir --
CREATE UNIQUE INDEX UX_Pacientes_Cedula ON dbo.Pacientes (Cedula) WHERE Cedula IS NOT NULL;
CREATE UNIQUE INDEX UX_Pacientes_Correo ON dbo.Pacientes (Correo) WHERE Correo IS NOT NULL;
GO

-- Profesionales --
CREATE TABLE dbo.Profesionales (
    ID_profesional INT IDENTITY(1,1) PRIMARY KEY, -- esta es la clave primaria
    Nombres NVARCHAR(60) NOT NULL,
    Apellidos NVARCHAR(60) NOT NULL,
    Cedula VARCHAR(13) NULL,
    Telefono VARCHAR(12) NULL,
    Correo NVARCHAR(80) NULL,
    Fecha_de_nacimiento DATE NULL,
    Fecha_de_registro DATETIME2(0) NOT NULL DEFAULT SYSDATETIME(),
    Porcentaje_de_comision DECIMAL(5,2) NOT NULL DEFAULT 30,
    Activo BIT NOT NULL DEFAULT 1,  -- 1 para marcar como activo y 0 para marcar como no activo

    CONSTRAINT CK_Profesionales_comision CHECK (Porcentaje_de_comision BETWEEN 0 AND 100),
    CONSTRAINT CK_Profesionales_nacimiento CHECK (Fecha_de_nacimiento <= CAST(GETDATE() AS DATE))
);
GO

CREATE UNIQUE INDEX UX_Profesionales_Cedula ON dbo.Profesionales (Cedula) WHERE Cedula IS NOT NULL;
CREATE UNIQUE INDEX UX_Profesionales_Correo ON dbo.Profesionales (Correo) WHERE Correo IS NOT NULL;
GO

/* --------------------------------------------------------
   FUNCIONES
   -------------------------------------------------------- */

-- Cambia la cedula de 00112345673 a 001-1234567-3 --
CREATE FUNCTION dbo.CambiarCedula (@Cedula VARCHAR(13))
RETURNS VARCHAR(13)
AS
BEGIN
    IF LEN(@Cedula) = 11 AND @Cedula NOT LIKE '%-%'
        RETURN SUBSTRING(@Cedula, 1, 3) + '-' + SUBSTRING(@Cedula, 4, 7) + '-' + SUBSTRING(@Cedula, 11, 1);
    RETURN @Cedula;
END;
GO

-- Cambia el telefono de 8091234567 a 809-123-4567 --
CREATE FUNCTION dbo.CambiarNumero (@Telefono VARCHAR(12))
RETURNS VARCHAR(12)
AS
BEGIN
    IF LEN(@Telefono) = 10 AND @Telefono NOT LIKE '%-%'
        RETURN SUBSTRING(@Telefono, 1, 3) + '-' + SUBSTRING(@Telefono, 4, 3) + '-' + SUBSTRING(@Telefono, 7, 4);
    RETURN @Telefono;
END;
GO

-- Servicios que se brindan en la clinica --
CREATE TABLE dbo.Servicios (
    ID_servicio INT IDENTITY(1,1) PRIMARY KEY, -- esta es la clave primaria
    Nombre NVARCHAR(80) NOT NULL,
    Precio DECIMAL(10,2) NOT NULL,
    Disponible BIT NOT NULL DEFAULT 1,

    CONSTRAINT UQ_Servicios_Nombre UNIQUE (Nombre),
    CONSTRAINT CK_Servicios_Precio CHECK (Precio > 0)
);
GO

-- Citas --
CREATE TABLE dbo.Citas (
    ID_cita INT IDENTITY(1,1) PRIMARY KEY, -- esta es la clave primaria
    ID_paciente INT NOT NULL,
    ID_profesional INT NOT NULL,
    Fecha_y_hora DATETIME2(0) NOT NULL,
    Estado VARCHAR(15) NOT NULL DEFAULT 'Programada',
    Comentario NVARCHAR(500) NULL,
    Fecha_creacion DATETIME2(0) NOT NULL DEFAULT SYSDATETIME(),
    Fecha_modificacion DATETIME2(0) NULL,
    Activo BIT NOT NULL DEFAULT 1,              -- 0 = en la papelera
    Fecha_eliminacion DATETIME2(0) NULL,

    CONSTRAINT FK_citas_pacientes FOREIGN KEY (ID_paciente) REFERENCES dbo.Pacientes (ID_paciente),
    CONSTRAINT FK_citas_profesionales FOREIGN KEY (ID_profesional) REFERENCES dbo.Profesionales (ID_profesional),
    CONSTRAINT CK_citas_estado CHECK (Estado IN ('Programada', 'Atendida', 'Cancelada'))
);
GO

-- Un profesional no puede tener dos citas vigentes en la misma fecha y hora --
CREATE UNIQUE INDEX Citas_horario_profesional
ON dbo.Citas (ID_profesional, Fecha_y_hora)
WHERE Activo = 1 AND Estado <> 'Cancelada';
GO

-- Servicios realizados por los profesionales --
CREATE TABLE dbo.Servicios_realizados (
    ID_Servicios_realizados INT IDENTITY(1,1) PRIMARY KEY,  -- esta es la clave primaria
    ID_cita INT NOT NULL,
    ID_servicio INT NOT NULL,
    ID_profesional INT NOT NULL,
    Fecha_realizacion DATETIME2(0) NOT NULL DEFAULT SYSDATETIME(),
    Precio_cobrado DECIMAL(10,2) NOT NULL,
    Porcentaje_comision DECIMAL(5,2) NOT NULL,
    Comentario NVARCHAR(500) NULL,
    Activo BIT NOT NULL DEFAULT 1,
    Fecha_creacion DATETIME2(0) NOT NULL DEFAULT SYSDATETIME(),
    Fecha_modificacion DATETIME2(0) NULL,
    Fecha_eliminacion DATETIME2(0) NULL,

    CONSTRAINT FK_servicios_realizados_citas FOREIGN KEY (ID_cita) REFERENCES dbo.Citas (ID_cita),
    CONSTRAINT FK_servicios_realizados_servicios FOREIGN KEY (ID_servicio) REFERENCES dbo.Servicios (ID_servicio),
    CONSTRAINT FK_servicios_realizados_profesionales FOREIGN KEY (ID_profesional) REFERENCES dbo.Profesionales (ID_profesional),
    CONSTRAINT CK_servicios_realizados_precio CHECK (Precio_cobrado >= 0),
    CONSTRAINT CK_servicios_realizados_comision CHECK (Porcentaje_comision BETWEEN 0 AND 100),
    CONSTRAINT CK_servicios_realizados_fecha CHECK (Fecha_realizacion <= DATEADD(MINUTE, 1, SYSDATETIME())) -- no puede ser futura
);
GO

-- Facturas --
CREATE TABLE dbo.Facturas (
    ID_Factura INT IDENTITY(1,1) PRIMARY KEY,
    ID_paciente INT NOT NULL,
    Fecha_factura DATETIME2(0) NOT NULL DEFAULT SYSDATETIME(),
    Total DECIMAL(10,2) NOT NULL DEFAULT 0,
    Estado VARCHAR(15) NOT NULL DEFAULT 'Pagada',
    Fecha_anulacion DATETIME2(0) NULL,

    CONSTRAINT FK_facturas_pacientes FOREIGN KEY (ID_paciente) REFERENCES dbo.Pacientes (ID_paciente),
    CONSTRAINT CK_factura_total CHECK (Total >= 0),
    CONSTRAINT CK_factura_estado CHECK (Estado IN ('Pendiente', 'Pagada', 'Anulada'))
);
GO

-- Detalle de las facturas --
CREATE TABLE dbo.Detalle_factura (
    ID_Detalle INT IDENTITY(1,1) PRIMARY KEY,
    ID_Factura INT NOT NULL,
    ID_Servicios_realizados INT NOT NULL,
    Precio_aplicado DECIMAL(10,2) NOT NULL,
    Anulado BIT NOT NULL DEFAULT 0,

    CONSTRAINT FK_detalle_facturas_cabecera FOREIGN KEY (ID_Factura) REFERENCES dbo.Facturas (ID_Factura),
    CONSTRAINT FK_detalle_servicio_realizado FOREIGN KEY (ID_Servicios_realizados)
        REFERENCES dbo.Servicios_realizados (ID_Servicios_realizados),
    CONSTRAINT CK_Detalle_Precio CHECK (Precio_aplicado >= 0)
);
GO

-- Un servicio no se factura dos veces (si la factura se anula, se puede volver a facturar) --
CREATE UNIQUE INDEX UX_Detalle_servicio_vigente
ON dbo.Detalle_factura (ID_Servicios_realizados)
WHERE Anulado = 0;
GO

/* --------------------------------------------------------------------
   TRIGGERS
   ------------------------------------------------------------------ */

CREATE TRIGGER dbo.tgr_pacienteTelefonoCedula
ON dbo.Pacientes
AFTER INSERT, UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    IF TRIGGER_NESTLEVEL(@@PROCID) > 1 RETURN;

    UPDATE pa
    SET pa.Cedula = dbo.CambiarCedula(i.Cedula),
        pa.Telefono = dbo.CambiarNumero(i.Telefono)
    FROM dbo.Pacientes pa
    INNER JOIN inserted i ON pa.ID_paciente = i.ID_paciente;
END;
GO

CREATE TRIGGER dbo.tgr_profesionalTelefonoCedula
ON dbo.Profesionales
AFTER INSERT, UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    IF TRIGGER_NESTLEVEL(@@PROCID) > 1 RETURN;

    UPDATE pr
    SET pr.Cedula = dbo.CambiarCedula(i.Cedula),
        pr.Telefono = dbo.CambiarNumero(i.Telefono)
    FROM dbo.Profesionales pr
    INNER JOIN inserted i ON pr.ID_profesional = i.ID_profesional;
END;
GO

-- Controla las fechas de modificacion y de envio a la papelera --
CREATE TRIGGER dbo.Tr_citas_control
ON dbo.Citas
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    IF TRIGGER_NESTLEVEL(@@PROCID) > 1 RETURN;

    UPDATE ci
    SET Fecha_eliminacion = CASE
            WHEN de.Activo = 1 AND i.Activo = 0 THEN SYSDATETIME()  -- enviar a la papelera
            WHEN de.Activo = 0 AND i.Activo = 1 THEN NULL           -- restaurar
            ELSE ci.Fecha_eliminacion
        END,
        Fecha_modificacion = CASE
            WHEN i.Activo = 1 THEN SYSDATETIME()
            ELSE ci.Fecha_modificacion
        END
    FROM dbo.Citas ci
    INNER JOIN inserted i ON ci.ID_cita = i.ID_cita
    INNER JOIN deleted de ON ci.ID_cita = de.ID_cita;
END;
GO

-- Una cita con servicios registrados no puede dejar de estar 'Atendida' --
CREATE TRIGGER dbo.Tr_citas_validar_estado
ON dbo.Citas
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;

    IF EXISTS (
        SELECT 1
        FROM inserted i
        INNER JOIN dbo.Servicios_realizados sr ON sr.ID_cita = i.ID_cita
        WHERE sr.Activo = 1 AND i.Estado <> 'Atendida'
    )
    BEGIN
        RAISERROR(N'La cita tiene servicios registrados y debe permanecer como Atendida.', 16, 1);
        ROLLBACK TRANSACTION;
        RETURN;
    END
END;
GO

-- Solo se registran servicios en citas activas y atendidas --
CREATE TRIGGER dbo.Trg_validar_cita_atendida
ON dbo.Servicios_realizados
AFTER INSERT, UPDATE
AS
BEGIN
    SET NOCOUNT ON;

    IF EXISTS (
        SELECT 1
        FROM inserted i
        INNER JOIN dbo.Citas c ON i.ID_cita = c.ID_cita
        WHERE c.Estado <> 'Atendida' OR c.Activo = 0
    )
    BEGIN
        RAISERROR(N'Solo se pueden modificar servicios en citas activas con estado Atendida.', 16, 1);
        ROLLBACK TRANSACTION;
        RETURN;
    END
END;
GO

/* ----------------------------------------------------------------------
   PROCEDIMIENTOS ALMACENADOS
   ---------------------------------------------------------------------- */

-- Genera la factura de los servicios pendientes de una cita --
CREATE PROCEDURE dbo.sp_generar_factura
    @ID_cita INT,
    @Estado VARCHAR(15) = 'Pagada'
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    BEGIN TRY
        IF @Estado NOT IN ('Pendiente', 'Pagada')
            THROW 50003, N'Una factura nueva solo puede ser Pendiente o Pagada.', 1;

        BEGIN TRANSACTION;

        DECLARE @ID_paciente INT;

        SELECT @ID_paciente = ID_paciente
        FROM dbo.Citas
        WHERE ID_cita = @ID_cita AND Estado = 'Atendida' AND Activo = 1;

        IF @ID_paciente IS NULL
            THROW 50001, N'La cita no existe, está en la papelera o no está atendida.', 1;

        IF NOT EXISTS (
            SELECT 1
            FROM dbo.Servicios_realizados sr
            WHERE sr.ID_cita = @ID_cita
              AND sr.Activo = 1
              AND NOT EXISTS (SELECT 1 FROM dbo.Detalle_factura df
                              WHERE df.ID_Servicios_realizados = sr.ID_Servicios_realizados AND df.Anulado = 0)
        )
            THROW 50002, N'No hay servicios pendientes de facturar para esta cita.', 1;

        INSERT INTO dbo.Facturas (ID_paciente, Estado)
        VALUES (@ID_paciente, @Estado);

        DECLARE @ID_Factura INT = SCOPE_IDENTITY();

        INSERT INTO dbo.Detalle_factura (ID_Factura, ID_Servicios_realizados, Precio_aplicado)
        SELECT @ID_Factura, sr.ID_Servicios_realizados, sr.Precio_cobrado
        FROM dbo.Servicios_realizados sr
        WHERE sr.ID_cita = @ID_cita
          AND sr.Activo = 1
          AND NOT EXISTS (SELECT 1 FROM dbo.Detalle_factura df
                          WHERE df.ID_Servicios_realizados = sr.ID_Servicios_realizados AND df.Anulado = 0);

        UPDATE dbo.Facturas
        SET Total = (SELECT ISNULL(SUM(Precio_aplicado), 0)
                     FROM dbo.Detalle_factura
                     WHERE ID_Factura = @ID_Factura)
        WHERE ID_Factura = @ID_Factura;

        COMMIT TRANSACTION;

        SELECT ID_Factura, ID_paciente, Fecha_factura, Total, Estado
        FROM dbo.Facturas
        WHERE ID_Factura = @ID_Factura;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO

-- Cobra (Pendiente a Pagada) o anula una factura --
CREATE PROCEDURE dbo.sp_cambiar_estado_factura
    @ID_Factura INT,
    @Estado VARCHAR(15)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    BEGIN TRY
        BEGIN TRANSACTION;

        DECLARE @Actual VARCHAR(15);

        SELECT @Actual = Estado
        FROM dbo.Facturas WITH (UPDLOCK)
        WHERE ID_Factura = @ID_Factura;

        IF @Actual IS NULL
            THROW 50005, N'La factura no existe.', 1;

        IF NOT ((@Actual = 'Pendiente' AND @Estado IN ('Pagada', 'Anulada'))
             OR (@Actual = 'Pagada' AND @Estado = 'Anulada'))
            THROW 50006, N'Ese cambio de estado no está permitido para la factura.', 1;

        UPDATE dbo.Facturas
        SET Estado = @Estado,
            Fecha_anulacion = CASE WHEN @Estado = 'Anulada' THEN SYSDATETIME() END
        WHERE ID_Factura = @ID_Factura;

        IF @Estado = 'Anulada'
            UPDATE dbo.Detalle_factura SET Anulado = 1 WHERE ID_Factura = @ID_Factura;

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO

-- Borra definitivamente una cita que nunca se ha facturado --
CREATE PROCEDURE dbo.sp_eliminar_cita
    @ID_cita INT
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    BEGIN TRY
        BEGIN TRANSACTION;

        IF EXISTS (
            SELECT 1
            FROM dbo.Detalle_factura df
            INNER JOIN dbo.Servicios_realizados sr ON df.ID_Servicios_realizados = sr.ID_Servicios_realizados
            WHERE sr.ID_cita = @ID_cita
        )
            THROW 50004, N'La cita tiene facturas asociadas y se conserva como historial.', 1;

        DELETE FROM dbo.Servicios_realizados WHERE ID_cita = @ID_cita;
        DELETE FROM dbo.Citas WHERE ID_cita = @ID_cita;

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO

-- La papelera dura 30 dias: borra las citas vencidas que no tengan facturas --
CREATE PROCEDURE dbo.sp_purgar_papelera
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    DECLARE @Vencidas TABLE (ID_cita INT PRIMARY KEY);

    BEGIN TRY
        BEGIN TRANSACTION;

        INSERT INTO @Vencidas (ID_cita)
        SELECT c.ID_cita
        FROM dbo.Citas c
        WHERE c.Activo = 0
          AND c.Fecha_eliminacion <= DATEADD(DAY, -30, SYSDATETIME())
          AND NOT EXISTS (
              SELECT 1
              FROM dbo.Servicios_realizados sr
              INNER JOIN dbo.Detalle_factura df ON df.ID_Servicios_realizados = sr.ID_Servicios_realizados
              WHERE sr.ID_cita = c.ID_cita
          );

        DELETE sr FROM dbo.Servicios_realizados sr INNER JOIN @Vencidas v ON sr.ID_cita = v.ID_cita;
        DELETE c FROM dbo.Citas c INNER JOIN @Vencidas v ON c.ID_cita = v.ID_cita;

        COMMIT TRANSACTION;

        SELECT COUNT(*) AS Citas_borradas FROM @Vencidas;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO

/* ----------------------------------------------------------------------
   TRIGGERS DE VALIDACION ADICIONALES
   ---------------------------------------------------------------------- */

-- No se asignan citas a profesionales inactivos --
CREATE TRIGGER dbo.Tr_citas_profesional_activo
ON dbo.Citas
AFTER INSERT, UPDATE
AS
BEGIN
    SET NOCOUNT ON;

    IF EXISTS (
        SELECT 1
        FROM inserted i
        INNER JOIN dbo.Profesionales p ON p.ID_profesional = i.ID_profesional
        LEFT JOIN deleted d ON d.ID_cita = i.ID_cita
        WHERE p.Activo = 0
          AND (d.ID_cita IS NULL OR d.ID_profesional <> i.ID_profesional)
    )
    BEGIN
        RAISERROR(N'No se pueden asignar citas a un profesional inactivo.', 16, 1);
        ROLLBACK TRANSACTION;
        RETURN;
    END
END;
GO

-- El servicio debe estar disponible y el profesional activo al registrar un servicio realizado --
CREATE TRIGGER dbo.Trg_validar_catalogo_y_profesional
ON dbo.Servicios_realizados
AFTER INSERT
AS
BEGIN
    SET NOCOUNT ON;

    IF EXISTS (
        SELECT 1
        FROM inserted i
        INNER JOIN dbo.Servicios s ON s.ID_servicio = i.ID_servicio
        INNER JOIN dbo.Profesionales p ON p.ID_profesional = i.ID_profesional
        WHERE s.Disponible = 0 OR p.Activo = 0
    )
    BEGIN
        RAISERROR(N'El servicio debe estar disponible y el profesional debe estar activo.', 16, 1);
        ROLLBACK TRANSACTION;
        RETURN;
    END
END;
GO

-- Una factura solo incluye servicios realizados a su propio paciente --
CREATE TRIGGER dbo.Trg_validar_paciente_factura
ON dbo.Detalle_factura
AFTER INSERT
AS
BEGIN
    SET NOCOUNT ON;

    IF EXISTS (
        SELECT 1
        FROM inserted i
        INNER JOIN dbo.Facturas f ON f.ID_Factura = i.ID_Factura
        INNER JOIN dbo.Servicios_realizados sr ON sr.ID_Servicios_realizados = i.ID_Servicios_realizados
        INNER JOIN dbo.Citas c ON c.ID_cita = sr.ID_cita
        WHERE c.ID_paciente <> f.ID_paciente
    )
    BEGIN
        RAISERROR(N'La factura solo puede incluir servicios realizados al mismo paciente.', 16, 1);
        ROLLBACK TRANSACTION;
        RETURN;
    END
END;
GO

/* ----------------------------------------------------------------------
   VISTA DE PAGOS A PROFESIONALES
   Regla de pago: Precio_facturado x Porcentaje_comision / 100.
   Solo servicios activos incluidos en facturas con estado Pagada.
   La usan la consulta 4 de consultas_obligatorias.sql y la pestana Pagos de la app.
   ---------------------------------------------------------------------- */
CREATE VIEW dbo.vw_pagos_profesionales
AS
SELECT sr.ID_profesional,
       pr.Nombres + N' ' + pr.Apellidos AS Profesional,
       sr.ID_Servicios_realizados,
       sr.Fecha_realizacion,
       s.Nombre AS Servicio,
       f.ID_Factura,
       df.Precio_aplicado AS Precio_facturado,
       sr.Porcentaje_comision,
       CAST(df.Precio_aplicado * sr.Porcentaje_comision / 100 AS DECIMAL(10,2)) AS Monto_a_pagar
FROM dbo.Servicios_realizados sr
INNER JOIN dbo.Servicios s ON s.ID_servicio = sr.ID_servicio
INNER JOIN dbo.Profesionales pr ON pr.ID_profesional = sr.ID_profesional
INNER JOIN dbo.Detalle_factura df ON df.ID_Servicios_realizados = sr.ID_Servicios_realizados AND df.Anulado = 0
INNER JOIN dbo.Facturas f ON f.ID_Factura = df.ID_Factura
WHERE sr.Activo = 1
  AND f.Estado = 'Pagada';
GO

SET NOEXEC OFF;
GO
