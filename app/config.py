# Ricardo Almonte, matricula 2019-2079

# Configuracion de la conexion a SQL Server. Normalmente solo hay que cambiar SERVIDOR.

import pyodbc

# Copia aqui el "Nombre del servidor" que aparece al conectarte en SQL Server Management Studio.
# Ejemplos:  r"localhost"   r"localhost\SQLEXPRESS"   r"NOMBRE-PC\SQLEXPRESS"
SERVIDOR = r"LA_QUESOBREVIVI"

BASE_DE_DATOS = "FinalClinicaDental"

# Deja ambos vacios para usar la autenticacion de Windows.
USUARIO = ""
CLAVE = ""


def _elegir_driver() -> str:
    """Usa el driver ODBC de SQL Server mas reciente que este instalado."""
    instalados = pyodbc.drivers()
    for nombre in ("ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server"):
        if nombre in instalados:
            return nombre
    return "ODBC Driver 17 for SQL Server"


def _crear_cadena() -> str:
    driver = _elegir_driver()
    partes = [f"DRIVER={{{driver}}}", f"SERVER={SERVIDOR}", f"DATABASE={BASE_DE_DATOS}"]
    if USUARIO:
        partes += [f"UID={USUARIO}", "PWD={" + CLAVE.replace("}", "}}") + "}"]
    else:
        partes.append("Trusted_Connection=yes")
    if driver.startswith("ODBC Driver"):
        partes.append("TrustServerCertificate=yes")  # servidor local sin certificado propio
    return ";".join(partes) + ";"


CONNECTION_STRING = _crear_cadena()
