from main import conectar

try:
    conexion = conectar()

    cursor = conexion.cursor()
    cursor.execute("SELECT DB_NAME(), @@SERVERNAME")

    resultado = cursor.fetchone()

    print("Conexión establecida correctamente")
    print("Base de datos:", resultado[0])
    print("Servidor:", resultado[1])

    conexion.close()

except Exception as error:
    print("Error de conexión:")
    print(error)