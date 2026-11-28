

# Importamos MySQL para manejar sus excepciones.
import mysql.connector

# Importamos la función encargada de establecer la conexión.
from connection import obtener_conexion

# Importamos los modelos y repositorios necesarios.
from models.clase_membresia import Membresia
from models.clase_pago import Pago
from repositories.membresia_repository import MembresiaRepository
from repositories.pago_repository import PagoRepository


class AprobacionSocioRepository:
    """
    Repositorio encargado de coordinar la aprobación
    de una solicitud de inscripción.

    La operación completa se realiza utilizando una única
    conexión y una única transacción de MySQL.

    Registra:
        - La membresía.
        - El pago recibido.
        - Las notificaciones.
        - La activación del usuario y del socio.

    Si alguna operación falla, se revierten todos los cambios.
    """

    def __init__(self):

        # Repositorios que participan en la operación.
        self.__membresia_repository = MembresiaRepository()
        self.__pago_repository = PagoRepository()

    # --------------------------------------------------
    # MÉTODOS AUXILIARES
    # --------------------------------------------------

    def _cerrar_recursos(self, cursor, conexion):
        """
        Cierra el cursor y la conexión de manera independiente.

        Si falla el cierre del cursor, igualmente intentamos
        cerrar la conexión.
        """

        try:
            if cursor is not None:
                cursor.close()

        except Exception as error:
            print(f"Error al cerrar el cursor: {error}")

        finally:
            try:
                if conexion is not None:
                    conexion.close()

            except Exception as error:
                print(f"Error al cerrar la conexión: {error}")

    # --------------------------------------------------
    # CONSULTA DE SOLICITUDES PENDIENTES
    # --------------------------------------------------

    def listar_pendientes(self):
        """
        Obtiene los usuarios registrados como socios
        que todavía esperan la aprobación del administrador.

        Retorna:
            Una lista de diccionarios con los datos personales.
            Una lista vacía si no hay solicitudes u ocurre un error.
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
                    u.dni,
                    u.nombre,
                    u.apellido,
                    u.telefono,
                    u.email,
                    s.fecha_alta
                FROM usuarios AS u
                INNER JOIN socios AS s
                    ON u.dni = s.dni
                WHERE
                    u.rol = 'SOCIO'
                    AND u.activo = FALSE
                    AND s.activo = FALSE
                ORDER BY
                    s.fecha_alta ASC,
                    u.apellido ASC
            """

            cursor.execute(consulta)

            return cursor.fetchall()

        except mysql.connector.Error as error:
            print(f"Error al listar las solicitudes pendientes: {error}")
            return []

        finally:
            self._cerrar_recursos(cursor, conexion)

    # --------------------------------------------------
    # APROBACIÓN DE UNA SOLICITUD
    # --------------------------------------------------

    def aprobar(
        self,
        membresia,
        dni_administrador,
        medio_pago,
        notificacion_service,
        referencia=None,
        observaciones=None
    ):
        """
        Aprueba una solicitud de inscripción y registra
        todos los datos necesarios en una única transacción.

        Parámetros:
            membresia: objeto Membresia preparado por el servicio.
            dni_administrador: DNI del administrador que aprueba.
            medio_pago: EFECTIVO o TRANSFERENCIA.
            notificacion_service: servicio encargado de generar
                                  y registrar las notificaciones.
            referencia: dato opcional del pago.
            observaciones: información adicional opcional.

        Retorna:
            True si toda la operación se realizó correctamente.
            False si ocurrió algún error.

        Importante:
            El importe del pago se obtiene de la membresía.
            De esta manera, el primer pago siempre corresponde
            al importe completo del plan contratado.
        """

        conexion = None
        cursor = None

        try:
            # --------------------------------------------------
            # 1. VALIDACIONES INICIALES
            # --------------------------------------------------

            # Verificamos que la membresía sea un objeto válido.
            if not isinstance(membresia, Membresia):
                raise ValueError("Los datos de la membresía no son válidos.")

            # Verificamos que la membresía esté preparada como vigente.
            if membresia.estado != "VIGENTE":
                raise ValueError("La membresía debe estar vigente.")

            # Verificamos que se haya recibido un DNI válido.
            if (
                not isinstance(dni_administrador, str)
                or len(dni_administrador) != 8
                or not dni_administrador.isdigit()
            ):
                raise ValueError("El DNI del administrador no es válido.")

            # El administrador que registra el pago debe ser
            # el mismo que figura como responsable de la membresía.
            if membresia.registrado_por != dni_administrador:
                raise ValueError(
                    "El administrador de la membresía no coincide "
                    "con el administrador que registra el pago."
                )

            # Verificamos que el medio de pago sea válido.
            if medio_pago not in ("EFECTIVO", "TRANSFERENCIA"):
                raise ValueError("El medio de pago no es válido.")

            # Verificamos que los métodos del servicio de notificaciones
            # existan y puedan ejecutarse.
            if (
                not callable(
                    getattr(
                        notificacion_service,
                        "generar_por_membresia",
                        None
                    )
                )
                or not callable(
                    getattr(
                        notificacion_service,
                        "registrar_notificaciones",
                        None
                    )
                )
            ):
                raise ValueError("El servicio de notificaciones no es válido.")

            # --------------------------------------------------
            # 2. OBTENER UNA ÚNICA CONEXIÓN
            # --------------------------------------------------

            conexion = obtener_conexion()

            if conexion is None:
                return False

            # Iniciamos explícitamente la transacción.
            conexion.start_transaction()

            # Creamos un cursor para las consultas y actualizaciones.
            cursor = conexion.cursor()

            # --------------------------------------------------
            # 3. VERIFICAR LA SOLICITUD PENDIENTE
            # --------------------------------------------------

            # Bloqueamos los registros durante la aprobación.
            # Esto evita que dos administradores aprueben
            # simultáneamente la misma solicitud.
            consulta_solicitud = """
                SELECT u.dni
                FROM usuarios AS u
                INNER JOIN socios AS s
                    ON u.dni = s.dni
                WHERE
                    u.dni = %s
                    AND u.rol = 'SOCIO'
                    AND u.activo = FALSE
                    AND s.activo = FALSE
                FOR UPDATE
            """

            cursor.execute(
                consulta_solicitud,
                (membresia.dni_socio,)
            )

            solicitud = cursor.fetchone()

            if solicitud is None:
                raise ValueError(
                    "La solicitud no existe o ya fue aprobada."
                )

            # --------------------------------------------------
            # 4. REGISTRAR LA MEMBRESÍA
            # --------------------------------------------------

            # Utilizamos la conexión externa para que el repositorio
            # de membresías no realice su propio commit ni cierre.
            id_membresia = self.__membresia_repository.registrar(
                membresia,
                conexion
            )

            if id_membresia is None:
                raise RuntimeError("No se pudo registrar la membresía.")

            # MySQL ya generó el identificador.
            # Lo asignamos al objeto para utilizarlo posteriormente.
            membresia.id_membresia = id_membresia

            # --------------------------------------------------
            # 5. REGISTRAR EL PAGO
            # --------------------------------------------------

            # El primer pago debe cubrir el importe completo
            # almacenado en la membresía.
            pago = Pago(
                id_membresia=id_membresia,
                dni_administrador=dni_administrador,
                importe=membresia.importe_contratado,
                medio_pago=medio_pago,
                referencia=referencia,
                observaciones=observaciones
            )

            # Registramos el pago utilizando la misma conexión.
            id_pago = self.__pago_repository.registrar(
                pago,
                conexion
            )

            if id_pago is None:
                raise RuntimeError("No se pudo registrar el pago.")

            # --------------------------------------------------
            # 6. GENERAR Y REGISTRAR LAS NOTIFICACIONES
            # --------------------------------------------------

            # En este momento la membresía ya tiene identificador.
            # El servicio puede generar las notificaciones
            # correspondientes y asociarlas a esa membresía.
            notificaciones = (
                notificacion_service.generar_por_membresia(membresia)
            )

            # Comprobamos que se hayan generado notificaciones.
            if not isinstance(notificaciones, list) or not notificaciones:
                raise RuntimeError(
                    "No se pudieron generar las notificaciones."
                )

            # Registramos todas utilizando la misma conexión.
            # No se confirma la transacción desde el servicio.
            resultado_notificaciones = (
                notificacion_service.registrar_notificaciones(
                    notificaciones,
                    conexion=conexion
                )
            )

            if resultado_notificaciones is not True:
                raise RuntimeError(
                    "No se pudieron registrar las notificaciones."
                )

            # --------------------------------------------------
            # 7. ACTIVAR EL USUARIO
            # --------------------------------------------------

            consulta_usuario = """
                UPDATE usuarios
                SET activo = TRUE
                WHERE
                    dni = %s
                    AND rol = 'SOCIO'
                    AND activo = FALSE
            """

            cursor.execute(
                consulta_usuario,
                (membresia.dni_socio,)
            )

            if cursor.rowcount != 1:
                raise RuntimeError("No se pudo activar el usuario.")

            # --------------------------------------------------
            # 8. ACTIVAR EL SOCIO
            # --------------------------------------------------

            consulta_socio = """
                UPDATE socios
                SET activo = TRUE
                WHERE
                    dni = %s
                    AND activo = FALSE
            """

            cursor.execute(
                consulta_socio,
                (membresia.dni_socio,)
            )

            if cursor.rowcount != 1:
                raise RuntimeError("No se pudo activar el socio.")

            # --------------------------------------------------
            # 9. CONFIRMAR TODA LA OPERACIÓN
            # --------------------------------------------------

            # Este es el único commit de todo el proceso.
            conexion.commit()

            return True

        except Exception as error:

            print(f"Error al aprobar la solicitud del socio: {error}")

            # Ante cualquier error, revertimos todas las operaciones.
            if conexion is not None:
                try:
                    conexion.rollback()

                except Exception as error_rollback:
                    print(
                        f"Error al revertir la transacción: "
                        f"{error_rollback}"
                    )

            return False

        finally:

            # Liberamos los recursos utilizados.
            # El cierre de ambos se intenta de manera independiente.
            self._cerrar_recursos(cursor, conexion)
