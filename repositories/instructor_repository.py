

# Importamos el conector de MySQL para manejar sus excepciones.
import mysql.connector

# Importamos la función encargada de establecer la conexión.
from connection import obtener_conexion

# Importamos el modelo Instructor.
from models.clase_instructor import Instructor


class InstructorRepository:
    """
    Repositorio encargado de realizar las operaciones
    de acceso a datos correspondientes a instructores.

    Trabaja con las tablas usuarios e instructores,
    relacionándolas mediante el DNI.
    """

    # --------------------------------------------------
    # MÉTODO AUXILIAR
    # --------------------------------------------------

    def _crear_instructor(self, registro):
        """
        Convierte un registro de MySQL en un objeto Instructor.

        Convertimos el estado a booleano para garantizar
        que el modelo reciba un valor del tipo correcto.
        """

        registro["activo"] = bool(registro["activo"])

        return Instructor(
            dni=registro["dni"],
            especialidad=registro["especialidad"],
            activo=registro["activo"],
            fecha_alta=registro["fecha_alta"]
        )

    # --------------------------------------------------
    # CONSULTAS
    # --------------------------------------------------

    def obtener_por_dni(self, dni):
        """
        Busca un instructor mediante su DNI.

        Retorna:
            Un objeto Instructor si existe.
            None si no se encuentra.
        """

        conexion = None
        cursor = None

        try:
            conexion = obtener_conexion()

            if conexion is None:
                return None

            cursor = conexion.cursor(dictionary=True)

            consulta = """
                SELECT dni, especialidad, activo, fecha_alta
                FROM instructores
                WHERE dni = %s
            """

            cursor.execute(consulta, (dni,))
            registro = cursor.fetchone()

            if registro is None:
                return None

            return self._crear_instructor(registro)

        except mysql.connector.Error as error:
            print(f"Error al buscar el instructor: {error}")
            return None

        finally:
            if cursor is not None:
                cursor.close()

            if conexion is not None:
                conexion.close()

    def listar_con_datos_personales(self):
        """
        Obtiene todos los instructores junto con sus datos personales.

        Relacionamos instructores con usuarios mediante el DNI.

        Retornamos diccionarios porque reunimos información
        perteneciente a dos tablas diferentes.
        """

        conexion = None
        cursor = None

        try:
            conexion = obtener_conexion()

            if conexion is None:
                return []

            cursor = conexion.cursor(dictionary=True)

            consulta = """
                SELECT
                    i.dni,
                    u.nombre,
                    u.apellido,
                    u.telefono,
                    u.email,
                    i.especialidad,
                    i.fecha_alta,
                    i.activo
                FROM instructores AS i
                INNER JOIN usuarios AS u
                    ON u.dni = i.dni
                ORDER BY i.fecha_alta DESC
            """

            cursor.execute(consulta)

            return cursor.fetchall()

        except mysql.connector.Error as error:
            print(f"Error al listar instructores: {error}")
            return []

        finally:
            if cursor is not None:
                cursor.close()

            if conexion is not None:
                conexion.close()

    def obtener_detalle_con_datos_personales(self, dni):
        """
        Obtiene los datos completos de un instructor.

        Combina los datos personales de usuarios
        con los datos específicos de instructores.
        """

        conexion = None
        cursor = None

        try:
            conexion = obtener_conexion()

            if conexion is None:
                return None

            cursor = conexion.cursor(dictionary=True)

            consulta = """
                SELECT
                    i.dni,
                    u.nombre,
                    u.apellido,
                    u.telefono,
                    u.email,
                    i.especialidad,
                    i.fecha_alta,
                    i.activo
                FROM instructores AS i
                INNER JOIN usuarios AS u
                    ON u.dni = i.dni
                WHERE i.dni = %s
            """

            cursor.execute(consulta, (dni,))

            return cursor.fetchone()

        except mysql.connector.Error as error:
            print(f"Error al obtener el detalle del instructor: {error}")
            return None

        finally:
            if cursor is not None:
                cursor.close()

            if conexion is not None:
                conexion.close()

    # --------------------------------------------------
    # REGISTRO
    # --------------------------------------------------

    def registrar(self, usuario, instructor):
        """
        Registra un usuario y su correspondiente instructor.

        Ambas inserciones se realizan dentro de una única
        transacción para evitar registros incompletos.

        Retorna:
            True si ambas inserciones se realizaron correctamente.
            False si ocurrió un error.
        """

        conexion = None
        cursor = None

        try:
            conexion = obtener_conexion()

            if conexion is None:
                return False

            cursor = conexion.cursor()

            # 1. Registramos los datos personales y de acceso.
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
                "INSTRUCTOR",
                instructor.activo
            )

            cursor.execute(consulta_usuario, valores_usuario)

            # 2. Registramos los datos específicos del instructor.
            consulta_instructor = """
                INSERT INTO instructores (
                    dni,
                    especialidad,
                    activo,
                    fecha_alta
                )
                VALUES (%s, %s, %s, %s)
            """

            valores_instructor = (
                instructor.dni,
                instructor.especialidad,
                instructor.activo,
                instructor.fecha_alta
            )

            cursor.execute(consulta_instructor, valores_instructor)

            # 3. Confirmamos ambas inserciones.
            conexion.commit()

            return True

        except mysql.connector.Error as error:
            print(f"Error al registrar el usuario y el instructor: {error}")

            if conexion is not None:
                conexion.rollback()

            return False

        finally:
            if cursor is not None:
                cursor.close()

            if conexion is not None:
                conexion.close()

    # --------------------------------------------------
    # ACTUALIZACIÓN DE ESTADO
    # --------------------------------------------------

    def actualizar_estado(self, dni, activo):
        """
        Actualiza el estado del instructor y de su usuario asociado.

        Ambas modificaciones se realizan dentro de una única
        transacción para evitar inconsistencias.

        FOR UPDATE bloquea los registros mientras se ejecuta
        la operación.

        Retorna:
            True si la operación se realizó correctamente.
            False si el instructor no existe o ocurrió un error.
        """

        conexion = None
        cursor = None

        try:
            conexion = obtener_conexion()

            if conexion is None:
                return False

            # Iniciamos una transacción.
            conexion.start_transaction()

            cursor = conexion.cursor(dictionary=True)

            # Comprobamos que existan el usuario y el instructor.
            consulta = """
                SELECT u.dni
                FROM usuarios AS u
                INNER JOIN instructores AS i
                    ON i.dni = u.dni
                WHERE u.dni = %s
                  AND u.rol = 'INSTRUCTOR'
                FOR UPDATE
            """

            cursor.execute(consulta, (dni,))
            registro = cursor.fetchone()

            if registro is None:
                conexion.rollback()
                return False

            # Actualizamos el estado de la cuenta del usuario.
            consulta_usuario = """
                UPDATE usuarios
                SET activo = %s
                WHERE dni = %s
                  AND rol = 'INSTRUCTOR'
            """

            cursor.execute(consulta_usuario, (activo, dni))

            # Actualizamos el estado administrativo del instructor.
            consulta_instructor = """
                UPDATE instructores
                SET activo = %s
                WHERE dni = %s
            """

            cursor.execute(consulta_instructor, (activo, dni))

            # Confirmamos ambas modificaciones.
            conexion.commit()

            return True

        except mysql.connector.Error as error:
            print(f"Error al actualizar el estado del instructor: {error}")

            if conexion is not None:
                conexion.rollback()

            return False

        finally:
            if cursor is not None:
                cursor.close()

            if conexion is not None:
                conexion.close()
