# db.py
import pyodbc
from configDB import CONNECTION_STRING


def get_connection():
    return pyodbc.connect(CONNECTION_STRING)


def obtener_servicios():
    query = """
        SELECT ID_servicio, Nombre, Precio, Disponible
        FROM dbo.Servicios
        ORDER BY ID_servicio;
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query)
        return cursor.fetchall()


def generar_factura(id_cita: int):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("EXEC dbo.sp_generar_factura @ID_cita = ?;", (id_cita,))
        conn.commit()