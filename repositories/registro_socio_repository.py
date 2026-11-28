

# Importamos el conector de MySQL para manejar sus excepciones.
import mysql.connector

# Importamos la función encargada de establecer la conexión.
from connection import obtener_conexion


class RegistroSocioRepository:
    """
    Repositorio encargado de registrar una persona como usuario
    y como socio dentro de una misma transacción.

    Utiliza una única conexión para insertar los registros
    en las tablas usuarios y socios.

    Si alguna inserción falla, se revierten ambas operaciones.
    """

    def registrar(self, usuario, socio):
        """
        Registra un usuario y su correspondiente socio.

        Parámetros:
            usuario: objeto de la clase Usuario.
            socio: objeto de la clase Socio.

        Retorna:
            True si ambas inserciones se realizaron correctamente.
            False si ocurrió un error.
        """

        conexion = None
        cursor = None

        try:
            # Solicitamos una única conexión con la base de datos.
            conexion = obtener_conexion()

            if conexion is None:
                return False

            # Creamos un cursor para ejecutar ambas inserciones.
            cursor = conexion.cursor()

            # --------------------------------------------------
            # 1. REGISTRAR EL USUARIO
            # --------------------------------------------------

            consulta_usuario = """
                INSERT INTO usuarios (
                    dni,
                    nombre,
                    apellido,
                    telefono,
                    email,
                    password_hash,
                    rol,
                    activo
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """

            valores_usuario = (
                usuario.dni,
                usuario.nombre,
                usuario.apellido,
                usuario.telefono,
                usuario.email,
                usuario.password_hash,
                usuario.rol,
                False
            )

            cursor.execute(consulta_usuario, valores_usuario)

            # --------------------------------------------------
            # 2. REGISTRAR EL SOCIO
            # --------------------------------------------------

            consulta_socio = """
                INSERT INTO socios (
                    dni,
                    fecha_alta,
                    activo
                )
                VALUES (%s, %s, %s)
            """

            valores_socio = (
                socio.dni,
                socio.fecha_alta,
                False
            )

            cursor.execute(consulta_socio, valores_socio)

            # --------------------------------------------------
            # 3. CONFIRMAR AMBAS INSERCIONES
            # --------------------------------------------------

            # Solamente confirmamos cuando las dos inserciones
            # se ejecutaron correctamente.
            conexion.commit()

            return True

        except mysql.connector.Error as error:
            print(f"Error al registrar el usuario y socio: {error}")

            # Si alguna inserción falla, deshacemos toda la operación.
            if conexion is not None:
                conexion.rollback()

            return False

        finally:
            # Liberamos los recursos utilizados.
            if cursor is not None:
                cursor.close()

            if conexion is not None:
                conexion.close()







'''
Este repositorio se encargará de insertar los registros en ambas tablas utilizando 
una única conexión y una única transacción.

                        Datos del nuevo socio
                                ⬇️
                        Insertar en usuarios
                    Rol SOCIO · Cuenta inactiva
                                ⬇️
                        Insertar en socios
                    Mismo DNI · Socio inactivo
                    ⬇️                      ⬇️
                COMMIT                      ROLLBACK
        Ambos registros guardados       Se deshacen ambas inser

'''