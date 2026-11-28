

import re
from datetime import date

from werkzeug.security import generate_password_hash

from models.clase_usuario import Usuario
from models.clase_socio import Socio
from repositories.usuario_repository import UsuarioRepository
from repositories.registro_socio_repository import RegistroSocioRepository


class RegistroSocioService:

    def __init__(self):
        # Repositorios necesarios para verificar los datos
        # y registrar al usuario junto con el socio.
        self.__usuario_repository = UsuarioRepository()
        self.__registro_repository = RegistroSocioRepository()

    def registrar(
        self,
        dni,
        nombre,
        apellido,
        telefono,
        email,
        password,
        confirmar_password
    ):
        # Normalizamos los datos de texto antes de validarlos.
        dni = str(dni).strip()
        nombre = nombre.strip() if nombre else ""
        apellido = apellido.strip() if apellido else ""
        telefono = telefono.strip() if telefono else ""
        email = email.strip().lower() if email else ""

        # Validamos que se hayan completado los campos obligatorios.
        if not all([dni, nombre, apellido, telefono, email, password]):
            return False, "Todos los campos son obligatorios."

        # El DNI debe contener exactamente ocho dígitos.
        if not re.fullmatch(r"\d{8}", dni):
            return False, "El DNI debe contener exactamente 8 dígitos."

        # Verificamos un formato básico de correo electrónico.
        patron_email = r"^[\w.+-]+@[\w-]+(?:\.[\w-]+)+$"

        if not re.fullmatch(patron_email, email):
            return False, "El correo electrónico no tiene un formato válido."

        # Exigimos una contraseña de al menos ocho caracteres.
        if len(password) < 8:
            return False, "La contraseña debe tener al menos 8 caracteres."

        # Ambas contraseñas deben coincidir.
        if password != confirmar_password:
            return False, "Las contraseñas no coinciden."

        try:
            # Comprobamos que el DNI no esté registrado previamente.
            if self.__usuario_repository.obtener_por_dni(dni) is not None:
                return False, "Ya existe un usuario registrado con ese DNI."

            # Comprobamos que el correo no esté siendo utilizado.
            if self.__usuario_repository.obtener_por_email(email) is not None:
                return False, "Ya existe un usuario registrado con ese correo."

            # Generamos el hash seguro de la contraseña.
            password_hash = generate_password_hash(password)

            # Creamos el usuario con rol SOCIO e inicialmente inactivo.
            usuario = Usuario(
                dni=dni,
                nombre=nombre,
                apellido=apellido,
                telefono=telefono,
                email=email,
                password_hash=password_hash,
                rol="SOCIO",
                activo=False
            )

            # Creamos el socio con la fecha actual e inicialmente inactivo.
            socio = Socio(
                dni=dni,
                fecha_alta=date.today(),
                activo=False
            )

            # El repositorio registra ambos registros en una
            # única transacción para evitar altas incompletas.
            registrado = self.__registro_repository.registrar(
                usuario,
                socio
            )

            if not registrado:
                return False, "No se pudo completar el registro."

            return True, "La solicitud de registro fue recibida correctamente."

        except Exception as error:
            # Evitamos que un error interno interrumpa la aplicación.
            print(f"Error en RegistroSocioService: {error}")
            return False, "Ocurrió un error al procesar el registro."
