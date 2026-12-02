

# Importamos el conector de MySQL para manejar sus excepciones.
import mysql.connector

# Importamos la función encargada de establecer la conexión.
from connection import obtener_conexion

# Importamos el modelo que representa a un socio.
from models.clase_socio import Socio


class SocioRepository:
    """
    Repositorio encargado de realizar las operaciones
    de acceso a datos correspondientes a la tabla socios.

    Se comunica directamente con MySQL y utiliza
    la clase Socio para representar los registros.
    """

    def _crear_socio(self, registro):
        """
        Convierte un registro de MySQL en un objeto Socio.

        MySQL Connector puede devolver los valores BOOLEAN
        como enteros (0 o 1). Los convertimos a booleanos
        reales antes de construir el objeto.
        """

        registro["activo"] = bool(registro["activo"])
        return Socio(**registro)


    def obtener_por_dni(self, dni):
        """
        Busca un socio mediante su DNI.

        Parámetros:
            dni: DNI del socio que se desea buscar.

        Retorna:
            Un objeto Socio si existe.
            None si no se encuentra u ocurre un error.
        """

        conexion = None
        cursor = None

        try:
            # Solicitamos una conexión con la base de datos.
            conexion = obtener_conexion()

            # Comprobamos que la conexión se haya establecido.
            if conexion is None:
                return None

            # Creamos un cursor que devuelve los resultados como diccionarios.
            cursor = conexion.cursor(dictionary=True)

            # Consultamos el socio mediante su DNI.
            consulta = """
                SELECT *
                FROM socios
                WHERE dni = %s
            """

            cursor.execute(consulta, (dni,))

            # Recuperamos el registro encontrado.
            registro = cursor.fetchone()

            # Si existe, convertimos el registro en un objeto Socio.
            if registro is not None:
                return self._crear_socio(registro)

            return None

        except mysql.connector.Error as error:
            print(f"Error al buscar el socio: {error}")
            return None

        finally:
            # Liberamos los recursos utilizados.
            if cursor is not None:
                cursor.close()

            if conexion is not None:
                conexion.close()


    def listar_todos(self):
        """
        Obtiene todos los socios registrados.

        Retorna objetos Socio, manteniendo el comportamiento
        original del repositorio.
        """

        conexion = None
        cursor = None

        try:
            conexion = obtener_conexion()
            cursor = conexion.cursor(dictionary=True)

            cursor.execute("""
                SELECT *
                FROM socios
                ORDER BY fecha_alta DESC
            """)

            registros = cursor.fetchall()

            return [
                self._crear_socio(registro)
                for registro in registros
            ]

        except mysql.connector.Error as error:
            print(f"Error al listar socios: {error}")
            return []

        finally:
            if cursor:
                cursor.close()

            if conexion:
                conexion.close()


    def listar_con_datos_personales(self):
        """
        Obtiene los socios junto con sus datos personales.

        Relacionamos socios con usuarios mediante el DNI.
        Retornamos diccionarios porque los datos personales
        pertenecen al modelo Usuario, no al modelo Socio.
        """

        conexion = None
        cursor = None

        try:
            conexion = obtener_conexion()
            cursor = conexion.cursor(dictionary=True)

            cursor.execute("""
                SELECT
                    s.dni,
                    u.nombre,
                    u.apellido,
                    s.fecha_alta,
                    s.activo
                FROM socios AS s
                INNER JOIN usuarios AS u
                    ON u.dni = s.dni
                ORDER BY s.fecha_alta DESC
            """)

            return cursor.fetchall()

        except mysql.connector.Error as error:
            print(f"Error al listar socios con datos personales: {error}")
            return []

        finally:
            if cursor:
                cursor.close()

            if conexion:
                conexion.close()

    def obtener_detalle_con_datos_personales(self, dni):
        """
        Obtiene los datos completos de un socio para su ficha administrativa.

        Relacionamos las tablas socios y usuarios mediante el DNI.
        Retornamos un diccionario porque reunimos información
        perteneciente a dos modelos diferentes.
        """

        conexion = None
        cursor = None

        try:
            # Solicitamos una conexión con la base de datos.
            conexion = obtener_conexion()

            if conexion is None:
                return None

            # Utilizamos un cursor que devuelve diccionarios.
            cursor = conexion.cursor(dictionary=True)

            # Consultamos los datos personales y administrativos del socio.
            consulta = """
                SELECT
                    s.dni,
                    u.nombre,
                    u.apellido,
                    u.telefono,
                    u.email,
                    s.fecha_alta,
                    s.activo
                FROM socios AS s
                INNER JOIN usuarios AS u
                    ON u.dni = s.dni
                WHERE s.dni = %s
            """

            cursor.execute(consulta, (dni,))

            # Recuperamos el socio encontrado.
            return cursor.fetchone()

        except mysql.connector.Error as error:
            print(f"Error al obtener el detalle del socio: {error}")
            return None

        finally:
            # Liberamos los recursos utilizados.
            if cursor is not None:
                cursor.close()

            if conexion is not None:
                conexion.close()

    def listar_activos(self):
        """
        Obtiene únicamente los socios activos.
        Retorna:
        Una lista de objetos Socio activos.
        Una lista vacía si no hay resultados o ocurre un error.
        """
        conexion = None
        cursor = None
        socios = []

        try:
            # Solicitamos una conexión con la base de datos.
            conexion = obtener_conexion()

            if conexion is None:
                return socios

            cursor = conexion.cursor(dictionary=True)

            # Filtramos los socios cuyo estado sea activo.
            consulta = """
                SELECT *
                FROM socios
                WHERE activo = TRUE
                ORDER BY fecha_alta DESC
            """

            cursor.execute(consulta)

            # Recuperamos los registros encontrados.
            resultados = cursor.fetchall()

            # Convertimos cada registro en un objeto Socio.
            for registro in resultados:
                socio = self._crear_socio(registro)
                socios.append(socio)

            return socios

        except mysql.connector.Error as error:
            print(f"Error al listar los socios activos: {error}")
            return []

        finally:
            # Liberamos los recursos utilizados.
            if cursor is not None:
                cursor.close()

            if conexion is not None:
                conexion.close()


    def registrar(self, socio):
        """
        Registra un nuevo socio en la base de datos.

        Parámetros:
            socio: objeto de la clase Socio.

        Retorna:
            True si el registro se realizó correctamente.
            False si ocurrió un error.
        """

        conexion = None
        cursor = None

        try:
            # Solicitamos una conexión con la base de datos.
            conexion = obtener_conexion()

            if conexion is None:
                return False

            cursor = conexion.cursor()

            # Insertamos únicamente los datos correspondientes a socios.
            consulta = """
                INSERT INTO socios (
                    dni,
                    fecha_alta,
                    activo
                )
                VALUES (%s, %s, %s)
            """

            valores = (
                socio.dni,
                socio.fecha_alta,
                socio.activo
            )

            cursor.execute(consulta, valores)

            # Confirmamos el registro en la base de datos.
            conexion.commit()

            return True

        except mysql.connector.Error as error:
            print(f"Error al registrar el socio: {error}")

            # Deshacemos la operación si ocurrió algún error.
            if conexion is not None:
                conexion.rollback()

            return False

        finally:
            # Liberamos los recursos utilizados.
            if cursor is not None:
                cursor.close()

            if conexion is not None:
                conexion.close()



    def actualizar_estado(self, dni, activo):
        """
        Actualiza el estado de un socio y de su usuario asociado.

        Ambas modificaciones se realizan dentro de una misma
        transacción para evitar inconsistencias entre las tablas.

        Parámetros:
            dni: DNI del socio que se desea modificar.
            activo: True para activar o False para desactivar.

        Retorna:
            True si la operación se realizó correctamente.
            False si el socio no existe o ocurrió un error.
        """

        conexion = None
        cursor = None

        try:
            # Solicitamos una conexión con la base de datos.
            conexion = obtener_conexion()

            if conexion is None:
                return False

            # Iniciamos una transacción para agrupar las modificaciones.
            conexion.start_transaction()

            cursor = conexion.cursor(dictionary=True)

            # Comprobamos que existan tanto el usuario como el socio.
            # FOR UPDATE bloquea los registros durante la transacción.
            consulta = """
                SELECT u.dni
                FROM usuarios AS u
                INNER JOIN socios AS s
                    ON s.dni = u.dni
                WHERE u.dni = %s
                FOR UPDATE
            """

            cursor.execute(consulta, (dni,))
            registro = cursor.fetchone()

            # Si no existe el usuario o el socio, cancelamos la operación.
            if registro is None:
                conexion.rollback()
                return False

            # Actualizamos el estado de la cuenta del usuario.
            consulta_usuario = """
                UPDATE usuarios
                SET activo = %s
                WHERE dni = %s
            """

            cursor.execute(consulta_usuario, (activo, dni))

            # Actualizamos el estado administrativo del socio.
            consulta_socio = """
                UPDATE socios
                SET activo = %s
                WHERE dni = %s
            """

            cursor.execute(consulta_socio, (activo, dni))

            # Confirmamos ambas modificaciones.
            conexion.commit()

            return True

        except mysql.connector.Error as error:
            print(f"Error al actualizar el estado del socio: {error}")

            # Si ocurre un error, deshacemos todos los cambios.
            if conexion is not None:
                conexion.rollback()

            return False

        finally:
            # Liberamos los recursos utilizados.
            if cursor is not None:
                cursor.close()

            if conexion is not None:
                conexion.close()

