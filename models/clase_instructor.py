

from datetime import date


class Instructor:
    """
    Representa a un instructor que trabaja en Iron Gym.

    Esta clase contiene los atributos correspondientes
    a la tabla instructores de la base de datos.

    Los datos personales y de acceso se encuentran
    en la clase Usuario y no se repiten aquí.

    Utiliza encapsulamiento mediante propiedades
    para controlar el acceso y la modificación de sus datos.
    """

    def __init__(
        self,
        dni=None,
        especialidad=None,
        activo=True,
        fecha_alta=None
    ):
        # Utilizamos las propiedades para asignar los valores.
        self.dni = dni
        self.especialidad = especialidad
        self.activo = activo
        self.fecha_alta = fecha_alta

    # --------------------------------------------------
    # DNI
    # --------------------------------------------------

    @property
    def dni(self):
        return self.__dni

    @dni.setter
    def dni(self, valor):
        # El DNI debe ser un texto de exactamente 8 dígitos.
        # Lo almacenamos como texto para conservar posibles ceros iniciales.
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError("El DNI del instructor es obligatorio.")

        valor = valor.strip()

        if len(valor) != 8 or not valor.isdigit():
            raise ValueError("El DNI debe contener exactamente 8 dígitos.")

        self.__dni = valor

    # --------------------------------------------------
    # ESPECIALIDAD
    # --------------------------------------------------

    @property
    def especialidad(self):
        return self.__especialidad

    @especialidad.setter
    def especialidad(self, valor):
        # La especialidad es opcional en la base de datos.
        if valor is None:
            self.__especialidad = None
            return

        if not isinstance(valor, str):
            raise ValueError("La especialidad debe ser un texto.")

        valor = valor.strip()

        # Evitamos almacenar una cadena vacía.
        self.__especialidad = valor if valor else None

    # --------------------------------------------------
    # ESTADO
    # --------------------------------------------------

    @property
    def activo(self):
        return self.__activo

    @activo.setter
    def activo(self, valor):
        # El estado debe ser un booleano real.
        if not isinstance(valor, bool):
            raise ValueError("El estado del instructor debe ser True o False.")

        self.__activo = valor

    # --------------------------------------------------
    # FECHA DE ALTA
    # --------------------------------------------------

    @property
    def fecha_alta(self):
        return self.__fecha_alta

    @fecha_alta.setter
    def fecha_alta(self, valor):
        # La fecha de alta es obligatoria.
        if not isinstance(valor, date):
            raise ValueError("La fecha de alta debe ser una fecha válida.")

        self.__fecha_alta = valor
