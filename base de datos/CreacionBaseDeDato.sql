/*

Ricardo Almonte

Matricula: 2019-2079

Sof - 108 base de datos

Esta es la base de datos para el proyecto final, la cual se basa en una clinica dental.

*/

CREATE DATABASE DentalClinicaDB;
GO

GO
-- TABLA DE LOS PACIENTES --
CREATE TABLE Pacientes (
	ID_paciente INT IDENTITY (1,1) PRIMARY KEY, -- Esta es la clave primaria de la tabla de los pacientes --
	Nombres NVARCHAR (60) NOT NULL,
	Apellidos NVARCHAR (60) NOT NULL,
	Cedula VARCHAR (13) UNIQUE,
	Telefono VARCHAR (12),
	Correo NVARCHAR (80) UNIQUE,
	Fecha_de_nacimiento DATE,
	Fecha_de_registro DATETIME DEFAULT GETDATE()
);
GO

-- Trigger para la cedula y numero de telefono en la tabla de pacientes --
CREATE TRIGGER tgr_pacienteTelefonoCedula
ON Pacientes
AFTER INSERT, UPDATE
AS 
BEGIN
    SET NOCOUNT ON;
    IF TRIGGER_NESTLEVEL() > 1 RETURN;
    UPDATE pa
    SET pa.Cedula = dbo.CambiarCedula(a.Cedula),
        pa.Telefono = dbo.CambiarNumero(a.Telefono)
    FROM Pacientes pa
    INNER JOIN inserted a ON pa.ID_paciente = a.ID_paciente;
END;
GO

-- TABLA DE LOS PROFESIONALES --
CREATE TABLE Profesionales (
	ID_profesional INT IDENTITY (1,1) PRIMARY KEY, -- Esta es la clave primaria d e la tabla de los profesionales --
	Nombres NVARCHAR (60) NOT NULL,
	Apellidos NVARCHAR (60) NOT NULL,
	Cedula VARCHAR (13) UNIQUE,	
	Telefono VARCHAR (12),
	Correo NVARCHAR (80) UNIQUE,
	Fecha_de_nacimiento DATE,
	Fecha_de_registro DATETIME DEFAULT GETDATE(),
	Porcentaje_de_comision DECIMAL (5,2) DEFAULT 30,
	Activo BIT DEFAULT 1,

	-- Para elegir que comision se le asignara al profesional despues de atender al paciente --
	CONSTRAINT comision
	CHECK (Porcentaje_de_comision BETWEEN 0 AND 100)
);
GO


-- Trigger para la cedula y numero de telefono en la tabla de pacientes --
CREATE TRIGGER tgr_profesionalTelefonoCedula
ON Profesionales
AFTER INSERT, UPDATE
AS 
BEGIN
    SET NOCOUNT ON;
    IF TRIGGER_NESTLEVEL() > 1 RETURN;
    UPDATE pr
    SET pr.Cedula = dbo.CambiarCedula(a.Cedula),
        pr.Telefono = dbo.CambiarNumero(a.Telefono)
    FROM Profesionales pr
    INNER JOIN inserted a ON pr.ID_profesional = a.ID_profesional;
END;
GO


/* Funcion para que se agregue automaticamente un - al agregar los numeros de telefono
   o al agregar las cedulas tanto de pacientes y profesionales, es para organizar. */

-- Para cambiar el formato de la cedula de 00112345673 a 001-1234567-3
CREATE FUNCTION dbo.CambiarCedula (@Cedula VARCHAR(13))
RETURNS VARCHAR(13)
AS
BEGIN
	IF LEN(@Cedula) = 11 AND @Cedula NOT LIKE '%-%'
		RETURN SUBSTRING(@Cedula, 1, 3) + '-' + SUBSTRING(@Cedula, 4, 7) + '-' + SUBSTRING(@Cedula, 11, 1);
	RETURN @Cedula;
END;

GO

-- Para cambiar el formato del numero telefonico de 8091234567 a 809-123-4567 --
CREATE FUNCTION dbo.CambiarNumero (@Telefono VARCHAR (12))
RETURNS VARCHAR(12)
AS
BEGIN
	IF LEN (@Telefono) = 10 AND @Telefono NOT LIKE '%-%'
		RETURN SUBSTRING(@Telefono, 1, 3) + '-' + SUBSTRING(@Telefono, 4, 3) + '-' + SUBSTRING(@Telefono, 7, 4);
	RETURN @Telefono;
END;

GO

-- Tabla para los servicios que se brindan en la clinica --
CREATE TABLE Servicios (
	ID_servicio INT IDENTITY (1, 1) PRIMARY KEY, -- esta es la clave primaria de la tabla servicio --
	Nombre NVARCHAR (80) NOT NULL UNIQUE,
	Precio DECIMAL (10, 2) NOT NULL,
	Disponible BIT DEFAULT 1,

	-- para que los precios que introduzcan no sean en negativo --
	CONSTRAINT CK_Precio
	CHECK (Precio >= 0)
);
GO

-- Tabla para las citas --
CREATE TABLE Citas (
	ID_cita INT IDENTITY (1, 1) PRIMARY KEY, -- esta es la clave primaria de la tabla de citas --
	ID_paciente INT NOT NULL,
	ID_profesional INT NOT NULL,
	Fecha_y_hora DATETIME2 NOT NULL,
	Estado VARCHAR (15) DEFAULT 'Programada',
	Comentario NVARCHAR (500),

	FOREIGN KEY (ID_paciente)  -- relacionando la tabla de citas con la de pacientes --
	REFERENCES Pacientes (ID_paciente),

	FOREIGN KEY (ID_profesional) -- relacionando la tabla de citas con la de profesionales
	REFERENCES Profesionales (ID_profesional),

	CHECK (Estado IN ('Programada','Atendida','Cancelada'))
);
GO
ALTER TABLE Citas 
ADD Fecha_creacion DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
	Fecha_modificacion DATETIME2 NULL,
	Activo BIT NOT NULL DEFAULT 1,
	Fecha_eliminacion DATETIME2 NULL;

GO


-- Para evitar que un profesional tenga cita duplicada con la misma hora y fecha --
CREATE UNIQUE INDEX Citas_horario_profesional
ON Citas (ID_profesional, Fecha_y_hora)
WHERE Activo = 1 AND Estado <> 'Cancelada';

-- Trigger para cuando se elimina una cita, la cual se enviara a una papelera con una vigencia de 30 dias --
CREATE TRIGGER Tr_citas_control
ON Citas
AFTER UPDATE
AS
BEGIN
	SET NOCOUNT ON;
	IF TRIGGER_NESTLEVEL () > 1 RETURN; -- Evita la ejecucion recursiva --

	-- Evitar ejecucion si no se afectan las filas -- 
	IF NOT EXISTS (SELECT 1 FROM inserted) RETURN;

	UPDATE ci
	SET
		Fecha_eliminacion = CASE
			WHEN de.Activo = 1 AND i.Activo = 0 THEN SYSDATETIME () -- Para enviar a la papelera
			WHEN de.Activo = 0 AND i.Activo = 1 THEN NULL -- Para restaurar desde la papelera
			ELSE ci.Fecha_eliminacion
		END,
		Fecha_modificacion = CASE
			WHEN (de.Activo = 0 AND i.Activo = 1)
			OR (de.Activo = 1 AND i.Activo = 1) THEN SYSDATETIME ()
			ELSE ci.Fecha_modificacion
		END
	FROM Citas ci
	INNER JOIN inserted i ON ci.ID_cita = i.ID_cita
	INNER JOIN deleted de ON ci.ID_cita = de.ID_cita

	-- Solo actualizar si el registro estaba activo o si cambio --
	WHERE de.Activo = 1 OR i.Activo = 1;
END;
GO

-- Esta es la tabla de los servicios realizados por los profesionales --
CREATE TABLE Servicios_realizados (
	ID_Servicios_realizados INT IDENTITY (1, 1) PRIMARY KEY, -- Esta es la clave primaria de la tabla de los servicios realizados --
	ID_cita INT NOT NULL,
	ID_servicio INT NOT NULL,
	ID_profesional INT NOT NULL,
	-- DETALLES DE LA ATENCION --
	Fecha_realizacion DATETIME2 (0) NOT NULL DEFAULT SYSDATETIME (),
	Precio_cobrado DECIMAL (10, 2) NOT NULL,
	Porcentaje_comision DECIMAL(5,2) NOT NULL,
	Comentario NVARCHAR (500) NULL,

	----------
	Activo BIT NOT NULL DEFAULT 1,
	Fecha_creacion DATETIME2 (0) NOT NULL DEFAULT SYSDATETIME (),
	Fecha_modificacion DATETIME2 (0) NULL,
	Fecha_eliminacion DATETIME2 (0) NULL,
	-----------

	CONSTRAINT FK_servicios_realizados_citas FOREIGN KEY (ID_cita) REFERENCES Citas (ID_cita),
	CONSTRAINT FK_servicios_realizados_servicios FOREIGN KEY (ID_servicio) REFERENCES Servicios (ID_servicio),
	CONSTRAINT FK_servicios_realizados_profesionales FOREIGN KEY (ID_profesional) REFERENCES Profesionales (ID_profesional),

	CHECK (Precio_cobrado >= 0),
	CHECK (Porcentaje_comision BETWEEN 0 AND 100)
);
GO

-- Trigger para  validar las citas atendidas --
CREATE TRIGGER Trg_validar_cita_atendida
ON Servicios_realizados
AFTER INSERT, UPDATE
AS
BEGIN
	SET NOCOUNT ON;

	-- Para verificar si la cita no esta atendida o esta inactiva --
	IF EXISTS (
		SELECT 1
		FROM inserted i
		INNER JOIN Citas c ON i.ID_cita = c.ID_cita
		WHERE c.Estado <> 'Atendida' OR c.Activo = 0
	)
	BEGIN
		-- Mensaje personalizado de error --
		RAISERROR ('Error: solo se puede registrar servicios en citas activas con estado de Atendida.',16, 1);
		ROLLBACK TRANSACTION;
		RETURN;
	END
END;
GO

-- Esta es la tabla para registrar las facturas --
CREATE TABLE Facturas (
	ID_Factura INT IDENTITY (1, 1) PRIMARY KEY, -- Esta es la clave primaria --
	ID_Paciente INT NOT NULL,
	Fecha_factura DATETIME2 (0) NOT NULL DEFAULT SYSDATETIME (),
	Total DECIMAL (10, 2) NOT NULL DEFAULT 0,
	Estado VARCHAR (15) NOT NULL DEFAULT 'Pagada',

	CONSTRAINT FK_facturas_pacientes
		FOREIGN KEY (ID_paciente) REFERENCES Pacientes (ID_paciente),

	CONSTRAINT CK_factura_total
		CHECK (Total >= 0),

	CONSTRAINT CK_factura_estado
		CHECK (Estado IN ('Pendiente','Pagada','Anulada'))
);
GO

-- Tabla para los detalles de las facturas --
CREATE TABLE Detalle_factura (
	ID_Detalle INT IDENTITY (1, 1) PRIMARY KEY, -- Esta es la clave primaria --
	ID_Factura INT NOT NULL,
	ID_Servicios_realizados INT NOT NULL,
	Precio_aplicado DECIMAL (10, 2) NOT NULL,

	CONSTRAINT FK_detalle_factura
		FOREIGN KEY (ID_Servicios_realizados) REFERENCES Servicios_realizados (ID_Servicios_realizados),

		-- Para que un servicio no se facture dos veces --
		CONSTRAINT UQ_Servicio_ya_facturado 
		UNIQUE (ID_Servicios_realizados),

	CONSTRAINT CK_Detalle_Precio 
		CHECK (Precio_aplicado >= 0)
);
GO
ALTER TABLE Detalle_factura
ADD CONSTRAINT FK_detalle_facturas_cabecera 
FOREIGN KEY (ID_Factura) REFERENCES Facturas (ID_Factura);
GO


-- PROCEDIMIENTO PARA GENERAR FACTURAS POR CITA --
CREATE PROCEDURE sp_generar_factura
    @ID_cita INT
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    BEGIN TRY
        BEGIN TRANSACTION;

        DECLARE @ID_paciente INT;

        --  Obtener el paciente y validar que la cita exista, esté activa y atendida --
        SELECT @ID_paciente = ID_paciente
        FROM Citas
        WHERE ID_cita = @ID_cita
          AND Estado = 'Atendida'
          AND Activo = 1;

        IF @ID_paciente IS NULL
            THROW 50001, 'La cita no existe, está en papelera o no está atendida.', 1;

        -- Validar que existan servicios activos pendientes de facturar en esa cita --
        IF NOT EXISTS (
            SELECT 1
            FROM Servicios_realizados sr
            WHERE sr.ID_cita = @ID_cita
              AND sr.Activo = 1
              AND NOT EXISTS (
                  SELECT 1
                  FROM Detalle_factura df
                  WHERE df.ID_Servicios_realizados = sr.ID_Servicios_realizados
              )
        )
            THROW 50002, 'No hay servicios pendientes de facturar para esta cita.', 1;

        -- Crear la cabecera de la factura --
        INSERT INTO Facturas (ID_Paciente)
        VALUES (@ID_paciente);

        DECLARE @ID_Factura INT = SCOPE_IDENTITY();

        -- Insertar los detalles de los servicios realizados --
        INSERT INTO Detalle_factura (ID_Factura, ID_Servicios_realizados, Precio_aplicado)
        SELECT
            @ID_Factura,
            sr.ID_Servicios_realizados,
            sr.Precio_cobrado
        FROM Servicios_realizados sr
        WHERE sr.ID_cita = @ID_cita
          AND sr.Activo = 1
          AND NOT EXISTS (
              SELECT 1
              FROM Detalle_factura df
              WHERE df.ID_Servicios_realizados = sr.ID_Servicios_realizados
          );

        --  Guardar el Total calculado dentro de la tabla Facturas --
        UPDATE Facturas
        SET Total = (
            SELECT ISNULL(SUM(Precio_aplicado), 0)
            FROM Detalle_factura
            WHERE ID_Factura = @ID_Factura
        )
        WHERE ID_Factura = @ID_Factura;

        COMMIT TRANSACTION;

        --  Mostrar resumen de la factura creada --
        SELECT
            ID_Factura,
            ID_Paciente,
            Fecha_factura,
            Total,
            Estado
        FROM Facturas
        WHERE ID_Factura = @ID_Factura;

    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0
            ROLLBACK TRANSACTION;

        THROW;
    END CATCH
END;
GO