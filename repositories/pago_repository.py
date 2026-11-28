

import mysql.connector

from connection import obtener_conexion
from models.clase_pago import Pago


class PagoRepository:
    """
    Repositorio encargado de registrar y consultar
    los pagos almacenados en la base de datos.

    El sistema solamente registra pagos recibidos fuera
    de la aplicación. No procesa cobros ni transferencias.

    Permite trabajar con una conexión propia o utilizar
    una conexión externa para participar en una transacción.
    """

    def _crear_pago(self, registro):
        """
        Convierte un registro obtenido de MySQL
        en un objeto Pago.
        """

        return Pago(**registro)

    def _cerrar_recursos(self, cursor, conexion, conexion_propia):
        """
        Cierra los recursos utilizados por el repositorio.

        Si la conexión es externa, solamente cierra el cursor.
        Nunca cierra una conexión que pertenece a otro componente.

        Los cierres se realizan de manera independiente para
        intentar liberar todos los recursos aunque uno falle.
        """

        if cursor is not None:
            try:
                cursor.close()
            except Exception as error:
                print(f"Error al cerrar el cursor de pagos: {error}")

        if conexion_propia and conexion is not None:
            try:
                conexion.close()
            except Exception as error:
                print(f"Error al cerrar la conexión de pagos: {error}")

    # --------------------------------------------------
    # REGISTRO
    # --------------------------------------------------

    def registrar(self, pago, conexion=None):
        """
        Registra un pago previamente recibido y verificado
        por el administrador.

        Parámetros:
            pago: objeto Pago que se desea registrar.
            conexion: conexión opcional para utilizar
                      una transacción externa.

        Retorna:
            El identificador generado por MySQL.
            None si ocurre algún error.

        Importante:
            Si recibe una conexión externa, no realiza commit,
            rollback ni cierra dicha conexión.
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

            cursor = conexion.cursor()

            consulta = """
                INSERT INTO pagos (
                    id_membresia,
                    dni_administrador,
                    fecha_pago,
                    importe,
                    medio_pago,
                    referencia,
                    observaciones
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """

            valores = (
                pago.id_membresia,
                pago.dni_administrador,
                pago.fecha_pago,
                pago.importe,
                pago.medio_pago,
                pago.referencia,
                pago.observaciones
            )

            cursor.execute(consulta, valores)

            # Recuperamos el identificador generado por MySQL.
            id_pago = cursor.lastrowid

            # Solamente confirmamos si la conexión es propia.
            if conexion_propia:
                conexion.commit()

            return id_pago

        except mysql.connector.Error as error:
            print(f"Error al registrar el pago: {error}")

            # Revertimos únicamente cuando administramos
            # nuestra propia conexión.
            if conexion_propia and conexion is not None:
                try:
                    conexion.rollback()
                except mysql.connector.Error as error_rollback:
                    print(f"Error al revertir el registro del pago: {error_rollback}")

            return None

        finally:
            self._cerrar_recursos(cursor, conexion, conexion_propia)

    # --------------------------------------------------
    # CONSULTAS
    # --------------------------------------------------

    def obtener_por_id(self, id_pago, conexion=None):
        """
        Busca un pago mediante su identificador.

        Retorna:
            Un objeto Pago si existe.
            None si no se encuentra u ocurre un error.
        """

        conexion_propia = conexion is None
        cursor = None

        try:
            if conexion_propia:
                conexion = obtener_conexion()

            if conexion is None:
                return None

            cursor = conexion.cursor(dictionary=True)

            consulta = """
                SELECT *
                FROM pagos
                WHERE id_pago = %s
            """

            cursor.execute(consulta, (id_pago,))
            registro = cursor.fetchone()

            if registro is not None:
                return self._crear_pago(registro)

            return None

        except mysql.connector.Error as error:
            print(f"Error al buscar el pago: {error}")
            return None

        finally:
            self._cerrar_recursos(cursor, conexion, conexion_propia)

    def listar_por_membresia(self, id_membresia, conexion=None):
        """
        Obtiene todos los pagos asociados a una membresía.

        Retorna:
            Una lista de objetos Pago.
            Una lista vacía si ocurre algún problema.
        """

        conexion_propia = conexion is None
        cursor = None
        pagos = []

        try:
            if conexion_propia:
                conexion = obtener_conexion()

            if conexion is None:
                return pagos

            cursor = conexion.cursor(dictionary=True)

            consulta = """
                SELECT *
                FROM pagos
                WHERE id_membresia = %s
                ORDER BY fecha_pago DESC
            """

            cursor.execute(consulta, (id_membresia,))
            resultados = cursor.fetchall()

            # Convertimos cada registro en un objeto Pago.
            for registro in resultados:
                pago = self._crear_pago(registro)
                pagos.append(pago)

            return pagos

        except mysql.connector.Error as error:
            print(f"Error al listar los pagos de la membresía: {error}")
            return []

        finally:
            self._cerrar_recursos(cursor, conexion, conexion_propia)



    def listar_por_dni_socio(self, dni_socio):
        """
        Obtiene todos los pagos realizados por un socio,
        independientemente de la cantidad de membresías que haya tenido.

        Utiliza un JOIN entre pagos y membresias para relacionar
        cada pago con el DNI del socio correspondiente.

        Retorna:
            Una lista de objetos Pago.
            Una lista vacía si no existen pagos u ocurre un error.
        """

        conexion_propia = True
        conexion = None
        cursor = None

        try:
            # Obtenemos una conexión propia con MySQL.
            conexion = obtener_conexion()

            if conexion is None:
                return []

            # Creamos un cursor que devuelve registros como diccionarios.
            cursor = conexion.cursor(dictionary=True)

            # Relacionamos los pagos con las membresías del socio.
            consulta = """
                SELECT p.*
                FROM pagos p
                INNER JOIN membresias m
                    ON p.id_membresia = m.id_membresia
                WHERE m.dni_socio = %s
                ORDER BY p.fecha_pago DESC, p.id_pago DESC
            """

            cursor.execute(consulta, (dni_socio,))

            # Recuperamos todos los pagos encontrados.
            registros = cursor.fetchall()

            # Convertimos cada registro en un objeto Pago.
            return [
                self._crear_pago(registro)
                for registro in registros
            ]

        except mysql.connector.Error as error:
            print(f"Error al listar los pagos del socio: {error}")
            return []

        finally:
            # Cerramos el cursor y la conexión utilizada.
            self._cerrar_recursos(cursor, conexion, conexion_propia)
