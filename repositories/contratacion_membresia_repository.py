

# Importamos las herramientas necesarias para trabajar con MySQL
# y para calcular fechas.
import mysql.connector

from datetime import date, timedelta
from decimal import Decimal

# Importamos la función para obtener conexiones con MySQL.
from connection import obtener_conexion

# Importamos los modelos que vamos a registrar.
from models.clase_membresia import Membresia
from models.clase_pago import Pago

# Importamos los repositorios que se encargarán de insertar
# cada registro en sus respectivas tablas.
from repositories.membresia_repository import MembresiaRepository
from repositories.pago_repository import PagoRepository


class ContratacionMembresiaRepository:
    """
    Repositorio encargado de registrar una nueva contratación
    de membresía para un socio existente.

    La operación incluye:
    - Verificar que el socio esté activo.
    - Verificar que el plan siga activo y conserve sus datos.
    - Comprobar que la fecha de inicio sea correcta.
    - Registrar la membresía.
    - Registrar el pago correspondiente.
    - Registrar las notificaciones.

    Todos estos pasos se ejecutan dentro de una única
    transacción de MySQL.

    Si ocurre un error, se revierte toda la operación.
    """

    def __init__(self):

        # Creamos los repositorios que utilizaremos para
        # registrar la membresía y el pago.
        self.__membresia_repository = MembresiaRepository()
        self.__pago_repository = PagoRepository()

    # --------------------------------------------------
    # MÉTODO PRIVADO: CERRAR RECURSOS
    # --------------------------------------------------

    def __cerrar_recursos(self, cursor, conexion):

        """
        Cierra el cursor y la conexión utilizados
        durante la operación.

        Cada recurso se cierra independientemente para
        evitar que un error al cerrar uno impida cerrar el otro.
        """

        if cursor is not None:
            try:
                cursor.close()
            except mysql.connector.Error:
                pass

        if conexion is not None:
            try:
                conexion.close()
            except mysql.connector.Error:
                pass

    # --------------------------------------------------
    # MÉTODO PRIVADO: VALIDAR DATOS DEL ADMINISTRADOR
    # --------------------------------------------------

    def __validar_administrador(self, dni_administrador):

        """
        Verifica que el DNI del administrador tenga
        el formato esperado.
        """

        return (
            isinstance(dni_administrador, str)
            and len(dni_administrador) == 8
            and dni_administrador.isdigit()
        )

    # --------------------------------------------------
    # MÉTODO PRIVADO: VALIDAR SOCIO Y BLOQUEAR SU REGISTRO
    # --------------------------------------------------

    def __bloquear_socio(self, cursor, dni_socio):

        """
        Verifica que el socio exista y que tanto su registro
        de socio como su usuario estén activos.

        FOR UPDATE bloquea el registro del socio durante
        la transacción. Así evitamos que dos contrataciones
        simultáneas calculen fechas incompatibles.
        """

        consulta = """
            SELECT s.dni
            FROM socios AS s
            INNER JOIN usuarios AS u
                ON u.dni = s.dni
            WHERE s.dni = %s
              AND s.activo = TRUE
              AND u.activo = TRUE
              AND u.rol = 'SOCIO'
            FOR UPDATE
        """

        cursor.execute(consulta, (dni_socio,))

        socio = cursor.fetchone()

        if socio is None:
            raise ValueError(
                "El socio no existe o se encuentra inactivo."
            )

    # --------------------------------------------------
    # MÉTODO PRIVADO: VALIDAR PLAN
    # --------------------------------------------------

    def __validar_plan(self, cursor, membresia):

        """
        Comprueba que el plan utilizado para construir
        la membresía continúe activo en la base de datos.

        También verifica que el importe y la duración
        coincidan con los datos comerciales actuales.

        Esto evita confiar en valores enviados desde
        el navegador o utilizar información desactualizada.
        """

        consulta = """
            SELECT
                precio,
                duracion_valor,
                unidad_duracion
            FROM planes
            WHERE nombre = %s
              AND activo = TRUE
            FOR UPDATE
        """

        cursor.execute(
            consulta,
            (membresia.nombre_plan,)
        )

        plan = cursor.fetchone()

        if plan is None:
            raise ValueError(
                "El plan seleccionado no existe o está inactivo."
            )

        # Convertimos el precio obtenido de MySQL a Decimal
        # para compararlo correctamente con el importe contratado.
        precio_plan = Decimal(str(plan["precio"]))

        # Verificamos que los datos de la membresía coincidan
        # con los datos actuales del plan.
        if precio_plan != membresia.importe_contratado:
            raise ValueError(
                "El importe del plan cambió. Debe actualizarse "
                "la información antes de continuar."
            )

        if plan["duracion_valor"] != membresia.duracion_contratada:
            raise ValueError(
                "La duración del plan cambió. Debe actualizarse "
                "la información antes de continuar."
            )

        if plan["unidad_duracion"] != membresia.unidad_duracion:
            raise ValueError(
                "La unidad de duración del plan no coincide."
            )

    # --------------------------------------------------
    # MÉTODO PRIVADO: VALIDAR FECHA DE INICIO
    # --------------------------------------------------

    def __validar_fecha_inicio(self, cursor, membresia):

        """
        Comprueba que la nueva membresía comience después
        de la última membresía vigente que todavía no venció.

        Si existe una membresía vigente futura, la nueva
        contratación debe comenzar al día siguiente de su
        vencimiento.

        Si no existe ninguna, debe comenzar hoy.

        Esta comprobación se realiza después de bloquear
        el registro del socio.
        """

        fecha_actual = date.today()

        consulta = """
            SELECT fecha_vencimiento
            FROM membresias
            WHERE dni_socio = %s
              AND estado = 'VIGENTE'
              AND fecha_vencimiento >= %s
            ORDER BY fecha_vencimiento DESC, id_membresia DESC
            FOR UPDATE
        """

        cursor.execute(
            consulta,
            (membresia.dni_socio, fecha_actual)
        )

        membresias_vigentes = cursor.fetchall()

        # Por defecto, una nueva contratación comienza hoy.
        fecha_inicio_esperada = fecha_actual

        # Si existe una membresía vigente futura,
        # comenzamos después de su vencimiento más lejano.
        if membresias_vigentes:

            ultima_fecha = membresias_vigentes[0]["fecha_vencimiento"]

            fecha_inicio_esperada = (
                ultima_fecha + timedelta(days=1)
            )

        # Comparamos la fecha calculada por el servicio
        # con la fecha esperada según los datos actuales de MySQL.
        if membresia.fecha_inicio != fecha_inicio_esperada:

            raise ValueError(
                "La fecha de inicio de la membresía está desactualizada. "
                "Volvé a intentar la contratación."
            )

    # --------------------------------------------------
    # MÉTODO PRINCIPAL: CONTRATAR MEMBRESÍA
    # --------------------------------------------------

    def contratar(
        self,
        membresia,
        dni_administrador,
        medio_pago,
        notificacion_service,
        referencia=None,
        observaciones=None
    ):

        """
        Registra una nueva contratación para un socio existente.

        La operación registra la membresía, el pago y las
        notificaciones dentro de una única transacción.

        No modifica el estado del usuario ni del socio,
        ya que este método no corresponde a la aprobación
        inicial de una solicitud.

        Retorna:
            True: si toda la operación se completó correctamente.
            False: si ocurrió algún error.
        """

        # --------------------------------------------------
        # 1. VALIDACIONES PREVIAS
        # --------------------------------------------------

        # Verificamos que recibamos un objeto Membresia.
        if not isinstance(membresia, Membresia):
            return False

        # La nueva membresía debe quedar vigente.
        if membresia.estado != "VIGENTE":
            return False

        # Validamos el DNI del administrador.
        if not self.__validar_administrador(dni_administrador):
            return False

        # El administrador que registra la membresía debe
        # coincidir con el administrador que realiza la operación.
        if membresia.registrado_por != dni_administrador:
            return False

        # Verificamos que el medio de pago esté permitido.
        if medio_pago not in ("EFECTIVO", "TRANSFERENCIA"):
            return False

        # Comprobamos que el servicio de notificaciones tenga
        # los métodos necesarios para generar y registrar avisos.
        if not callable(
            getattr(
                notificacion_service,
                "generar_por_membresia",
                None
            )
        ):
            return False

        if not callable(
            getattr(
                notificacion_service,
                "registrar_notificaciones",
                None
            )
        ):
            return False

        # --------------------------------------------------
        # 2. PREPARAR LA TRANSACCIÓN
        # --------------------------------------------------

        conexion = None
        cursor = None

        try:

            # Obtenemos una conexión con MySQL.
            conexion = obtener_conexion()

            if conexion is None:
                return False

            # Iniciamos una única transacción para toda
            # la operación de contratación.
            conexion.start_transaction()

            # Creamos un cursor que devuelve los registros
            # de MySQL como diccionarios.
            cursor = conexion.cursor(dictionary=True)

            # --------------------------------------------------
            # 3. BLOQUEAR Y VALIDAR EL SOCIO
            # --------------------------------------------------

            self.__bloquear_socio(
                cursor,
                membresia.dni_socio
            )

            # --------------------------------------------------
            # 4. VALIDAR EL PLAN
            # --------------------------------------------------

            self.__validar_plan(
                cursor,
                membresia
            )

            # --------------------------------------------------
            # 5. VALIDAR LA FECHA DE INICIO
            # --------------------------------------------------

            self.__validar_fecha_inicio(
                cursor,
                membresia
            )

            # --------------------------------------------------
            # 6. REGISTRAR LA MEMBRESÍA
            # --------------------------------------------------

            # Utilizamos la conexión de esta transacción.
            # El repositorio no realizará un commit independiente.
            id_membresia = self.__membresia_repository.registrar(
                membresia,
                conexion=conexion
            )

            if not id_membresia:
                raise RuntimeError(
                    "No se pudo registrar la nueva membresía."
                )

            # Asignamos el identificador generado al objeto.
            # Lo necesitamos para registrar el pago y generar
            # las notificaciones correspondientes.
            membresia.id_membresia = id_membresia

            # --------------------------------------------------
            # 7. REGISTRAR EL PAGO
            # --------------------------------------------------

            # Creamos el pago con el importe contratado.
            # El pago representa un cobro recibido y verificado
            # por el administrador fuera de la aplicación.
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
                conexion=conexion
            )

            if not id_pago:
                raise RuntimeError(
                    "No se pudo registrar el pago de la membresía."
                )

            # --------------------------------------------------
            # 8. GENERAR Y REGISTRAR LAS NOTIFICACIONES
            # --------------------------------------------------

            # Generamos las notificaciones correspondientes
            # a la nueva membresía.
            notificaciones = (
                notificacion_service.generar_por_membresia(
                    membresia
                )
            )

            # Registramos todas las notificaciones utilizando
            # la misma conexión de la transacción.
            resultado_notificaciones = (
                notificacion_service.registrar_notificaciones(
                    notificaciones,
                    conexion=conexion
                )
            )

            if not resultado_notificaciones:
                raise RuntimeError(
                    "No se pudieron registrar las notificaciones."
                )

            # --------------------------------------------------
            # 9. CONFIRMAR LA TRANSACCIÓN
            # --------------------------------------------------

            # Confirmamos todos los registros juntos:
            # membresía, pago y notificaciones.
            conexion.commit()

            return True

        except Exception:

            # Si falla cualquier paso, revertimos todos
            # los cambios realizados durante la transacción.
            if conexion is not None:
                try:
                    conexion.rollback()
                except mysql.connector.Error:
                    pass

            return False

        finally:

            # Independientemente del resultado, cerramos
            # el cursor y la conexión.
            self.__cerrar_recursos(
                cursor,
                conexion
            )
