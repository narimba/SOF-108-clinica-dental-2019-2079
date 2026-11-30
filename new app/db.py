# Ricardo Almonte, matricula 2019-2079

# Capa de acceso a datos (SQL server) para la aplicación DentalClinicaDB. Contiene funciones para interactuar con la base de datos, como obtener servicios, agregar servicios, actualizar servicios y eliminar servicios.

from __future__ import annotations

from datetime import datetime #-importa datetime para manejar fechas y horas
from typing import Any, Sequence # importa tipos para documentar parametros y valores de retorno de funciones
import pyodbc # libreria para conectarse a bases de datos SQL Server

from configDB import CONNECTION_STRING #importa la cadena de conexion a la base de datos desde configDB.py


class DatabaseError(Exception):
    """Error controlado de base de datos para mostrar mensajes claros en la UI."""


def get_connection() -> pyodbc.Connection:
    """Abre y devuelve una conexion nueva hacia SQL Server usando CONNECTION_STRING."""
    try:
        return pyodbc.connect(CONNECTION_STRING) #intenta conectarse a la base de datos usando la cadena de conexion
    except pyodbc.Error as exc:
        raise DatabaseError (f"No se pudo conectar a SQL Server: {exc}") from exc #si falla, lanza un error controlado con un mensaje claro


def _row_to_dict(cursor: pyodbc.Cursor, row: pyodbc.Row) -> dict [str, Any]:
    #funcion auxiluar interna (empieza con _) para convertir una fila de resultados de la base de datos en un diccionario
    """Convierte una fila de pyodbc en un diccionario {nombre_columna: valor}."""
    columns = [column[0] for column in cursor.description] #extrae el nombre de cada columna devuelta por el SELECT
    return dict(zip(columns, row)) #une cada nombre de columna con su valor correspondiente en la fila


def fetch_all(query: str, params: Sequence[Any] = ()) -> list[dict[str, Any]]:
    #ejecuta una consulta (SELECT) y devuelve todas las filas como una lista de diccionarios
    """Ejecuta una consulta SELECT y devuelve todas las filas como una lista de diccionarios."""
    conn = get_connection() #abre una conexion a la base de datos
    cursor = conn.cursor() #crea un cursor para ejecutar la consulta
    try:
        cursor.execute(query, params) #ejecuta la consulta sustituyendo los ¨?¨ por los vsalores en params
        rows = cursor.fetchall() #obtiene todas las filas devueltas por la consulta
        return [_row_to_dict(cursor, row) for row in rows] #convierte cada fila en un diccionario y devuelve la lista
    except pyodbc.Error as exc:
        #captura errores de sintaxis SQL, tablas/columnas inexistentes, etc. y lo convierte en DatabaseError para mostrar un mensaje claro en la UI
        raise DatabaseError(f"Error al ejecutar la consulta: {exc}") from exc
    finally:
        #siempre cierra el cursor y la conexion para no dejar conexiones abiertas
        cursor.close()
        conn.close()


def fetch_one(query: str, params: Sequence[Any] = ()) -> dict[str, Any] | None:
    #ejecuta una consulta pensada traer un solo registro (por ejemplo, por ID)
    """"Ejecuta una consulta SELECT y devuelve la primera fila como un diccionario, o None si no hay resultados."""
    results = fetch_all(query, params) #reutiliza fetch_all para no duplicar código de conexión/lectura
    return results[0] if results else None #si hay resultados, devuelve el primer diccionario, si no, devuelve None


def execute_query(query: str, params: Sequence[Any] = ()) -> int:
    #ejecuta operaciones de escritura (INSERT, UPDATE, DELETE) y devuelve el número de filas afectadas
    """Ejecuta una consulta INSERT, UPDATE o DELETE parametrizada.
       hace commit si todo va bien o rollback si SQL server lanza un error.
       retorna la cantidad de filas afectadas."""
    
    conn = get_connection() #abre una conexion a la base de datos
    cursor = conn.cursor() #crea un cursor para ejecutar la consulta
    try:
        cursor.execute(query, params) #ejecuta la consulta sustituyendo los ¨?¨ por los valores en params
        affected_rows = cursor.rowcount  # Guarda cuántas filas fueron insertadas, actualizadas o eliminadas
        conn.commit()  # Confirma y guarda permanentemente los cambios en SQL Server
        return affected_rows #devuelve el número de filas afectadas
    except pyodbc.Error as exc:
        # Si SQL Server rechaza la operación (constraints, triggers, etc.), revierte cualquier cambio parcial
        conn.rollback()  # Revierte cualquier cambio parcial en caso de error
        raise DatabaseError(f"Error al guardar cambios en la base de datos: {exc}") from exc
    finally:
        #siempre cierra el cursor y la conexion para no dejar conexiones abiertas
        cursor.close()
        conn.close()


def call_procedure(proc_name: str, params: Sequence[Any] = ()) -> list[dict[str, Any]]:
    # Ejecuta un procedimiento almacenado en SQL Server (como sp_generar_factura)[cite: 2]
    """
    Ejecuta un procedimiento almacenado que puede modificar datos y retornar un SELECT.
    """
    conn = get_connection()  # Abre la conexión
    cursor = conn.cursor()  # Crea el cursor
    try:
        placeholders = ", ".join("?" for _ in params)  # Genera tantos '?' como parámetros reciba (ej: "?, ?")
        sql = f"EXEC {proc_name} {placeholders}".strip()  # Arma la llamada EXEC nombre_sp ?, ...
        cursor.execute(sql, params)  # Ejecuta el procedimiento almacenado pasando los parámetros

        result_rows: list[dict[str, Any]] = []  # Lista donde guardaremos filas si el SP devuelve un SELECT
        if cursor.description is not None:
            # cursor.description existe solo si el procedimiento devolvió un conjunto de filas (como el SELECT final de sp_generar_factura)[cite: 2]
            rows = cursor.fetchall()  # Lee las filas devueltas por el procedimiento
            result_rows = [_row_to_dict(cursor, row) for row in rows]  # Las convierte a diccionarios

        conn.commit()  # Confirma los cambios hechos por el procedimiento almacenado
        return result_rows  # Retorna las filas obtenidas (o lista vacía si el SP no devolvió SELECT)
    except pyodbc.Error as exc:
        # Si el SP hace THROW / RAISERROR o falla en SQL Server, deshace la transacción y lanza DatabaseError
        conn.rollback()
        raise DatabaseError(f"Error al ejecutar {proc_name}: {exc}") from exc
    finally:
        # Cierra cursor y conexión
        cursor.close()
        conn.close()



        ##----------------------- PACIENTES -----------------------##

def get_pacientes(filtro: str = "") -> list[dict[str, Any]]:
    # Consulta pacientes de dbo.Pacientes, si hay texto en filtro, busca por nombre, apellido o cedula
    """Consulta pacientes de dbo.Pacientes, si hay texto en filtro, busca por nombre, apellido o cedula."""
    if filtro.strip(): # verifica si el usuario escribio algo distinto a espacios en blanco
        like = f"%{filtro.strip()}%" # prepara el comodin %texto% para busqueda parcial con LIKE en SQL
        query = """
                SELECT ID_paciente, 
                Nombres, 
                Apellidos, 
                Cedula, 
                Telefono, 
                Correo,
                Fecha_de_nacimiento, 
                Fecha_de_registro
                FROM dbo.Pacientes
            WHERE Nombres LIKE ? OR Apellidos LIKE ? OR Cedula LIKE ?
            ORDER BY Apellidos, Nombres;
        """ #consulta filtrada ordenando alphabeticamente por apellido y nombre
        return fetch_all(query, (like, like, like)) # pasa "like" tres veces porque hay tres signos ? en el WHERE

    query = """
            SELECT ID_paciente, 
            Nombres, 
            Apellidos, 
            Cedula, 
            Telefono, 
            Correo,
            Fecha_de_nacimiento, 
            Fecha_de_registro
        FROM dbo.Pacientes
        ORDER BY Apellidos, Nombres;
    """ #consulta sin filtro ordenando alphabeticamente por apellido y nombre
    return fetch_all(query) # ejecuta la consulta y devuelve las lista de pacientes


def crear_paciente(
    nombres: str,
    apellidos: str,
    cedula: str | None,
    telefono: str | None, 
    correo: str | None,
    fecha_nacimiento: str | None,
) -> int:
    # Inserta un nuevo paciente en dbo.Pacientes y devuelve el ID generado, el trigger tgr_pacienteTelefonoCedula formatea cédula y teléfono en SQL Server
    """Inserta un paciente (el trigger formatea cédula y teléfono automáticamente)."""

    # Normalizamos cadenas vacías a None para que SQL Server guarde NULL en campos opcionales como Correo.

    nombres_limpio = nombres.strip()
    apellidos_limpio = apellidos.strip()
    cedula_limpio = cedula.strip() if cedula and cedula.strip() else None
    telefono_limpio = telefono.strip() if telefono and telefono.strip() else None
    correo_limpio = correo.strip() if correo and correo.strip() else None
    fecha_limpia = fecha_nacimiento.strip() if fecha_nacimiento and fecha_nacimiento.strip() else None

    query = """
        INSERT INTO dbo.Pacientes 
            (Nombres, Apellidos, Cedula, Telefono, Correo, Fecha_de_nacimiento)
        VALUES (?, ?, ?, ?, ?, ?);
    """ # Sentencia INSERT con 6 columnas y 6 marcadores '?'
    return execute_query(
        query,
          (nombres_limpio, 
          apellidos_limpio, 
          cedula_limpio, 
          telefono_limpio, 
          correo_limpio, 
          fecha_limpia,
        ),
    ) #ejecuta y devuelve filas afectadas (1 si se insertó correctamente, 0 si no)


def actualizar_paciente(
    id_paciente: int,
    nombres: str,
    apellidos: str,
    cedula: str | None,
    telefono: str | None,
    correo: str | None,
    fecha_nacimiento: str | None,
) -> int:
    """
    Actualiza un paciente existente por ID_paciente y devuelve las filas afectadas.
    Al ejecutar UPDATE, el trigger tgr_pacienteTelefonoCedula vuelve a formatear cédula y teléfono.
    """
    nombres_limpio = nombres.strip()
    apellidos_limpio = apellidos.strip()
    cedula_limpio = cedula.strip() if cedula and cedula.strip() else None
    telefono_limpio = telefono.strip() if telefono and telefono.strip() else None
    correo_limpio = correo.strip() if correo and correo.strip() else None
    fecha_limpia = fecha_nacimiento.strip() if fecha_nacimiento and fecha_nacimiento.strip() else None

    query = """
        UPDATE dbo.Pacientes
        SET
            Nombres = ?,
            Apellidos = ?,
            Cedula = ?,
            Telefono = ?,
            Correo = ?,
            Fecha_de_nacimiento = ?
        WHERE ID_paciente = ?;
    """
    # El orden de la tupla debe coincidir exactamente con el orden de los '?' en SET y WHERE.
    return execute_query(
        query,
        (
            nombres_limpio,
            apellidos_limpio,
            cedula_limpio,
            telefono_limpio,
            correo_limpio,
            fecha_limpia,
            int(id_paciente),
        ),
    )


def eliminar_paciente(id_paciente: int) -> int:
    """
    Elimina un paciente por ID_paciente y devuelve las filas afectadas.
    Si el paciente tiene citas o facturas vinculadas, SQL Server lanzará un error de clave foránea
    que execute_query convertirá en DatabaseError.
    """
    query = "DELETE FROM dbo.Pacientes WHERE ID_paciente = ?;"
    return execute_query(query, (int(id_paciente),))


    

##----------------------- PROFESIONALES -----------------------##

def get_profesionales(solo_activos: bool = True) -> list[dict[str, Any]]:
    # obtiene la lista de profesionales, por defecto solo trae los que tienen activo = 1.
    """Lista profesionales de la clinica."""
    query = """
        SELECT ID_profesional, Nombres, Apellidos, Cedula, Telefono, Correo,
                Fecha_de_nacimiento, Fecha_de_registro, Porcentaje_de_comision, Activo
        FROM dbo.Profesionales
        """ # Columnas principales de la tabla Profesionales
    if solo_activos:
        query += "WHERE Activo = 1 " # filtra solo profesionales activos si solo_activos es True
    query += "ORDER BY Apellidos, Nombres;" # ordena por apellido y nombre
    return fetch_all(query) # devuelve los profesionales como lista de diccionarios


def crear_profesional(
    nombres: str,
    apellidos: str,
    cedula: str | None,
    telefono: str | None,
    correo: str | None,
    fecha_nacimiento: str | None,
    porcentaje_comision: float =30.0,
) -> int:
    # inserta un profesiona nuevo en dbo.Profesionales (la comision por defecto es 30%)
    """Registra un nuevo profesional con su porcentaje de comisión."""
    query = """
        INSERT INTO dbo.Profesionales 
            (Nombres, Apellidos, Cedula, Telefono, Correo,
            Fecha_de_nacimiento, Porcentaje_de_comision)
        VALUES (?, ?, ?, ?, ?, ?, ?);
    """ # Inserta los datos básicos y la comisión (entre 0 y 100 según el CHECK de la tabla)
    return execute_query(
        query, 
        (nombres, apellidos, cedula, telefono, correo, fecha_nacimiento, porcentaje_comision)
        ) #ejecuta el INSERT de forma segura



##----------------------- SERVICIOS -----------------------##

def get_servicios(solo_disponibles: bool = True) -> list[dict[str, Any]]:
    # obtiene la lista de servicios, por defecto solo trae los que tienen disponible = 1.
    """Lista servicios de la clinica."""
    query = """
        SELECT ID_servicio, Nombre, Precio, Disponible
        FROM dbo.Servicios
        """ # Columnas principales de la tabla Servicios
    if solo_disponibles:
        query += "WHERE Disponible = 1 " # filtra solo servicios disponibles para agendar/cobrar
    query += "ORDER BY Nombre;" # ordena por nombre del servicio
    return fetch_all(query) # devuelve los servicios como lista de diccionarios

def crear_servicio(nombre: str, precio: float, disponible: bool = True) -> int:
    # inserta un servicio nuevo en dbo.Servicios (precio debe ser mayor a 0 según el CHECK de la tabla)
    """Registra un nuevo servicio al catalogo de la clinica."""
    query = """
        INSERT INTO dbo.Servicios 
            (Nombre, Precio, Disponible)
        VALUES (?, ?, ?);
    """ # Inserta los datos básicos del servicio
    return execute_query(
        query, 
        (nombre, precio, 1 if disponible else 0)
        ) # convierte el booleano disponible a 1 o 0 para SQL Server y ejecuta el INSERT de forma segura


##----------------------- CITAS -----------------------##

def get_citas(inluir_papelera: bool = False) -> list[dict[str, Any]]:
    # Consulta citas uniendo Pacientes y Profesionales para mostrar nombres legibles en vez de solo IDs.
    """Lista citas con datos legibles de paciente y profesional"""
    query = """
        SELECT 
        c.ID_cita,
        c.ID_paciente, 
        p.Nombres + N' ' + p.Apellidos AS Paciente,
        pr.Nombres + N' ' + pr.Apellidos AS Profesional,
        c.Fecha_y_hora,
        c.Estado,
        c.Comentario,
        c.Activo,
        c.Fecha_eliminacion,
    FROM dbo.Citas c
    INNER JOIN dbo.Pacientes p ON c.ID_paciente = p.ID_paciente
    INNER JOIN dbo.Profesionales pr ON c.ID_profesional = pr.ID_profesional
        """ # Une Citas con Pacientes y Profesionales usando sus claves foráneas
    if not inluir_papelera:
        query += "WHERE c.Activo = 1 " # Excluye las citas enviadas a papelera (Activo = 0) salvo que se pida incluirlas
    query += "ORDER BY c.Fecha_y_hora DESC;" # ordena por fecha y hora descendente
    return fetch_all(query) # devuelve las citas como lista de diccionarios


def crear_cita(
    id_paciente: int,
    id_profesional: int,
    fecha_y_hora: datetime | str,
    comentario: str | None = None,
) -> int:
    # Agenda una cita en estado 'Programada'; si el profesional ya tiene cita activa a esa hora, el índice único lo impedirá
    """Agenda una cita (respeta el índice único de horario por profesional)."""
    query = """
        INSERT INTO dbo.Citas 
            (ID_paciente, ID_profesional, Fecha_y_hora, Estado, Comentario)
        VALUES (?, ?, ?, 'Programada', ?);
    """ # Inserta la cita inicializando Estado en 'Programada'
    return execute_query(
        query, 
        (id_paciente, id_profesional, fecha_y_hora, comentario)
        ) #ejecuta el INSERT de forma segura


def actualizar_estado_cita(id_cita: int, estado: str) -> int:
     # Cambia el estado de una cita activa ('Programada', 'Atendida' o 'Cancelada')
    """Actualiza el estado de una cita activa ('Programada', 'Atendida' o 'Cancelada')."""
    query = """
        UPDATE dbo.Citas
        SET Estado = ?
        WHERE ID_cita = ? AND Activo = 1;
    """ # Actualiza el estado de la cita solo si está activa
    return execute_query(query, (estado, id_cita)) #ejecuta el UPDATE de forma segura

def set_cita_activa(id_cita: int, activa: bool) -> int:
    # Cambia Activo entre 1 (restaurar) y 0 (enviar a papelera); el trigger Tr_citas_control maneja Fecha_eliminacion
    """Envía a papelera (activa=False) o restaura (activa=True) una cita."""
    query = """
        UPDATE dbo.Citas
        SET Activo = ?
        WHERE ID_cita = ?;
    """ # Actualiza el campo Activo de la cita
    return execute_query(query, (1 if activa else 0, id_cita)) #convierte el booleano activa a 1 o 0 para SQL Server y ejecuta el UPDATE de forma segura



##----------------------- SERVICIOS REALIZADOS Y FACTURACION -----------------------##

def registrar_servicio_realizado(
    id_cita: int,
    id_servicio: int,
    id_profesional: int,
    precio_cobrado: float,
    porcentaje_comision: float,
    comentario: str | None = None,
) -> int:
    # Registra un servicio aplicado en una cita; el trigger Trg_validar_cita_atendida exige que la cita esté 'Atendida' y activa
    """Registra un servicio realizado sobre una cita atentida y activa."""
    query = """
        INSERT INTO dbo.Servicios_realizados 
            (ID_cita, ID_servicio, ID_profesional, Precio_cobrado, Porcentaje_comision, Comentario)
        VALUES (?, ?, ?, ?, ?, ?);
    """ # guarda el servicio realizado con su precio cobrado y porcentaje de comisión del profesional
    return execute_query(
        query, (id_cita, id_servicio, id_profesional, precio_cobrado, porcentaje_comision, comentario)
    ) #ejecuta el INSERT de forma segura y activa las validaciones del trigger Trg_validar_cita_atendida


def generar_factura_cita(id_cita: int) -> dict[str, Any] | None:
    # Llama al procedimiento almacenado sp_generar_factura para crear Factura y Detalle_factura de una cita atendida[cite: 2]
    """Ejecuta el procedimiento almacenado sp_generar_factura y devuelve el resumen."""
    rows = call_procedure("dbo.sp_generar_factura", (id_cita,)) ## Ejecuta el SP pasando @ID_cita
    return rows[0] if rows else None # Deevuelve el diccionario con el resumen de la factura creada o None si no hubo filas


##----------------------- GANANCIAS DE PROFESIONALES -----------------------##

def get_detalle_ganancias_profesional(
    id_profesional: int,
    fecha_inicio: datetime | str,
    fecha_fin: datetime | str,
) -> list[dict[str, Any]]:
    # Devuelve cada servicio facturado y pagado de un profesional en un rango de fechas, con su ganancia calculada.
    """Detalle por sevicio cobrado en facturas pagadas dentro de un rango de fechas."""
    query = """
        SELECT
            pr.ID_profesional,
            pr.Nombres + N' ' + pr.Apellidos AS Profesional,
            sr.Fecha_realizacion,
            s.Nombre AS Servicio,
            f.ID_Factura,
            f.Estado AS Estado_Factura,
            df.Precio_aplicado AS Monto_Cobrado,
            sr.Porcentaje_comision,
            CAST(df.Precio_aplicado * sr.Porcentaje_comision / 100 AS DECIMAL(10,2)) AS Ganancia_Servicio
        FROM dbo.Servicios_realizados sr
        INNER JOIN dbo.Profesionales pr ON sr.ID_profesional = pr.ID_profesional
        INNER JOIN dbo.Servicios s ON sr.ID_servicio = s.ID_servicio
        INNER JOIN dbo.Detalle_factura df ON sr.ID_servicio_realizado = df.ID_servicio_realizados
        INNER JOIN dbo.Facturas f ON df.ID_factura = f.ID_factura
        WHERE pr.ID_profesional = ? 
            AND sr.Activo = 1
            AND f.Estado = 'Pagada'
            AND sr.Fecha_realizacion BETWEEN ? AND ?
        ORDER BY sr.Fecha_realizacion;
    """    # Une servicios realizados, profesional, catálogo de servicios, detalle y factura filtrando por facturas 'Pagada'
    return fetch_all(query, (id_profesional, fecha_inicio, fecha_fin)) # Retorna la lista detallada de ganancias



def get_resumen_ganancias_profesional(
    id_profesional: int,
    fecha_inicio: datetime | str,
    fecha_fin: datetime | str,
) -> dict[str, Any] | None:
    # Calcula el total facturado pagado y el monto total a pagar al profesional en el período indicado[cite: 3]
    """Total facturado y total a pagar al profesional en el período indicado."""
    query = """
        SELECT
            pr.ID_profesional,
            pr.Nombres + N' ' + pr.Apellidos AS Profesional,
            COUNT(sr.ID_Servicios_realizados) AS Servicios_Cobrados,
            SUM(df.Precio_aplicado) AS Total_Facturado_Pagado,
            CAST(SUM(df.Precio_aplicado * (sr.Porcentaje_comision / 100.0)) AS DECIMAL(10,2)) AS Total_A_Pagar
        FROM dbo.Servicios_realizados sr
        INNER JOIN dbo.Profesionales pr ON sr.ID_profesional = pr.ID_profesional
        INNER JOIN dbo.Detalle_factura df ON sr.ID_Servicios_realizados = df.ID_Servicios_realizados
        INNER JOIN dbo.Facturas f ON df.ID_Factura = f.ID_Factura
        WHERE sr.ID_profesional = ?
          AND sr.Activo = 1
          AND f.Estado = 'Pagada'
          AND sr.Fecha_realizacion BETWEEN ? AND ?
        GROUP BY pr.ID_profesional, pr.Nombres, pr.Apellidos;
    """  # Agrupa por profesional para obtener conteo de servicios, total facturado y total de comisión a pagar[cite: 3]
    return fetch_one(query, (id_profesional, fecha_inicio, fecha_fin))  # Retorna un diccionario con el resumen o None si no hay datos