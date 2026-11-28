

import unittest
from datetime import date
from unittest.mock import patch

from werkzeug.security import check_password_hash

from services.registro_socio_service import RegistroSocioService


class TestRegistroSocioService(unittest.TestCase):

    def setUp(self):
        # Simulamos ambos repositorios para no depender de MySQL.
        self.patcher_usuario = patch(
            "services.registro_socio_service.UsuarioRepository"
        )

        self.patcher_registro = patch(
            "services.registro_socio_service.RegistroSocioRepository"
        )

        self.mock_usuario_clase = self.patcher_usuario.start()
        self.mock_registro_clase = self.patcher_registro.start()

        # Obtenemos los objetos simulados.
        self.mock_usuario = self.mock_usuario_clase.return_value
        self.mock_registro = self.mock_registro_clase.return_value

        # Por defecto, no existen usuarios con esos datos.
        self.mock_usuario.obtener_por_dni.return_value = None
        self.mock_usuario.obtener_por_email.return_value = None

        # Por defecto, el registro se realiza correctamente.
        self.mock_registro.registrar.return_value = True

        self.servicio = RegistroSocioService()

        # Datos válidos para reutilizar en las pruebas.
        self.datos = {
            "dni": "12345678",
            "nombre": "Juan",
            "apellido": "Perez",
            "telefono": "1123456789",
            "email": "juan@gmail.com",
            "password": "Clave1234",
            "confirmar_password": "Clave1234"
        }

    def tearDown(self):
        # Restauramos las clases originales después de cada prueba.
        self.patcher_usuario.stop()
        self.patcher_registro.stop()

    def test_registrar_socio_correctamente(self):
        # Comprobamos que se registre correctamente.
        resultado, mensaje = self.servicio.registrar(**self.datos)

        self.assertTrue(resultado)
        self.assertEqual(
            mensaje,
            "La solicitud de registro fue recibida correctamente."
        )

        self.mock_registro.registrar.assert_called_once()

    def test_rechazar_campos_obligatorios_vacios(self):
        # El nombre vacío debe impedir el registro.
        self.datos["nombre"] = ""

        resultado, mensaje = self.servicio.registrar(**self.datos)

        self.assertFalse(resultado)
        self.assertEqual(
            mensaje,
            "Todos los campos son obligatorios."
        )

        self.mock_registro.registrar.assert_not_called()

    def test_rechazar_dni_invalido(self):
        # El DNI debe contener exactamente ocho dígitos.
        self.datos["dni"] = "12345"

        resultado, mensaje = self.servicio.registrar(**self.datos)

        self.assertFalse(resultado)
        self.assertEqual(
            mensaje,
            "El DNI debe contener exactamente 8 dígitos."
        )

        self.mock_usuario.obtener_por_dni.assert_not_called()

    def test_rechazar_email_invalido(self):
        # El correo debe tener un formato válido.
        self.datos["email"] = "correo_incorrecto"

        resultado, mensaje = self.servicio.registrar(**self.datos)

        self.assertFalse(resultado)
        self.assertEqual(
            mensaje,
            "El correo electrónico no tiene un formato válido."
        )

        self.mock_registro.registrar.assert_not_called()

    def test_rechazar_password_corta(self):
        # La contraseña debe tener al menos ocho caracteres.
        self.datos["password"] = "12345"
        self.datos["confirmar_password"] = "12345"

        resultado, mensaje = self.servicio.registrar(**self.datos)

        self.assertFalse(resultado)
        self.assertEqual(
            mensaje,
            "La contraseña debe tener al menos 8 caracteres."
        )

        self.mock_registro.registrar.assert_not_called()

    def test_rechazar_passwords_diferentes(self):
        # Las contraseñas deben coincidir.
        self.datos["confirmar_password"] = "OtraClave123"

        resultado, mensaje = self.servicio.registrar(**self.datos)

        self.assertFalse(resultado)
        self.assertEqual(
            mensaje,
            "Las contraseñas no coinciden."
        )

        self.mock_registro.registrar.assert_not_called()

    def test_rechazar_dni_duplicado(self):
        # Simulamos que ya existe un usuario con ese DNI.
        self.mock_usuario.obtener_por_dni.return_value = object()

        resultado, mensaje = self.servicio.registrar(**self.datos)

        self.assertFalse(resultado)
        self.assertEqual(
            mensaje,
            "Ya existe un usuario registrado con ese DNI."
        )

        # No es necesario consultar el email si el DNI ya existe.
        self.mock_usuario.obtener_por_email.assert_not_called()
        self.mock_registro.registrar.assert_not_called()

    def test_rechazar_email_duplicado(self):
        # El DNI está libre, pero el correo ya está registrado.
        self.mock_usuario.obtener_por_email.return_value = object()

        resultado, mensaje = self.servicio.registrar(**self.datos)

        self.assertFalse(resultado)
        self.assertEqual(
            mensaje,
            "Ya existe un usuario registrado con ese correo."
        )

        self.mock_registro.registrar.assert_not_called()

    def test_generar_hash_correctamente(self):
        # Registramos un socio con datos válidos.
        self.servicio.registrar(**self.datos)

        # Recuperamos los objetos enviados al repositorio.
        usuario, socio = self.mock_registro.registrar.call_args.args

        # Verificamos que la contraseña esté almacenada como hash.
        self.assertNotEqual(usuario.password_hash, self.datos["password"])

        self.assertTrue(
            check_password_hash(
                usuario.password_hash,
                self.datos["password"]
            )
        )

    def test_asignar_rol_socio(self):
        # Comprobamos que el usuario reciba el rol SOCIO.
        self.servicio.registrar(**self.datos)

        usuario, socio = self.mock_registro.registrar.call_args.args

        self.assertEqual(usuario.rol, "SOCIO")

    def test_crear_usuario_y_socio_inactivos(self):
        # Ambos registros deben comenzar desactivados.
        self.servicio.registrar(**self.datos)

        usuario, socio = self.mock_registro.registrar.call_args.args

        self.assertFalse(usuario.activo)
        self.assertFalse(socio.activo)

    def test_asignar_fecha_actual_al_socio(self):
        # La fecha de alta debe ser la fecha actual.
        self.servicio.registrar(**self.datos)

        usuario, socio = self.mock_registro.registrar.call_args.args

        self.assertEqual(socio.fecha_alta, date.today())

    def test_error_al_registrar_en_repositorio(self):
        # Simulamos que el repositorio no pudo completar el registro.
        self.mock_registro.registrar.return_value = False

        resultado, mensaje = self.servicio.registrar(**self.datos)

        self.assertFalse(resultado)
        self.assertEqual(
            mensaje,
            "No se pudo completar el registro."
        )

    def test_error_al_consultar_repositorio(self):
        # Simulamos un error durante la consulta del DNI.
        self.mock_usuario.obtener_por_dni.side_effect = Exception(
            "Error de conexión"
        )

        resultado, mensaje = self.servicio.registrar(**self.datos)

        self.assertFalse(resultado)
        self.assertEqual(
            mensaje,
            "Ocurrió un error al procesar el registro."
        )

        self.mock_registro.registrar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
