TRABAJO FINAL - SOF-108 BASE DE DATOS
Sistema de gestion para una clinica dental
Estudiante: Ricardo Antonio Almonte D'Oleo - Matricula 2019-2079

=====================================================================
CONTENIDO
=====================================================================
base de datos/FinalClinicaDental.sql ---- Crea la base FinalClinicaDental completa: tablas,
                                          restricciones, funciones, triggers, vista de pagos
                                          y procedimientos
base de datos/datos_pacientes.sql ------- Datos ficticios (5 pacientes)
base de datos/datos_profesionales.sql --- Datos ficticios (5 profesionales)
base de datos/datos_servicios.sql ------- Datos ficticios: 5 servicios con sus precios
base de datos/datos_citas_facturas.sql -- Datos ficticios: citas, servicios realizados y 3 facturas
base de datos/consultas_obligatorias.sql  Catalogo, agenda por profesional, detalle de factura
                                          y total a pagar por profesional en un periodo

app/app.py ------------ Interfaz grafica (pestanas: Pacientes, Profesionales,
                            Servicios, Citas, Facturacion, Facturas y Pagos)
app/db.py ------------- Acceso a la base de datos (consultas y guardado)
app/config.py --------- Conexion a SQL Server (sin contrasenas reales)
app/selectores.py ----- Calendario y reloj para elegir fecha y hora

Documentacion/ ------------ Informe tecnico (PDF)

=====================================================================
REQUISITOS
=====================================================================
- Windows con SQL Server (puede ser Express) y SQL Server Management Studio (SSMS)
- Python 3.10 o superior
- ODBC Driver 17 o 18 for SQL Server
- Librerias de Python:   pip install customtkinter pyodbc

=====================================================================
PASOS PARA EJECUTAR
=====================================================================
1. Abrir SSMS y conectarse al servidor. Anotar el "Nombre del servidor".
2. Abrir y ejecutar COMPLETO (F5), en este orden:
      base de datos/FinalClinicaDental.sql
      base de datos/datos_pacientes.sql
      base de datos/datos_profesionales.sql
      base de datos/datos_servicios.sql
      base de datos/datos_citas_facturas.sql
      base de datos/consultas_obligatorias.sql   (opcional: muestra los resultados)
3. Abrir app/config.py y escribir el nombre del servidor en SERVIDOR.
   Ejemplos: r"localhost"   r"localhost\SQLEXPRESS"   r"NOMBRE-PC\SQLEXPRESS"
   USUARIO y CLAVE se dejan vacios: se usa la autenticacion de Windows.
4. En una terminal, dentro de la carpeta "app":
      python app.py


=====================================================================
GUION DE LA DEMOSTRACION
=====================================================================
1. Pestana Servicios: mostrar catalogo con precio y disponibilidad.
2. Pestana Citas: crear una cita (paciente, profesional, fecha en el calendario,
   hora en el reloj) y guardar.
3. Repetir la misma cita (mismo profesional, fecha y hora): la base la rechaza.
4. Marcar la cita como Atendida.
5. Pestana Facturacion: elegir la cita y registrar DOS servicios realizados.
6. Pulsar Generar Factura. En la pestana Facturas, Ver muestra el detalle y el total.
7. Pestana Pagos: elegir el profesional y un rango de fechas que incluya la cita para
   ver el monto a pagar (precio facturado x porcentaje de comision / 100; solo
   facturas Pagada). Usa la vista vw_pagos_profesionales, la misma de la consulta SQL 4.
8. En SSMS comprobar que quedo guardado:
      SELECT * FROM dbo.Citas;
      SELECT * FROM dbo.Servicios_realizados;
      SELECT * FROM dbo.Facturas;
