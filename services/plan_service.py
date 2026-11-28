

from models.clase_plan import Plan
from repositories.plan_repository import PlanRepository


class PlanService:
    """
    Servicio encargado de gestionar las reglas de negocio
    relacionadas con los planes comerciales del gimnasio.

    Recibe solicitudes de los controladores, valida los datos
    y utiliza PlanRepository para consultar MySQL.
    """

    def __init__(self):
        # Creamos el repositorio que utilizará el servicio.
        self.__repositorio = PlanRepository()

    # --------------------------------------------------
    # CONSULTAS
    # --------------------------------------------------

    def listar_todos(self):
        """
        Obtiene todos los planes registrados.

        Incluye tanto los planes activos como los inactivos.
        """

        return self.__repositorio.listar_todos()

    def listar_activos(self):
        """
        Obtiene únicamente los planes disponibles para contratar.
        """

        return self.__repositorio.listar_activos()

    # --------------------------------------------------
    # VALIDACIONES DE NEGOCIO
    # --------------------------------------------------

    def validar_plan(self, plan):
        """
        Comprueba que el objeto recibido sea un Plan válido.

        Retorna True si supera todas las validaciones.
        """

        if not isinstance(plan, Plan):
            raise ValueError("Los datos recibidos no corresponden a un plan.")

        # Verificamos que el nombre del plan no esté vacío.
        if not plan.nombre.strip():
            raise ValueError("El nombre del plan es obligatorio.")

        # Comprobamos que el precio sea positivo.
        if plan.precio <= 0:
            raise ValueError("El precio del plan debe ser mayor que cero.")

        # Comprobamos que la duración sea positiva.
        if plan.duracion_valor <= 0:
            raise ValueError("La duración del plan debe ser mayor que cero.")

        # Verificamos que la unidad de duración sea válida.
        if plan.unidad_duracion not in ("DIA", "MES"):
            raise ValueError("La unidad de duración no es válida.")

        # Comprobamos que el estado sea booleano.
        if not isinstance(plan.activo, bool):
            raise ValueError("El estado del plan no es válido.")

        return True
