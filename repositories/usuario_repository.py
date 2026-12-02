

# Importamos el conector de MySQL para manejar sus excepciones.
import mysql.connector

# Importamos la función que centraliza la conexión con MySQL.
from connection import obtener_conexion

# Importamos el modelo Usuario.
from models.clase_usuario import Usuario


class UsuarioRepository:
    """
    Gestiona las consultas a la tabla usuarios.

    Esta clase se encarga exclusivamente del acceso
    a los datos, sin implementar reglas de negocio.
    """

    def _crear_usuario(self, registro):
        """
        Convierte un registro de MySQL en un objeto Usuario.

        Convertimos el estado a booleano para garantizar
        que el modelo reciba un valor del tipo correcto.
        """

        registro["activo"] = bool(registro["activo"])

        return Usuario(
            dni=registro["dni"],
            nombre=registro["nombre"],
            apellido=registro["apellido"],
            telefono=registro["telefono"],
            email=registro["email"],
            password_hash=registro["password_hash"],
            rol=registro["rol"],
            activo=registro["activo"]
        )

    def obtener_por_email(self, email):
        """
        Busca un usuario mediante su correo electrónico.

        Retorna:
            Un objeto Usuario si existe.
            None si no se encuentra.

        Si ocurre un error de base de datos, lo propaga
        para que el servicio pueda identificarlo.
        """

        conexion = None
        cursor = None

        try:
            # Solicitamos una conexión con MySQL.
            conexion = obtener_conexion()

            if conexion is None:
                raise ConnectionError("No se pudo conectar con MySQL.")

            # Creamos un cursor que devuelve diccionarios.
            cursor = conexion.cursor(dictionary=True)

            consulta = """
                SELECT dni, nombre, apellido, telefono,
                       email, password_hash, rol, activo
                FROM usuarios
                WHERE email = %s
            """

            cursor.execute(consulta, (email,))

            resultado = cursor.fetchone()

            if resultado is None:
                return None

            return self._crear_usuario(resultado)

        except mysql.connector.Error as error:
            print(f"Error al buscar usuario por email: {error}")
            raise

        finally:
            # Liberamos los recursos utilizados.
            if cursor is not None:
                cursor.close()

            if conexion is not None:
                conexion.close()

    def obtener_por_dni(self, dni):
        """
        Busca un usuario mediante su DNI.

        Este método es utilizado por Flask-Login
        para recuperar al usuario durante una sesión.

        Retorna:
            Un objeto Usuario si existe.
            None si no se encuentra.
        """

        conexion = None
        cursor = None

        try:
            # Solicitamos una conexión con MySQL.
            conexion = obtener_conexion()

            if conexion is None:
                raise ConnectionError("No se pudo conectar con MySQL.")

            cursor = conexion.cursor(dictionary=True)

            consulta = """
                SELECT dni, nombre, apellido, telefono,
                       email, password_hash, rol, activo
                FROM usuarios
                WHERE dni = %s
            """

            cursor.execute(consulta, (dni,))

            resultado = cursor.fetchone()

            if resultado is None:
                return None

            return self._crear_usuario(resultado)

        except mysql.connector.Error as error:
            print(f"Error al buscar usuario por DNI: {error}")
            raise

        finally:
            # Liberamos los recursos utilizados.
            if cursor is not None:
                cursor.close()

            if conexion is not None:
                conexion.close()

    def actualizar_datos_personales(
        self,
        dni,
        nombre,
        apellido,
        telefono,
        email
    ):
        """
        Actualiza los datos personales de un usuario.

        No modifica el DNI, la contraseña, el rol
        ni el estado de la cuenta.

        Retorna:
            True si el usuario existe y la operación se completa.
            False si el usuario no existe.

        Si ocurre un error de base de datos, lo propaga
        para que el servicio pueda identificarlo.
        """

        conexion = None
        cursor = None

        try:
            # Solicitamos una conexión con MySQL.
            conexion = obtener_conexion()

            if conexion is None:
                raise ConnectionError("No se pudo conectar con MySQL.")

            cursor = conexion.cursor()

            # Actualizamos los datos personales del usuario.
            consulta = """
                UPDATE usuarios
                SET nombre = %s,
                    apellido = %s,
                    telefono = %s,
                    email = %s
                WHERE dni = %s
            """

            cursor.execute(
                consulta,
                (nombre, apellido, telefono, email, dni)
            )

            # Guardamos los cambios en la base de datos.
            conexion.commit()

            # rowcount puede ser cero si los datos enviados
            # son iguales a los que ya tenía el usuario.
            if cursor.rowcount > 0:
                return True

            # Si no hubo cambios, verificamos si el usuario existe.
            cursor.execute(
                """
                SELECT dni
                FROM usuarios
                WHERE dni = %s
                """,
                (dni,)
            )

            resultado = cursor.fetchone()

            return resultado is not None

        except mysql.connector.Error as error:
            # Si ocurre un error, deshacemos los cambios.
            if conexion is not None:
                conexion.rollback()

            print(f"Error al actualizar datos personales: {error}")
            raise

        finally:
            # Liberamos los recursos utilizados.
            if cursor is not None:
                cursor.close()

            if conexion is not None:
                conexion.close()
