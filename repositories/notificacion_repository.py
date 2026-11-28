

import mysql.connector

from connection import obtener_conexion
from models.clase_notificacion import Notificacion


class NotificacionRepository:
    """
    Repositorio encargado de registrar y consultar
    las notificaciones almacenadas en MySQL.

    Las notificaciones por EMAIL quedan registradas como
    pendientes. El envío se realizará mediante otro proceso.

    Permite utilizar conexiones propias o externas para
    participar en una transacción.
    """

    def _crear_notificacion(self, registro):
        """
        Convierte un registro de MySQL en un objeto Notificacion.
        """

        registro["leida"] = bool(registro["leida"])

        return Notificacion(**registro)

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
                print(f"Error al cerrar el cursor de notificaciones: {error}")

        if conexion_propia and conexion is not None:
            try:
                conexion.close()
            except Exception as error:
                print(f"Error al cerrar la conexión de notificaciones: {error}")

    # --------------------------------------------------
    # REGISTRO
    # --------------------------------------------------

    def registrar(self, notificacion, conexion=None):
        """
        Registra una notificación en la base de datos.

        Parámetros:
            notificacion: objeto Notificacion.
            conexion: conexión opcional para una transacción externa.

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
            if conexion_propia:
                conexion = obtener_conexion()

            if conexion is None:
                return None

            cursor = conexion.cursor()

            consulta = """
                INSERT INTO notificaciones (
                    id_membresia,
                    tipo,
                    canal,
                    dias_anticipacion,
                    mensaje,
                    fecha_programada,
                    fecha_envio,
                    estado,
                    leida,
                    detalle_error
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """

            valores = (
                notificacion.id_membresia,
                notificacion.tipo,
                notificacion.canal,
                notificacion.dias_anticipacion,
                notificacion.mensaje,
                notificacion.fecha_programada,
                notificacion.fecha_envio,
                notificacion.estado,
                notificacion.leida,
                notificacion.detalle_error
            )

            cursor.execute(consulta, valores)

            # Recuperamos el identificador generado por MySQL.
            id_notificacion = cursor.lastrowid

            # Solamente confirmamos si la conexión es propia.
            if conexion_propia:
                conexion.commit()

            return id_notificacion

        except mysql.connector.Error as error:
            print(f"Error al registrar la notificación: {error}")

            # Revertimos únicamente cuando administramos
            # nuestra propia conexión.
            if conexion_propia and conexion is not None:
                try:
                    conexion.rollback()
                except mysql.connector.Error as error_rollback:
                    print(
                        f"Error al revertir el registro de la notificación: "
                        f"{error_rollback}"
                    )

            return None

        finally:
            self._cerrar_recursos(cursor, conexion, conexion_propia)

    # --------------------------------------------------
    # CONSULTAS
    # --------------------------------------------------

    def listar_por_membresia(self, id_membresia, conexion=None):
        """
        Obtiene todas las notificaciones de una membresía.

        Puede utilizar una conexión externa para participar
        en una transacción.
        """

        conexion_propia = conexion is None
        cursor = None
        notificaciones = []

        try:
            if conexion_propia:
                conexion = obtener_conexion()

            if conexion is None:
                return notificaciones

            cursor = conexion.cursor(dictionary=True)

            consulta = """
                SELECT *
                FROM notificaciones
                WHERE id_membresia = %s
                ORDER BY fecha_programada ASC
            """

            cursor.execute(consulta, (id_membresia,))
            resultados = cursor.fetchall()

            # Convertimos cada registro en un objeto Notificacion.
            for registro in resultados:
                notificacion = self._crear_notificacion(registro)
                notificaciones.append(notificacion)

            return notificaciones

        except mysql.connector.Error as error:
            print(f"Error al listar las notificaciones: {error}")
            return []

        finally:
            self._cerrar_recursos(cursor, conexion, conexion_propia)

    def listar_pendientes(self, limite=100):
        """
        Obtiene las notificaciones pendientes cuya fecha
        programada ya llegó.

        Parámetros:
            limite: cantidad máxima de notificaciones a recuperar.

        Este método podrá ser utilizado por un futuro proceso
        encargado de gestionar los avisos y correos electrónicos.
        """

        # Validamos que el límite sea un entero positivo.
        # También rechazamos bool porque en Python bool hereda de int.
        if isinstance(limite, bool) or not isinstance(limite, int) or limite <= 0:
            print("Error: el límite debe ser un entero positivo.")
            return []

        conexion = None
        cursor = None
        notificaciones = []

        try:
            conexion = obtener_conexion()

            if conexion is None:
                return notificaciones

            cursor = conexion.cursor(dictionary=True)

            consulta = """
                SELECT *
                FROM notificaciones
                WHERE estado = 'PENDIENTE'
                  AND fecha_programada <= NOW()
                ORDER BY fecha_programada ASC
                LIMIT %s
            """

            cursor.execute(consulta, (limite,))
            resultados = cursor.fetchall()

            for registro in resultados:
                notificacion = self._crear_notificacion(registro)
                notificaciones.append(notificacion)

            return notificaciones

        except mysql.connector.Error as error:
            print(f"Error al listar las notificaciones pendientes: {error}")
            return []

        finally:
            self._cerrar_recursos(cursor, conexion, True)

    # --------------------------------------------------
    # ACTUALIZACIÓN
    # --------------------------------------------------

    def actualizar_estado(
        self,
        id_notificacion,
        estado,
        fecha_envio=None,
        detalle_error=None
    ):
        """
        Actualiza el estado de una notificación.

        Estados permitidos:
            PENDIENTE: todavía no fue procesada.
            ENVIADA: se envió correctamente.
            ERROR: ocurrió un problema durante el envío.

        Permite registrar la fecha de envío y el detalle
        de un posible error.
        """

        # Comprobamos que el estado pertenezca a los valores permitidos.
        estados_validos = ("PENDIENTE", "ENVIADA", "ERROR")

        if estado not in estados_validos:
            print(f"Error: estado de notificación no válido: {estado}")
            return False

        conexion = None
        cursor = None

        try:
            conexion = obtener_conexion()

            if conexion is None:
                return False

            cursor = conexion.cursor()

            consulta = """
                UPDATE notificaciones
                SET estado = %s,
                    fecha_envio = %s,
                    detalle_error = %s
                WHERE id_notificacion = %s
            """

            valores = (
                estado,
                fecha_envio,
                detalle_error,
                id_notificacion
            )

            cursor.execute(consulta, valores)
            conexion.commit()

            return cursor.rowcount > 0

        except mysql.connector.Error as error:
            print(f"Error al actualizar la notificación: {error}")

            if conexion is not None:
                try:
                    conexion.rollback()
                except mysql.connector.Error as error_rollback:
                    print(
                        f"Error al revertir la actualización de la notificación: "
                        f"{error_rollback}"
                    )

            return False

        finally:
            self._cerrar_recursos(cursor, conexion, True)
