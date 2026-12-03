

# Importamos expresiones regulares para validar el DNI y el email.
import re

# Importamos date para registrar la fecha de alta.
from datetime import date

# Importamos la función para generar hashes seguros de contraseñas.
from werkzeug.security import generate_password_hash

# Importamos los modelos Usuario e Instructor.
from models.clase_usuario import Usuario
from models.clase_instructor import Instructor

# Importamos los repositorios necesarios.
from repositories.usuario_repository import UsuarioRepository
from repositories.instructor_repository import InstructorRepository


class InstructorService:
    """
    Servicio encargado de gestionar la lógica de negocio
    relacionada con los instructores de Iron Gym.

    Valida los datos recibidos y delega las operaciones
    de acceso a datos al repositorio correspondiente.
    """

    def __init__(self):
        # Repositorio para consultar usuarios existentes.
        self.__usuario_repository = UsuarioRepository()

        # Repositorio para gestionar los instructores.
        self.__instructor_repository = InstructorRepository()

    # --------------------------------------------------
    # MÉTODO AUXILIAR
    # --------------------------------------------------

    def _validar_dni(self, dni):
        """
        Comprueba que el DNI tenga exactamente 8 dígitos.

        Retorna:
            El DNI normalizado si es válido.
            None si el formato es incorrecto.
        """

        # Convertimos el DNI a texto y eliminamos espacios.
        dni = str(dni).strip() if dni is not None else ""

        # Comprobamos que tenga exactamente 8 números.
        if not re.fullmatch(r"\d{8}", dni):
            return None

        return dni

    # --------------------------------------------------
    # REGISTRO
    # --------------------------------------------------

    def registrar(
        self,
        dni,
        nombre,
        apellido,
        telefono,
        email,
        password,
        confirmar_password,
        especialidad
    ):
        """
        Registra un nuevo instructor.

        Retorna:
            (True, mensaje) si el registro se completa.
            (False, mensaje) si existe un error.
        """

        # 1. NORMALIZAR LOS DATOS.

        dni = str(dni).strip() if dni is not None else ""

        nombre = nombre.strip() if nombre else ""
        apellido = apellido.strip() if apellido else ""
        telefono = telefono.strip() if telefono else ""
        email = email.strip().lower() if email else ""

        # La especialidad es opcional.
        especialidad = especialidad.strip() if especialidad else None

        # 2. VALIDAR LOS CAMPOS OBLIGATORIOS.

        if not all([
            dni,
            nombre,
            apellido,
            telefono,
            email,
            password
        ]):
            return False, "Todos los campos obligatorios deben completarse."

        # 3. VALIDAR EL DNI.

        if self._validar_dni(dni) is None:
            return False, "El DNI debe contener exactamente 8 dígitos."

        # 4. VALIDAR EL EMAIL.

        patron_email = r"^[\w.+-]+@[\w-]+(?:\.[\w-]+)+$"

        if not re.fullmatch(patron_email, email):
            return False, "El correo electrónico no tiene un formato válido."

        # 5. VALIDAR LA CONTRASEÑA.

        if len(password) < 8:
            return False, "La contraseña debe tener al menos 8 caracteres."

        if password != confirmar_password:
            return False, "Las contraseñas no coinciden."

        try:
            # 6. COMPROBAR QUE NO EXISTAN DATOS DUPLICADOS.

            if self.__usuario_repository.obtener_por_dni(dni) is not None:
                return False, "Ya existe un usuario registrado con ese DNI."

            if self.__usuario_repository.obtener_por_email(email) is not None:
                return False, "Ya existe un usuario registrado con ese correo."

            # 7. GENERAR EL HASH DE LA CONTRASEÑA.

            password_hash = generate_password_hash(password)

            # 8. CREAR LOS OBJETOS DEL MODELO.

            usuario = Usuario(
                dni=dni,
                nombre=nombre,
                apellido=apellido,
                telefono=telefono,
                email=email,
                password_hash=password_hash,
                rol="INSTRUCTOR",
                activo=True
            )

            instructor = Instructor(
                dni=dni,
                especialidad=especialidad,
                activo=True,
                fecha_alta=date.today()
            )

            # 9. REGISTRAR AMBOS REGISTROS.

            registrado = self.__instructor_repository.registrar(
                usuario,
                instructor
            )

            if not registrado:
                return False, "No se pudo completar el registro del instructor."

            return True, "El instructor fue registrado correctamente."

        except Exception as error:
            print(f"Error en InstructorService: {error}")

            return False, "Ocurrió un error al procesar el registro."

    # --------------------------------------------------
    # CONSULTAS
    # --------------------------------------------------

    def listar_con_datos_personales(self):
        """
        Obtiene todos los instructores con sus datos personales.

        Delega la consulta al repositorio.
        """

        try:
            return self.__instructor_repository.listar_con_datos_personales()

        except Exception as error:
            print(f"Error al listar instructores: {error}")
            return []

    def obtener_por_dni(self, dni):
        """
        Busca un instructor mediante su DNI.

        Retorna:
            Un objeto Instructor si existe.
            None si el DNI es inválido o no se encuentra.
        """

        # Validamos y normalizamos el DNI.
        dni = self._validar_dni(dni)

        if dni is None:
            return None

        try:
            return self.__instructor_repository.obtener_por_dni(dni)

        except Exception as error:
            print(f"Error al buscar el instructor: {error}")
            return None

    def obtener_detalle_con_datos_personales(self, dni):
        """
        Obtiene los datos completos de un instructor.

        Retorna un diccionario con información de las tablas
        usuarios e instructores, o None si no existe.
        """

        # Validamos y normalizamos el DNI.
        dni = self._validar_dni(dni)

        if dni is None:
            return None

        try:
            return self.__instructor_repository.obtener_detalle_con_datos_personales(
                dni
            )

        except Exception as error:
            print(f"Error al obtener el detalle del instructor: {error}")
            return None

    # --------------------------------------------------
    # ACTUALIZACIÓN DE ESTADO
    # --------------------------------------------------

    def actualizar_estado(self, dni, activo):
        """
        Activa o desactiva un instructor.

        El repositorio actualiza tanto la tabla instructores
        como la tabla usuarios dentro de una transacción.

        Retorna:
            (True, mensaje) si se actualizó correctamente.
            (False, mensaje) si existe un error.
        """

        # 1. VALIDAR EL DNI.

        dni = self._validar_dni(dni)

        if dni is None:
            return False, "El DNI debe contener exactamente 8 dígitos."

        # 2. VALIDAR EL ESTADO.

        if not isinstance(activo, bool):
            return False, "El estado debe ser verdadero o falso."

        try:
            # 3. COMPROBAR QUE EL INSTRUCTOR EXISTA.

            instructor = self.__instructor_repository.obtener_por_dni(dni)

            if instructor is None:
                return False, "No se encontró el instructor solicitado."

            # 4. ACTUALIZAR EL ESTADO.

            actualizado = self.__instructor_repository.actualizar_estado(
                dni,
                activo
            )

            if not actualizado:
                return False, "No se pudo actualizar el estado del instructor."

            if activo:
                return True, "El instructor fue activado correctamente."

            return True, "El instructor fue desactivado correctamente."

        except Exception as error:
            print(f"Error al actualizar el estado del instructor: {error}")

            return False, "Ocurrió un error al actualizar el estado."
