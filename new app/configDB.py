#Ricardo Almonte, matricula 2019-2079

# Esta es la conexión a la base de datos.

# configDB.py
SERVER = r"LA_QUESOBREVIVI" 
DATABASE = "DentalClinicaDB"
DRIVER = "{ODBC Driver 18 for SQL Server}"

CONNECTION_STRING = (
    f"DRIVER={DRIVER};"
    f"SERVER={SERVER};"
    f"DATABASE={DATABASE};"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)