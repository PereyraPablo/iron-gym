
import traceback

# Importamos las herramientas necesarias para trabajar con fechas
# y para manejar importes monetarios.
from datetime import date, timedelta
from decimal import Decimal
import calendar

# Importamos los modelos y servicios que vamos a utilizar.
from models.clase_membresia import Membresia

from repositories.contratacion_membresia_repository import (
    ContratacionMembresiaRepository
)

from services.plan_service import PlanService
from services.membresia_service import MembresiaService
from services.notificacion_service import NotificacionService


class ContratacionMembresiaService:
    """
    Servicio encargado de gestionar las reglas de negocio
    relacionadas con la contratación de nuevas membresías
    para socios existentes.

    Se ocupa de:
    - Validar los datos recibidos.
    - Obtener el plan comercial desde la base de datos.
    - Determinar la fecha de inicio.
    - Calcular la fecha de vencimiento.
    - Construir el objeto Membresia.
    - Delegar el registro al repositorio.

    No modifica los datos personales ni el estado del socio.
    """

    def __init__(self):

        # Creamos el repositorio encargado de registrar
        # la contratación dentro de una única transacción.
        self.__repositorio = ContratacionMembresiaRepository()

        # Creamos los servicios necesarios para consultar
        # los planes y el historial de membresías.
        self.__plan_service = PlanService()
        self.__membresia_service = MembresiaService()

        # Creamos el servicio encargado de generar
        # y registrar las notificaciones.
        self.__notificacion_service = NotificacionService()

    # --------------------------------------------------
    # MÉTODO PRIVADO: VALIDAR DNI
    # --------------------------------------------------

    def __validar_dni(self, dni):

        """
        Comprueba que el DNI tenga exactamente ocho dígitos.
        """

        return (
            isinstance(dni, str)
            and len(dni) == 8
            and dni.isdigit()
        )

    # --------------------------------------------------
    # MÉTODO PRIVADO: OBTENER PLAN ACTIVO
    # --------------------------------------------------

    def __obtener_plan_activo(self, nombre_plan):

        """
        Busca el plan solicitado dentro de los planes activos.

        Los datos comerciales se obtienen desde la base de datos.
        Nunca utilizamos el precio ni la duración enviados
        desde el navegador.
        """

        # Consultamos todos los planes activos.
        planes = self.__plan_service.listar_activos()

        if planes is None:
            return None

        # Buscamos el plan cuyo nombre coincida con el solicitado.
        for plan in planes:

            if plan.nombre == nombre_plan and plan.activo:
                return plan

        return None

    # --------------------------------------------------
    # MÉTODO PRIVADO: DETERMINAR FECHA DE INICIO
    # --------------------------------------------------

    def __determinar_fecha_inicio(self, dni_socio):

        """
        Determina cuándo debe comenzar la nueva membresía.

        Reglas:
        - Si existe una membresía vigente que todavía no venció,
          la nueva comienza al día siguiente de su vencimiento
          más lejano.
        - Si no existe ninguna, comienza en la fecha actual.

        De esta manera, las nuevas contrataciones no se
        superponen con períodos que el socio ya tiene pagos.
        """

        fecha_actual = date.today()

        # Consultamos el historial de membresías del socio.
        historial = (
            self.__membresia_service.listar_por_dni_socio(
                dni_socio
            )
        )

        if historial is None:
            raise ValueError(
                "No se pudo consultar el historial de membresías."
            )

        # Filtramos las membresías que siguen vigentes
        # y cuya fecha de vencimiento no quedó en el pasado.
        membresias_vigentes = [
            membresia
            for membresia in historial
            if (
                membresia.estado == "VIGENTE"
                and membresia.fecha_vencimiento >= fecha_actual
            )
        ]

        # Si no hay membresías vigentes futuras,
        # la nueva contratación comienza hoy.
        if not membresias_vigentes:
            return fecha_actual

        # Buscamos el vencimiento más lejano.
        ultima_fecha_vencimiento = max(
            membresia.fecha_vencimiento
            for membresia in membresias_vigentes
        )

        # La nueva membresía comienza al día siguiente.
        return ultima_fecha_vencimiento + timedelta(days=1)

    # --------------------------------------------------
    # MÉTODO PRIVADO: SUMAR MESES
    # --------------------------------------------------

    def __sumar_meses(self, fecha, cantidad_meses):

        """
        Suma una cantidad de meses a una fecha.

        Si el nuevo mes no tiene el mismo día que la fecha
        original, ajusta el día al último día disponible.

        Ejemplo:
            31/01 + 1 mes = 28/02
        """

        # Convertimos año y mes en un índice numérico
        # para poder calcular el nuevo mes.
        indice_mes = (
            fecha.year * 12
            + fecha.month - 1
            + cantidad_meses
        )

        nuevo_anio = indice_mes // 12
        nuevo_mes = indice_mes % 12 + 1

        # Obtenemos la cantidad de días del nuevo mes.
        ultimo_dia = calendar.monthrange(
            nuevo_anio,
            nuevo_mes
        )[1]

        # Si el día original no existe en el nuevo mes,
        # utilizamos el último día disponible.
        nuevo_dia = min(fecha.day, ultimo_dia)

        return date(
            nuevo_anio,
            nuevo_mes,
            nuevo_dia
        )

    # --------------------------------------------------
    # MÉTODO PRIVADO: CALCULAR VENCIMIENTO
    # --------------------------------------------------

    def __calcular_fecha_vencimiento(
        self,
        fecha_inicio,
        duracion,
        unidad_duracion
    ):

        """
        Calcula la fecha de vencimiento según la duración
        comercial del plan.

        Para días:
            Fecha de inicio + duración - 1 día.

        Para meses:
            Se suman los meses correspondientes y se resta
            un día para obtener el último día del período.
        """

        # Validamos la unidad de duración.
        if unidad_duracion == "DIA":

            return (
                fecha_inicio
                + timedelta(days=duracion - 1)
            )

        if unidad_duracion == "MES":

            fecha_siguiente_periodo = self.__sumar_meses(
                fecha_inicio,
                duracion
            )

            return (
                fecha_siguiente_periodo
                - timedelta(days=1)
            )

        raise ValueError(
            "La unidad de duración del plan no es válida."
        )

    # --------------------------------------------------
    # MÉTODO PRINCIPAL: CONTRATAR MEMBRESÍA
    # --------------------------------------------------

    def contratar(
        self,
        dni_socio,
        nombre_plan,
        dni_administrador,
        medio_pago,
        referencia=None,
        observaciones=None
    ):

        """
        Gestiona la contratación de una nueva membresía
        para un socio existente.

        Recibe:
            dni_socio: DNI del socio que contrata.
            nombre_plan: nombre del plan seleccionado.
            dni_administrador: DNI del administrador responsable.
            medio_pago: EFECTIVO o TRANSFERENCIA.
            referencia: dato opcional del pago.
            observaciones: información adicional opcional.

        Retorna:
            True: si la contratación se registró correctamente.
            False: si ocurrió algún error.
        """

        try:

            # --------------------------------------------------
            # 1. VALIDAR LOS DATOS RECIBIDOS
            # --------------------------------------------------

            if not self.__validar_dni(dni_socio):
                return False

            if not self.__validar_dni(dni_administrador):
                return False

            if not isinstance(nombre_plan, str) or not nombre_plan.strip():
                return False

            if medio_pago not in ("EFECTIVO", "TRANSFERENCIA"):
                return False

            # --------------------------------------------------
            # 2. OBTENER EL PLAN ACTIVO
            # --------------------------------------------------

            # Recuperamos el plan desde la base de datos.
            plan = self.__obtener_plan_activo(
                nombre_plan.strip()
            )

            if plan is None:
                return False

            # --------------------------------------------------
            # 3. DETERMINAR FECHAS DE LA MEMBRESÍA
            # --------------------------------------------------

            # Calculamos la fecha de inicio teniendo en cuenta
            # el historial de membresías del socio.
            fecha_inicio = self.__determinar_fecha_inicio(
                dni_socio
            )

            # Calculamos el vencimiento según la duración
            # y unidad comercial del plan.
            fecha_vencimiento = self.__calcular_fecha_vencimiento(
                fecha_inicio,
                plan.duracion_valor,
                plan.unidad_duracion
            )

            # --------------------------------------------------
            # 4. CONSTRUIR EL OBJETO MEMBRESÍA
            # --------------------------------------------------

            # Utilizamos exclusivamente los datos del plan
            # recuperado desde la base de datos.
            membresia = Membresia(
                dni_socio=dni_socio,
                nombre_plan=plan.nombre,
                registrado_por=dni_administrador,
                fecha_inicio=fecha_inicio,
                fecha_vencimiento=fecha_vencimiento,
                importe_contratado=Decimal(str(plan.precio)),
                duracion_contratada=plan.duracion_valor,
                unidad_duracion=plan.unidad_duracion,
                estado="VIGENTE"
            )

            # --------------------------------------------------
            # 5. DELEGAR EL REGISTRO AL REPOSITORIO
            # --------------------------------------------------

            # El repositorio se encarga de registrar la membresía,
            # el pago y las notificaciones dentro de una única
            # transacción de MySQL.
            resultado = self.__repositorio.contratar(
                membresia=membresia,
                dni_administrador=dni_administrador,
                medio_pago=medio_pago,
                notificacion_service=self.__notificacion_service,
                referencia=referencia,
                observaciones=observaciones
            )

            return resultado


        
        except Exception:
            # Mostramos en la terminal el error completo
            # para poder identificar dónde falla la contratación.
            print("\n===== ERROR AL CONTRATAR MEMBRESÍA =====")

            traceback.print_exc()

            print("========================================\n")

            return False

        '''
        except (ValueError, TypeError, AttributeError):
            # Si los datos no son válidos o existe algún problema
            # al preparar la contratación, informamos el fallo.
            return False

        except Exception:
            # Ante cualquier otro error, evitamos que la excepción
            # llegue directamente al controlador.
            return False
        '''

        