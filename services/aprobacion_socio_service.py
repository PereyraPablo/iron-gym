

from datetime import date, timedelta
import calendar

from models.clase_membresia import Membresia
from repositories.aprobacion_socio_repository import AprobacionSocioRepository
from services.plan_service import PlanService
from services.notificacion_service import NotificacionService


class AprobacionSocioService:
    """
    Servicio encargado de gestionar la aprobación
    de las solicitudes de inscripción de nuevos socios.

    Valida los datos recibidos, obtiene el plan seleccionado,
    calcula las fechas de vigencia y prepara la membresía.

    La persistencia y la transacción completa quedan
    a cargo de AprobacionSocioRepository.
    """

    MEDIOS_PAGO_VALIDOS = ("EFECTIVO", "TRANSFERENCIA")

    def __init__(self):

        # Repositorio que coordina la transacción de aprobación.
        self.__repositorio = AprobacionSocioRepository()

        # Servicio encargado de consultar y validar los planes.
        self.__plan_service = PlanService()

        # Servicio encargado de generar las notificaciones.
        self.__notificacion_service = NotificacionService()

    # --------------------------------------------------
    # CONSULTA DE SOLICITUDES PENDIENTES
    # --------------------------------------------------

    def listar_pendientes(self):
        """
        Obtiene las solicitudes de inscripción que
        todavía esperan la aprobación del administrador.
        """

        return self.__repositorio.listar_pendientes()

    # --------------------------------------------------
    # VALIDACIONES
    # --------------------------------------------------

    def _validar_dni(self, dni):
        """
        Verifica que el DNI tenga el formato esperado.
        """

        if not isinstance(dni, str):
            raise ValueError("El DNI debe ser un texto.")

        dni = dni.strip()

        if len(dni) != 8 or not dni.isdigit():
            raise ValueError("El DNI debe tener exactamente 8 dígitos.")

        return dni

    def _validar_datos_aprobacion(
        self,
        dni_socio,
        nombre_plan,
        dni_administrador,
        medio_pago
    ):
        """
        Valida los datos necesarios para aprobar una solicitud.
        """

        dni_socio = self._validar_dni(dni_socio)
        dni_administrador = self._validar_dni(dni_administrador)

        if not isinstance(nombre_plan, str) or not nombre_plan.strip():
            raise ValueError("Debe seleccionar un plan.")

        nombre_plan = nombre_plan.strip()

        if not isinstance(medio_pago, str):
            raise ValueError("El medio de pago no es válido.")

        medio_pago = medio_pago.strip().upper()

        if medio_pago not in self.MEDIOS_PAGO_VALIDOS:
            raise ValueError(
                "El medio de pago debe ser EFECTIVO o TRANSFERENCIA."
            )

        return dni_socio, nombre_plan, dni_administrador, medio_pago

    # --------------------------------------------------
    # CÁLCULO DE FECHAS
    # --------------------------------------------------

    def _sumar_meses(self, fecha, cantidad_meses):
        """
        Suma meses calendario a una fecha.

        Si el mes de destino tiene menos días que el mes
        original, se utiliza el último día disponible.

        Ejemplo:
            31/01 + 1 mes = 28/02 (en un año no bisiesto).
        """

        # Convertimos año y mes en un índice para facilitar
        # el cálculo cuando se supera diciembre.
        indice_mes = (
            fecha.year * 12
            + fecha.month - 1
            + cantidad_meses
        )

        nuevo_anio = indice_mes // 12
        nuevo_mes = indice_mes % 12 + 1

        # Obtenemos la cantidad de días del mes de destino.
        ultimo_dia = calendar.monthrange(
            nuevo_anio,
            nuevo_mes
        )[1]

        # Conservamos el día original siempre que sea posible.
        nuevo_dia = min(fecha.day, ultimo_dia)

        return date(
            nuevo_anio,
            nuevo_mes,
            nuevo_dia
        )

    def _calcular_fecha_vencimiento(self, fecha_inicio, plan):
        """
        Calcula la fecha de vencimiento según la duración
        y la unidad del plan.

        El día de inicio cuenta como el primer día de vigencia.
        """

        if plan.unidad_duracion == "DIA":

            # Un plan de 15 días vence 14 días después
            # de su fecha de inicio.
            return fecha_inicio + timedelta(
                days=plan.duracion_valor - 1
            )

        if plan.unidad_duracion == "MES":

            # Sumamos meses calendario y restamos un día,
            # porque el día de inicio también cuenta.
            fecha_final = self._sumar_meses(
                fecha_inicio,
                plan.duracion_valor
            )

            return fecha_final - timedelta(days=1)

        raise ValueError("La unidad de duración del plan no es válida.")

    # --------------------------------------------------
    # BÚSQUEDA Y VALIDACIÓN DEL PLAN
    # --------------------------------------------------

    def _obtener_plan_activo(self, nombre_plan):
        """
        Busca el plan seleccionado entre los planes activos.

        No permite aprobar solicitudes con planes inexistentes
        o desactivados.
        """

        planes = self.__plan_service.listar_activos()

        if not planes:
            raise RuntimeError("No hay planes activos disponibles.")

        for plan in planes:

            if plan.nombre == nombre_plan:

                # Aplicamos las validaciones del servicio de planes.
                if not self.__plan_service.validar_plan(plan):
                    raise ValueError("Los datos del plan no son válidos.")

                return plan

        raise ValueError("El plan seleccionado no existe o está inactivo.")

    # --------------------------------------------------
    # APROBACIÓN
    # --------------------------------------------------

    def aprobar(
        self,
        dni_socio,
        nombre_plan,
        dni_administrador,
        medio_pago,
        referencia=None,
        observaciones=None
    ):
        """
        Aprueba una solicitud de inscripción.

        Verifica los datos, obtiene el plan, calcula las fechas
        y prepara la membresía.

        Finalmente delega toda la operación al repositorio.

        Retorna:
            True si la aprobación se realizó correctamente.
            False si el repositorio informa un error.

        Las validaciones incorrectas generan ValueError.
        """

        # --------------------------------------------------
        # 1. VALIDAR LOS DATOS RECIBIDOS
        # --------------------------------------------------

        (
            dni_socio,
            nombre_plan,
            dni_administrador,
            medio_pago
        ) = self._validar_datos_aprobacion(
            dni_socio,
            nombre_plan,
            dni_administrador,
            medio_pago
        )

        # --------------------------------------------------
        # 2. OBTENER EL PLAN SELECCIONADO
        # --------------------------------------------------

        plan = self._obtener_plan_activo(nombre_plan)

        # --------------------------------------------------
        # 3. DEFINIR LAS FECHAS DE LA MEMBRESÍA
        # --------------------------------------------------

        # La vigencia comienza el día en que el administrador
        # aprueba la solicitud y registra el pago.
        fecha_inicio = date.today()

        fecha_vencimiento = self._calcular_fecha_vencimiento(
            fecha_inicio,
            plan
        )

        # --------------------------------------------------
        # 4. PREPARAR LA MEMBRESÍA
        # --------------------------------------------------

        # Guardamos una copia de los datos comerciales del plan.
        # Así, futuros cambios de precio o duración no modificarán
        # las condiciones de una membresía ya contratada.
        membresia = Membresia(
            dni_socio=dni_socio,
            nombre_plan=plan.nombre,
            registrado_por=dni_administrador,
            fecha_inicio=fecha_inicio,
            fecha_vencimiento=fecha_vencimiento,
            importe_contratado=plan.precio,
            duracion_contratada=plan.duracion_valor,
            unidad_duracion=plan.unidad_duracion,
            estado="VIGENTE"
        )

        # --------------------------------------------------
        # 5. EJECUTAR LA APROBACIÓN
        # --------------------------------------------------

        # El repositorio se encarga de registrar la membresía,
        # el pago, las notificaciones y activar al usuario y socio.
        #
        # Todas esas operaciones utilizan una única transacción.
        return self.__repositorio.aprobar(
            membresia=membresia,
            dni_administrador=dni_administrador,
            medio_pago=medio_pago,
            notificacion_service=self.__notificacion_service,
            referencia=referencia,
            observaciones=observaciones
        )
