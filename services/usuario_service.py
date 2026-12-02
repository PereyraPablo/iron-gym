

# Importamos el repositorio encargado de acceder a los datos de usuarios.
from repositories.usuario_repository import UsuarioRepository


class UsuarioService:
    """
    Servicio encargado de gestionar las reglas de negocio
    relacionadas con los usuarios del gimnasio.

    Recibe solicitudes del controlador, valida los datos
    y utiliza el repositorio para acceder a MySQL.
    """

    def __init__(self):
        # Creamos el repositorio que utilizará el servicio.
        self.__repositorio = UsuarioRepository()

    # --------------------------------------------------
    # CONSULTAS
    # --------------------------------------------------

    def obtener_por_dni(self, dni):
        """
        Busca un usuario mediante su DNI.

        Retorna:
            El objeto Usuario si existe.
            None si no se encuentra.
        """

        # Validamos que el DNI sea un texto de 8 dígitos.
        if (
            not isinstance(dni, str)
            or len(dni.strip()) != 8
            or not dni.strip().isdigit()
        ):
            raise ValueError("El DNI del usuario no es válido.")

        # Buscamos al usuario mediante su DNI.
        return self.__repositorio.obtener_por_dni(dni.strip())

    def obtener_por_email(self, email):
        """
        Busca un usuario mediante su correo electrónico.

        Retorna:
            El objeto Usuario si existe.
            None si no se encuentra.
        """

        # Validamos que el email sea un texto.
        if not isinstance(email, str) or not email.strip():
            raise ValueError("El email del usuario no es válido.")

        # Normalizamos el email eliminando espacios y pasando
        # sus caracteres a minúsculas.
        email = email.strip().lower()

        # Comprobamos que tenga un formato básico de email.
        if (
            "@" not in email
            or "." not in email.split("@")[-1]
            or " " in email
        ):
            raise ValueError("El formato del email no es válido.")

        # Buscamos al usuario mediante su email.
        return self.__repositorio.obtener_por_email(email)

    # --------------------------------------------------
    # VALIDACIONES DE NEGOCIO
    # --------------------------------------------------

    def _validar_datos_personales(
        self,
        nombre,
        apellido,
        telefono,
        email
    ):
        """
        Comprueba que los datos personales recibidos
        respeten las reglas de negocio.
        """

        # Validamos que el nombre sea un texto.
        if not isinstance(nombre, str) or not nombre.strip():
            raise ValueError("El nombre del usuario es obligatorio.")

        # Validamos que el apellido sea un texto.
        if not isinstance(apellido, str) or not apellido.strip():
            raise ValueError("El apellido del usuario es obligatorio.")

        # Comprobamos que nombre y apellido no superen
        # el tamaño permitido por la base de datos.
        if len(nombre.strip()) > 60:
            raise ValueError("El nombre no puede superar los 60 caracteres.")

        if len(apellido.strip()) > 60:
            raise ValueError("El apellido no puede superar los 60 caracteres.")

        # Validamos que el teléfono sea un texto.
        if not isinstance(telefono, str) or not telefono.strip():
            raise ValueError("El teléfono del usuario es obligatorio.")

        # Comprobamos que el teléfono no supere los 25 caracteres.
        if len(telefono.strip()) > 25:
            raise ValueError("El teléfono no puede superar los 25 caracteres.")

        # Validamos que el email sea un texto.
        if not isinstance(email, str) or not email.strip():
            raise ValueError("El email del usuario es obligatorio.")

        # Normalizamos el email.
        email = email.strip().lower()

        # Comprobamos que tenga un formato básico de email.
        if (
            len(email) > 120
            or "@" not in email
            or "." not in email.split("@")[-1]
            or " " in email
        ):
            raise ValueError("El formato del email no es válido.")

        # Devolvemos los datos normalizados.
        return (
            nombre.strip(),
            apellido.strip(),
            telefono.strip(),
            email
        )

    # --------------------------------------------------
    # ACTUALIZACIÓN DE DATOS PERSONALES
    # --------------------------------------------------

    def actualizar_datos_personales(
        self,
        dni,
        nombre,
        apellido,
        telefono,
        email
    ):
        """
        Valida y actualiza los datos personales de un usuario.

        No permite modificar el DNI, la contraseña,
        el rol ni el estado de la cuenta.

        Retorna:
            True si la actualización se realiza correctamente.
        """

        # Validamos el DNI antes de continuar.
        if (
            not isinstance(dni, str)
            or len(dni.strip()) != 8
            or not dni.strip().isdigit()
        ):
            raise ValueError("El DNI del usuario no es válido.")

        dni = dni.strip()

        # Validamos y normalizamos los datos personales.
        nombre, apellido, telefono, email = (
            self._validar_datos_personales(
                nombre,
                apellido,
                telefono,
                email
            )
        )

        # Comprobamos que el usuario exista.
        usuario = self.__repositorio.obtener_por_dni(dni)

        if usuario is None:
            raise ValueError("No existe un usuario con ese DNI.")

        # Buscamos si el email ya pertenece a otro usuario.
        usuario_email = self.__repositorio.obtener_por_email(email)

        if (
            usuario_email is not None
            and usuario_email.dni != dni
        ):
            raise ValueError(
                "Ya existe otro usuario registrado con ese email."
            )

        # Si todas las validaciones pasan, actualizamos los datos.
        resultado = self.__repositorio.actualizar_datos_personales(
            dni,
            nombre,
            apellido,
            telefono,
            email
        )

        if not resultado:
            raise RuntimeError(
                "No se pudieron actualizar los datos personales."
            )

        return resultado
