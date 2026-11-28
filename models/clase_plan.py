

from decimal import Decimal, InvalidOperation


class Plan:
    """
    Modelo que representa un plan comercial del gimnasio.

    Contiene los datos de cada plan y controla que sus
    atributos respeten las reglas de negocio establecidas.
    """

    def __init__(
        self,
        nombre,
        descripcion=None,
        precio=None,
        duracion_valor=None,
        unidad_duracion=None,
        activo=True
    ):
        # Utilizamos los setters para validar los datos
        # incluso cuando se crea un nuevo objeto Plan.
        self.nombre = nombre
        self.descripcion = descripcion
        self.precio = precio
        self.duracion_valor = duracion_valor
        self.unidad_duracion = unidad_duracion
        self.activo = activo

    # --------------------------------------------------
    # PROPIEDADES Y SETTERS
    # --------------------------------------------------

    @property
    def nombre(self):
        return self.__nombre

    @nombre.setter
    def nombre(self, valor):
        # El nombre del plan es obligatorio.
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError("El nombre del plan es obligatorio.")

        self.__nombre = valor.strip()

    @property
    def descripcion(self):
        return self.__descripcion

    @descripcion.setter
    def descripcion(self, valor):
        # La descripción es opcional.
        if valor is not None and not isinstance(valor, str):
            raise ValueError("La descripción del plan no es válida.")

        self.__descripcion = valor.strip() if valor else None

    @property
    def precio(self):
        return self.__precio

    @precio.setter
    def precio(self, valor):
        # Utilizamos Decimal para evitar imprecisiones
        # en los cálculos relacionados con importes monetarios.
        if isinstance(valor, bool) or valor is None:
            raise ValueError("El precio del plan no es válido.")

        try:
            precio = Decimal(str(valor))
        except (InvalidOperation, ValueError, TypeError):
            raise ValueError("El precio del plan no es válido.")

        # El precio debe ser un número positivo y finito.
        if not precio.is_finite() or precio <= 0:
            raise ValueError("El precio del plan debe ser mayor que cero.")

        self.__precio = precio

    @property
    def duracion_valor(self):
        return self.__duracion_valor

    @duracion_valor.setter
    def duracion_valor(self, valor):
        # La duración debe expresarse mediante un entero positivo.
        if (
            isinstance(valor, bool)
            or not isinstance(valor, int)
            or valor <= 0
        ):
            raise ValueError("La duración del plan debe ser un entero positivo.")

        self.__duracion_valor = valor

    @property
    def unidad_duracion(self):
        return self.__unidad_duracion

    @unidad_duracion.setter
    def unidad_duracion(self, valor):
        # La base de datos admite únicamente días o meses.
        if not isinstance(valor, str):
            raise ValueError("La unidad de duración no es válida.")

        unidad = valor.strip().upper()

        if unidad not in ("DIA", "MES"):
            raise ValueError("La unidad debe ser DIA o MES.")

        self.__unidad_duracion = unidad

    @property
    def activo(self):
        return self.__activo

    @activo.setter
    def activo(self, valor):
        # El estado debe ser un valor booleano real.
        if not isinstance(valor, bool):
            raise ValueError("El estado del plan debe ser verdadero o falso.")

        self.__activo = valor
