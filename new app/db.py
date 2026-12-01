# Ricardo Almonte, matricula 2019-2079

# Capa de acceso a datos (SQL Server) para la base de datos FinalClinicaDental.

from __future__ import annotations

from datetime import date, datetime, timedelta  # tipos para manejar fechas y horas
from typing import Any, Sequence  # tipos para documentar parametros y retornos

import pyodbc  # libreria para conectarse a SQL Server

from config import CONNECTION_STRING  # cadena de conexion definida en config.py


class DatabaseError(Exception):
    """Error controlado de base de datos para mostrar mensajes claros en la UI."""


##----------------------- FUNCIONES GENERALES -----------------------##

def get_connection() -> pyodbc.Connection:
    """Abre y devuelve una conexion nueva hacia SQL Server."""
    try:
        return pyodbc.connect(CONNECTION_STRING, timeout=5)
    except pyodbc.Error as exc:
        raise DatabaseError(f"No se pudo conectar a SQL Server: {exc}") from exc


def _row_to_dict(cursor: pyodbc.Cursor, row: pyodbc.Row) -> dict[str, Any]:
    """Convierte una fila de pyodbc en un diccionario {nombre_columna: valor}."""
    columnas = [columna[0] for columna in cursor.description]
    return dict(zip(columnas, row))


def fetch_all(query: str, params: Sequence[Any] = ()) -> list[dict[str, Any]]:
    """Ejecuta un SELECT y devuelve todas las filas como lista de diccionarios."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(query, params)  # los '?' se sustituyen de forma segura por params
        return [_row_to_dict(cursor, fila) for fila in cursor.fetchall()]
    except pyodbc.Error as exc:
        raise DatabaseError(f"Error al ejecutar la consulta: {exc}") from exc
    finally:
        cursor.close()
        conn.close()


def fetch_one(query: str, params: Sequence[Any] = ()) -> dict[str, Any] | None:
    """Devuelve la primera fila de un SELECT, o None si no hay resultados."""
    filas = fetch_all(query, params)
    return filas[0] if filas else None


def execute_query(query: str, params: Sequence[Any] = ()) -> int:
    """Ejecuta un INSERT, UPDATE o DELETE y devuelve las filas afectadas (commit o rollback)."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(query, params)
        afectadas = cursor.rowcount
        while cursor.nextset():  # recorre el resto de respuestas para no perder errores de triggers
            pass
        conn.commit()
        return afectadas
    except pyodbc.Error as exc:
        conn.rollback()
        raise DatabaseError(f"Error al guardar cambios en la base de datos: {exc}") from exc
    finally:
        cursor.close()
        conn.close()


def call_procedure(proc_name: str, params: Sequence[Any] = ()) -> list[dict[str, Any]]:
    """Ejecuta un procedimiento almacenado y devuelve las filas de su SELECT (si tiene)."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        marcadores = ", ".join("?" for _ in params)
        cursor.execute(f"EXEC {proc_name} {marcadores}".strip(), params)
        filas: list[dict[str, Any]] = []
        if cursor.description is not None:
            filas = [_row_to_dict(cursor, fila) for fila in cursor.fetchall()]
        while cursor.nextset():
            pass
        conn.commit()
        return filas
    except pyodbc.Error as exc:
        conn.rollback()
        raise DatabaseError(f"Error al ejecutar {proc_name}: {exc}") from exc
    finally:
        cursor.close()
        conn.close()


def _opcional(texto: str | None) -> str | None:
    """Convierte textos vacios en None para guardar NULL."""
    return texto.strip() if texto and texto.strip() else None


##----------------------- PACIENTES -----------------------##

def get_pacientes(filtro: str = "") -> list[dict[str, Any]]:
    """Lista pacientes; si hay filtro busca por nombre, apellido o cedula."""
    query = """
        SELECT ID_paciente, Nombres, Apellidos, Cedula, Telefono, Correo,
               Fecha_de_nacimiento, Fecha_de_registro
        FROM dbo.Pacientes
    """
    params: tuple = ()
    if filtro.strip():
        like = f"%{filtro.strip()}%"
        query += "WHERE Nombres LIKE ? OR Apellidos LIKE ? OR Cedula LIKE ? "
        params = (like, like, like)
    query += "ORDER BY Apellidos, Nombres;"
    return fetch_all(query, params)


def crear_paciente(nombres, apellidos, cedula, telefono, correo, fecha_nacimiento) -> int:
    """Inserta un paciente (un trigger formatea cedula y telefono)."""
    query = """
        INSERT INTO dbo.Pacientes
            (Nombres, Apellidos, Cedula, Telefono, Correo, Fecha_de_nacimiento)
        VALUES (?, ?, ?, ?, ?, ?);
    """
    return execute_query(query, (
        nombres.strip(), apellidos.strip(), _opcional(cedula), _opcional(telefono),
        _opcional(correo), _opcional(fecha_nacimiento),
    ))


def actualizar_paciente(id_paciente, nombres, apellidos, cedula, telefono, correo, fecha_nacimiento) -> int:
    """Actualiza un paciente por su ID."""
    query = """
        UPDATE dbo.Pacientes
        SET Nombres = ?, Apellidos = ?, Cedula = ?, Telefono = ?, Correo = ?, Fecha_de_nacimiento = ?
        WHERE ID_paciente = ?;
    """
    return execute_query(query, (
        nombres.strip(), apellidos.strip(), _opcional(cedula), _opcional(telefono),
        _opcional(correo), _opcional(fecha_nacimiento), int(id_paciente),
    ))


def eliminar_paciente(id_paciente: int) -> int:
    """Elimina un paciente; las claves foraneas lo impiden si tiene citas o facturas."""
    return execute_query("DELETE FROM dbo.Pacientes WHERE ID_paciente = ?;", (int(id_paciente),))


##----------------------- PROFESIONALES -----------------------##

def get_profesionales(solo_activos: bool = True) -> list[dict[str, Any]]:
    """Lista los profesionales de la clinica."""
    query = """
        SELECT ID_profesional, Nombres, Apellidos, Cedula, Telefono, Correo,
               Fecha_de_nacimiento, Fecha_de_registro, Porcentaje_de_comision, Activo
        FROM dbo.Profesionales
    """
    if solo_activos:
        query += "WHERE Activo = 1 "
    query += "ORDER BY Apellidos, Nombres;"
    return fetch_all(query)


def crear_profesional(nombres, apellidos, cedula, telefono, correo, fecha_nacimiento,
                      porcentaje_comision: float = 30.0) -> int:
    """Registra un profesional con su porcentaje de comision."""
    query = """
        INSERT INTO dbo.Profesionales
            (Nombres, Apellidos, Cedula, Telefono, Correo, Fecha_de_nacimiento, Porcentaje_de_comision)
        VALUES (?, ?, ?, ?, ?, ?, ?);
    """
    return execute_query(query, (
        nombres.strip(), apellidos.strip(), _opcional(cedula), _opcional(telefono),
        _opcional(correo), _opcional(fecha_nacimiento), porcentaje_comision,
    ))


def actualizar_profesional(id_profesional, nombres, apellidos, cedula, telefono, correo,
                           fecha_nacimiento, porcentaje_comision) -> int:
    """Actualiza un profesional. La nueva comision aplica a los servicios que se registren despues."""
    query = """
        UPDATE dbo.Profesionales
        SET Nombres = ?, Apellidos = ?, Cedula = ?, Telefono = ?, Correo = ?,
            Fecha_de_nacimiento = ?, Porcentaje_de_comision = ?
        WHERE ID_profesional = ?;
    """
    return execute_query(query, (
        nombres.strip(), apellidos.strip(), _opcional(cedula), _opcional(telefono),
        _opcional(correo), _opcional(fecha_nacimiento), porcentaje_comision, int(id_profesional),
    ))


def set_profesional_activo(id_profesional: int, activo: bool) -> int:
    """Activa o desactiva un profesional sin borrar su historial."""
    query = "UPDATE dbo.Profesionales SET Activo = ? WHERE ID_profesional = ?;"
    return execute_query(query, (1 if activo else 0, int(id_profesional)))


def eliminar_profesional(id_profesional: int) -> int:
    """Elimina un profesional que no tenga citas ni servicios registrados."""
    return execute_query("DELETE FROM dbo.Profesionales WHERE ID_profesional = ?;", (int(id_profesional),))


##----------------------- SERVICIOS -----------------------##

def get_servicios(solo_disponibles: bool = True) -> list[dict[str, Any]]:
    """Lista el catalogo de servicios."""
    query = "SELECT ID_servicio, Nombre, Precio, Disponible FROM dbo.Servicios "
    if solo_disponibles:
        query += "WHERE Disponible = 1 "
    query += "ORDER BY Nombre;"
    return fetch_all(query)


def crear_servicio(nombre: str, precio: float, disponible: bool = True) -> int:
    """Registra un servicio nuevo."""
    query = "INSERT INTO dbo.Servicios (Nombre, Precio, Disponible) VALUES (?, ?, ?);"
    return execute_query(query, (nombre.strip(), precio, 1 if disponible else 0))


def actualizar_servicio(id_servicio: int, nombre: str, precio: float, disponible: bool) -> int:
    """Actualiza nombre, precio y disponibilidad de un servicio."""
    query = "UPDATE dbo.Servicios SET Nombre = ?, Precio = ?, Disponible = ? WHERE ID_servicio = ?;"
    return execute_query(query, (nombre.strip(), precio, 1 if disponible else 0, int(id_servicio)))


def eliminar_servicio(id_servicio: int) -> int:
    """Elimina un servicio que nunca se haya registrado en una cita."""
    return execute_query("DELETE FROM dbo.Servicios WHERE ID_servicio = ?;", (int(id_servicio),))


##----------------------- CITAS -----------------------##

def get_citas(incluir_papelera: bool = False) -> list[dict[str, Any]]:
    """Lista citas con los nombres del paciente y del profesional."""
    query = """
        SELECT c.ID_cita, c.ID_paciente, c.ID_profesional,
               p.Nombres + N' ' + p.Apellidos AS Paciente,
               pr.Nombres + N' ' + pr.Apellidos AS Profesional,
               c.Fecha_y_hora, c.Estado, c.Comentario, c.Activo, c.Fecha_eliminacion,
               CASE WHEN EXISTS (
                   SELECT 1 FROM dbo.Servicios_realizados sr
                   INNER JOIN dbo.Detalle_factura df
                       ON df.ID_Servicios_realizados = sr.ID_Servicios_realizados
                   WHERE sr.ID_cita = c.ID_cita
               ) THEN 1 ELSE 0 END AS Facturada
        FROM dbo.Citas c
        INNER JOIN dbo.Pacientes p ON c.ID_paciente = p.ID_paciente
        INNER JOIN dbo.Profesionales pr ON c.ID_profesional = pr.ID_profesional
    """
    if not incluir_papelera:
        query += "WHERE c.Activo = 1 "
    query += "ORDER BY c.Fecha_y_hora DESC;"
    return fetch_all(query)


def crear_cita(id_paciente: int, id_profesional: int, fecha_y_hora: str, comentario: str | None = None) -> int:
    """Agenda una cita (el indice unico impide repetir horario por profesional)."""
    query = """
        INSERT INTO dbo.Citas (ID_paciente, ID_profesional, Fecha_y_hora, Estado, Comentario)
        VALUES (?, ?, ?, 'Programada', ?);
    """
    return execute_query(query, (id_paciente, id_profesional, fecha_y_hora, _opcional(comentario)))


def actualizar_cita(id_cita: int, id_paciente: int, id_profesional: int,
                    fecha_y_hora: str, comentario: str | None = None) -> int:
    """Modifica o reprograma una cita activa en estado 'Programada'."""
    query = """
        UPDATE dbo.Citas
        SET ID_paciente = ?, ID_profesional = ?, Fecha_y_hora = ?, Comentario = ?
        WHERE ID_cita = ? AND Activo = 1 AND Estado = 'Programada';
    """
    return execute_query(
        query, (id_paciente, id_profesional, fecha_y_hora, _opcional(comentario), int(id_cita))
    )


def actualizar_estado_cita(id_cita: int, estado: str) -> int:
    """Cambia el estado de una cita activa ('Programada', 'Atendida' o 'Cancelada')."""
    query = "UPDATE dbo.Citas SET Estado = ? WHERE ID_cita = ? AND Activo = 1;"
    return execute_query(query, (estado, int(id_cita)))


def set_cita_activa(id_cita: int, activa: bool) -> int:
    """Envia una cita a la papelera (False) o la restaura (True)."""
    query = "UPDATE dbo.Citas SET Activo = ? WHERE ID_cita = ?;"
    return execute_query(query, (1 if activa else 0, int(id_cita)))


def eliminar_cita(id_cita: int) -> None:
    """Borra definitivamente una cita sin facturas (sp_eliminar_cita)."""
    call_procedure("dbo.sp_eliminar_cita", (int(id_cita),))


def purgar_papelera() -> int:
    """Borra las citas con mas de 30 dias en la papelera y devuelve cuantas fueron."""
    filas = call_procedure("dbo.sp_purgar_papelera")
    return filas[0]["Citas_borradas"] if filas else 0


##----------------------- SERVICIOS REALIZADOS -----------------------##

def get_servicios_realizados(id_cita: int) -> list[dict[str, Any]]:
    """Lista los servicios registrados en una cita e indica si ya estan facturados."""
    query = """
        SELECT sr.ID_Servicios_realizados, s.Nombre AS Servicio, sr.Precio_cobrado, sr.Comentario,
               CASE WHEN df.ID_Detalle IS NULL THEN 0 ELSE 1 END AS Facturado
        FROM dbo.Servicios_realizados sr
        INNER JOIN dbo.Servicios s ON sr.ID_servicio = s.ID_servicio
        LEFT JOIN dbo.Detalle_factura df
            ON df.ID_Servicios_realizados = sr.ID_Servicios_realizados AND df.Anulado = 0
        WHERE sr.ID_cita = ? AND sr.Activo = 1
        ORDER BY sr.ID_Servicios_realizados;
    """
    return fetch_all(query, (int(id_cita),))


def registrar_servicio_realizado(id_cita: int, id_servicio: int, id_profesional: int,
                                 precio_cobrado: float, porcentaje_comision: float,
                                 comentario: str | None = None) -> int:
    """Registra un servicio en una cita atendida y activa."""
    query = """
        INSERT INTO dbo.Servicios_realizados
            (ID_cita, ID_servicio, ID_profesional, Precio_cobrado, Porcentaje_comision, Comentario)
        VALUES (?, ?, ?, ?, ?, ?);
    """
    return execute_query(query, (
        id_cita, id_servicio, id_profesional, precio_cobrado, porcentaje_comision, _opcional(comentario)
    ))


def quitar_servicio_realizado(id_servicio_realizado: int) -> int:
    """Quita (desactiva) un servicio registrado que no este en una factura vigente."""
    query = """
        UPDATE dbo.Servicios_realizados
        SET Activo = 0, Fecha_eliminacion = CURRENT_TIMESTAMP
        WHERE ID_Servicios_realizados = ?
          AND NOT EXISTS (
              SELECT 1 FROM dbo.Detalle_factura df
              WHERE df.ID_Servicios_realizados = ? AND df.Anulado = 0
          );
    """
    return execute_query(query, (int(id_servicio_realizado), int(id_servicio_realizado)))


##----------------------- FACTURAS -----------------------##

def generar_factura_cita(id_cita: int, estado: str = "Pagada") -> dict[str, Any] | None:
    """Genera la factura de los servicios pendientes de una cita (sp_generar_factura)."""
    filas = call_procedure("dbo.sp_generar_factura", (int(id_cita), estado))
    return filas[0] if filas else None


def get_facturas(estado: str | None = None, paciente: str = "") -> list[dict[str, Any]]:
    """Lista facturas, con filtro opcional por estado y por nombre del paciente."""
    query = """
        SELECT f.ID_Factura, f.Fecha_factura, f.Total, f.Estado,
               p.Nombres + N' ' + p.Apellidos AS Paciente
        FROM dbo.Facturas f
        INNER JOIN dbo.Pacientes p ON f.ID_paciente = p.ID_paciente
        WHERE 1 = 1
    """
    params: list[Any] = []
    if estado:
        query += "AND f.Estado = ? "
        params.append(estado)
    if paciente.strip():
        query += "AND p.Nombres + N' ' + p.Apellidos LIKE ? "
        params.append(f"%{paciente.strip()}%")
    query += "ORDER BY f.ID_Factura DESC;"
    return fetch_all(query, params)


def get_detalle_factura(id_factura: int) -> list[dict[str, Any]]:
    """Lineas de una factura."""
    query = """
        SELECT s.Nombre AS Servicio, df.Precio_aplicado,
               pr.Nombres + N' ' + pr.Apellidos AS Profesional
        FROM dbo.Detalle_factura df
        INNER JOIN dbo.Servicios_realizados sr ON df.ID_Servicios_realizados = sr.ID_Servicios_realizados
        INNER JOIN dbo.Servicios s ON sr.ID_servicio = s.ID_servicio
        INNER JOIN dbo.Profesionales pr ON sr.ID_profesional = pr.ID_profesional
        WHERE df.ID_Factura = ?
        ORDER BY df.ID_Detalle;
    """
    return fetch_all(query, (int(id_factura),))


def cambiar_estado_factura(id_factura: int, estado: str) -> None:
    """Marca una factura como 'Pagada' o 'Anulada' (sp_cambiar_estado_factura)."""
    call_procedure("dbo.sp_cambiar_estado_factura", (int(id_factura), estado))


##----------------------- GANANCIAS DE PROFESIONALES -----------------------##

def _dia_siguiente(fecha: datetime | date | str) -> str:
    # Sirve para incluir completo el ultimo dia del rango (todas sus horas)
    return (date.fromisoformat(str(fecha)[:10]) + timedelta(days=1)).isoformat()


def get_detalle_ganancias_profesional(id_profesional, fecha_inicio, fecha_fin) -> list[dict[str, Any]]:
    """Detalle de cada servicio cobrado en facturas pagadas dentro del rango."""
    query = """
        SELECT sr.Fecha_realizacion, s.Nombre AS Servicio, f.ID_Factura,
               df.Precio_aplicado AS Monto_Cobrado, sr.Porcentaje_comision,
               CAST(df.Precio_aplicado * sr.Porcentaje_comision / 100 AS DECIMAL(10,2)) AS Ganancia_Servicio
        FROM dbo.Servicios_realizados sr
        INNER JOIN dbo.Servicios s ON sr.ID_servicio = s.ID_servicio
        INNER JOIN dbo.Detalle_factura df ON sr.ID_Servicios_realizados = df.ID_Servicios_realizados
        INNER JOIN dbo.Facturas f ON df.ID_Factura = f.ID_Factura
        WHERE sr.ID_profesional = ?
          AND sr.Activo = 1
          AND f.Estado = 'Pagada'
          AND sr.Fecha_realizacion >= ? AND sr.Fecha_realizacion < ?
        ORDER BY sr.Fecha_realizacion;
    """
    return fetch_all(query, (id_profesional, fecha_inicio, _dia_siguiente(fecha_fin)))


def get_resumen_ganancias_profesional(id_profesional, fecha_inicio, fecha_fin) -> dict[str, Any] | None:
    """Total facturado y total a pagar al profesional en el periodo."""
    query = """
        SELECT COUNT(sr.ID_Servicios_realizados) AS Servicios_Cobrados,
               SUM(df.Precio_aplicado) AS Total_Facturado_Pagado,
               CAST(SUM(df.Precio_aplicado * (sr.Porcentaje_comision / 100.0)) AS DECIMAL(10,2)) AS Total_A_Pagar
        FROM dbo.Servicios_realizados sr
        INNER JOIN dbo.Detalle_factura df ON sr.ID_Servicios_realizados = df.ID_Servicios_realizados
        INNER JOIN dbo.Facturas f ON df.ID_Factura = f.ID_Factura
        WHERE sr.ID_profesional = ?
          AND sr.Activo = 1
          AND f.Estado = 'Pagada'
          AND sr.Fecha_realizacion >= ? AND sr.Fecha_realizacion < ?
        GROUP BY sr.ID_profesional;
    """
    return fetch_one(query, (id_profesional, fecha_inicio, _dia_siguiente(fecha_fin)))
