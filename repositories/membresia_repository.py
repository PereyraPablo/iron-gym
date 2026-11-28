

import mysql.connector

from connection import obtener_conexion
from models.clase_membresia import Membresia


class MembresiaRepository:
    """
    Repositorio encargado de registrar y consultar
    las membresías almacenadas en MySQL.

    Permite trabajar con una conexión propia o utilizar
    una conexión externa para participar en una transacción.
    """

    # --------------------------------------------------
    # MÉTODOS AUXILIARES
    # --------------------------------------------------

    def _crear_membresia(self, registro):
        """
        Convierte un registro obtenido de MySQL
        en un objeto Membresia.
        """

        return Membresia(**registro)

    def _cerrar_recursos(self, cursor, conexion, conexion_propia):
        """
        Cierra los recursos utilizados por el repositorio.

        El cursor siempre pertenece a este método, por eso
        se cierra independientemente de quién proporcionó
        la conexión.

        La conexión solamente se cierra si pertenece
        al propio repositorio.
        """

        try:
            if cursor is not None:
                cursor.close()

        except Exception as error:
            print(f"Error al cerrar el cursor: {error}")

        finally:
            try:
                if conexion_propia and conexion is not None:
                    conexion.close()

            except Exception as error:
                print(f"Error al cerrar la conexión: {error}")

    # --------------------------------------------------
    # REGISTRO
    # --------------------------------------------------

    def registrar(self, membresia, conexion=None):
        """
        Registra una nueva membresía en MySQL.

        Parámetros:
            membresia: objeto Membresia que se desea registrar.
            conexion: conexión opcional para utilizar una
                      transacción externa.

        Retorna:
            El identificador generado por MySQL.
            None si ocurre algún error.

        Importante:
            Si recibe una conexión externa, no realiza commit,
            rollback ni cierra dicha conexión.
        """

        # Determinamos si debemos administrar la conexión.
        conexion_propia = conexion is None

        cursor = None

        try:
            # Si no recibimos una conexión externa,
            # obtenemos una conexión propia.
            if conexion_propia:
                conexion = obtener_conexion()

            if conexion is None:
                return None

            cursor = conexion.cursor()

            consulta = """
                INSERT INTO membresias (
                    dni_socio,
                    nombre_plan,
                    registrado_por,
                    fecha_inicio,
                    fecha_vencimiento,
                    importe_contratado,
                    duracion_contratada,
                    unidad_duracion,
                    estado
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """

            valores = (
                membresia.dni_socio,
                membresia.nombre_plan,
                membresia.registrado_por,
                membresia.fecha_inicio,
                membresia.fecha_vencimiento,
                membresia.importe_contratado,
                membresia.duracion_contratada,
                membresia.unidad_duracion,
                membresia.estado
            )

            cursor.execute(consulta, valores)

            # Recuperamos el identificador generado por MySQL.
            id_membresia = cursor.lastrowid

            # Solamente confirmamos cuando la conexión
            # pertenece a este repositorio.
            if conexion_propia:
                conexion.commit()

            return id_membresia

        except mysql.connector.Error as error:
            print(f"Error al registrar la membresía: {error}")

            # Si la conexión es propia, revertimos la operación.
            if conexion_propia and conexion is not None:
                try:
                    conexion.rollback()

                except Exception as error_rollback:
                    print(
                        f"Error al revertir el registro de la membresía: "
                        f"{error_rollback}"
                    )

            return None

        finally:
            self._cerrar_recursos(cursor, conexion, conexion_propia)

    # --------------------------------------------------
    # CONSULTAS
    # --------------------------------------------------

    def obtener_por_id(self, id_membresia, conexion=None):
        """
        Busca una membresía mediante su identificador.

        Permite utilizar una conexión externa cuando
        la consulta forma parte de una transacción.

        Retorna:
            Un objeto Membresia si existe.
            None si no se encuentra u ocurre un error.
        """

        conexion_propia = conexion is None
        cursor = None

        try:
            # Si no recibimos una conexión externa,
            # obtenemos una conexión propia.
            if conexion_propia:
                conexion = obtener_conexion()

            if conexion is None:
                return None

            cursor = conexion.cursor(dictionary=True)

            consulta = """
                SELECT *
                FROM membresias
                WHERE id_membresia = %s
            """

            cursor.execute(consulta, (id_membresia,))
            registro = cursor.fetchone()

            if registro is not None:
                return self._crear_membresia(registro)

            return None

        except mysql.connector.Error as error:
            print(f"Error al buscar la membresía: {error}")
            return None

        finally:
            self._cerrar_recursos(cursor, conexion, conexion_propia)



    def listar_por_dni_socio(self, dni_socio):
        """
        Obtiene todas las membresías pertenecientes a un socio.

        Ordena los registros desde la membresía más reciente
        hasta la más antigua.

        Retorna:
            Una lista de objetos Membresia.
            Una lista vacía si no existen registros u ocurre un error.
        """

        conexion_propia = True
        conexion = None
        cursor = None

        try:
            # Obtenemos una conexión propia con MySQL.
            conexion = obtener_conexion()

            if conexion is None:
                return []

            # Creamos un cursor que devuelve diccionarios.
            cursor = conexion.cursor(dictionary=True)

            # Buscamos todas las membresías del socio.
            consulta = """
                SELECT *
                FROM membresias
                WHERE dni_socio = %s
                ORDER BY fecha_inicio DESC, id_membresia DESC
            """

            cursor.execute(consulta, (dni_socio,))

            # Recuperamos todos los registros encontrados.
            registros = cursor.fetchall()

            # Convertimos cada registro en un objeto Membresia.
            return [
                self._crear_membresia(registro)
                for registro in registros
            ]

        except mysql.connector.Error as error:
            print(f"Error al listar las membresías del socio: {error}")
            return []

        finally:
            # Cerramos el cursor y la conexión utilizada.
            self._cerrar_recursos(cursor, conexion, conexion_propia)
