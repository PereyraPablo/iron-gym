

import mysql.connector

from connection import obtener_conexion
from models.clase_plan import Plan


class PlanRepository:
    """
    Repositorio encargado de consultar los planes comerciales
    almacenados en la base de datos de Iron Gym.
    """

    def _crear_plan(self, registro):
        """
        Convierte un registro obtenido de MySQL en un objeto Plan.
        """

        # Convertimos el estado de MySQL a un booleano real.
        registro["activo"] = bool(registro["activo"])

        return Plan(**registro)

    # --------------------------------------------------
    # CONSULTAS
    # --------------------------------------------------

    def listar_todos(self):
        """
        Obtiene todos los planes registrados, independientemente
        de que se encuentren activos o inactivos.

        Retorna:
            Una lista de objetos Plan.
            Una lista vacía si ocurre algún problema.
        """

        conexion = None
        cursor = None
        planes = []

        try:
            conexion = obtener_conexion()

            if conexion is None:
                return planes

            cursor = conexion.cursor(dictionary=True)

            consulta = """
                SELECT *
                FROM planes
                ORDER BY precio ASC
            """

            cursor.execute(consulta)
            resultados = cursor.fetchall()

            # Convertimos cada registro en un objeto Plan.
            for registro in resultados:
                plan = self._crear_plan(registro)
                planes.append(plan)

            return planes

        except mysql.connector.Error as error:
            print(f"Error al listar los planes: {error}")
            return []

        finally:
            if cursor is not None:
                cursor.close()

            if conexion is not None:
                conexion.close()

    def listar_activos(self):
        """
        Obtiene únicamente los planes que se encuentran activos.

        Esta consulta será utilizada para mostrar las opciones
        disponibles al momento de contratar una membresía.
        """

        conexion = None
        cursor = None
        planes = []

        try:
            conexion = obtener_conexion()

            if conexion is None:
                return planes

            cursor = conexion.cursor(dictionary=True)

            consulta = """
                SELECT *
                FROM planes
                WHERE activo = TRUE
                ORDER BY precio ASC
            """

            cursor.execute(consulta)
            resultados = cursor.fetchall()

            # Convertimos cada registro en un objeto Plan.
            for registro in resultados:
                plan = self._crear_plan(registro)
                planes.append(plan)

            return planes

        except mysql.connector.Error as error:
            print(f"Error al listar los planes activos: {error}")
            return []

        finally:
            if cursor is not None:
                cursor.close()

            if conexion is not None:
                conexion.close()
