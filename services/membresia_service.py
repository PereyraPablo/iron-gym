

from repositories.membresia_repository import MembresiaRepository


class MembresiaService:
    """
    Servicio encargado de gestionar las operaciones
    relacionadas con las membresías de los socios.

    Se comunica con MembresiaRepository para acceder
    a los datos almacenados en la base de datos.
    """

    def __init__(self):
        # Creamos una instancia del repositorio.
        self.repositorio = MembresiaRepository()

    def listar_por_dni_socio(self, dni_socio):
        """
        Obtiene todas las membresías correspondientes
        a un socio determinado.

        Primero valida el DNI y luego solicita los
        registros al repositorio.

        Retorna:
            Una lista de objetos Membresia.
        """

        # Verificamos que se haya proporcionado un DNI.
        if not dni_socio:
            raise ValueError("El DNI del socio es obligatorio.")

        # Verificamos que el DNI tenga exactamente 8 dígitos.
        if not isinstance(dni_socio, str) or not dni_socio.isdigit() or len(dni_socio) != 8:
            raise ValueError("El DNI debe contener exactamente 8 dígitos.")

        # Solicitamos al repositorio las membresías del socio.
        return self.repositorio.listar_por_dni_socio(dni_socio)
