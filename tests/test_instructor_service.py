

import unittest
from datetime import date
from unittest.mock import patch

from models.clase_instructor import Instructor
from services.instructor_service import InstructorService


class TestInstructorService(unittest.TestCase):
    """
    Comprueba las reglas de negocio del servicio de instructores.

    Simulamos las respuestas de los repositorios para probar
    el comportamiento del servicio sin acceder a MySQL.
    """

    def setUp(self):
        # Simulamos los repositorios antes de crear el servicio.
        self.parche_usuario = patch(
            "services.instructor_service.UsuarioRepository"
        )

        self.parche_instructor = patch(
            "services.instructor_service.InstructorRepository"
        )

        self.repositorio_usuario_mock = self.parche_usuario.start()
        self.repositorio_instructor_mock = self.parche_instructor.start()

        # Creamos el servicio y obtenemos los repositorios simulados.
        self.servicio = InstructorService()

        self.repositorio_usuario = (
            self.repositorio_usuario_mock.return_value
        )

        self.repositorio_instructor = (
            self.repositorio_instructor_mock.return_value
        )

        # Creamos un instructor válido para las pruebas.
        self.instructor = Instructor(
            dni="12345678",
            especialidad="Musculación",
            activo=True,
            fecha_alta=date.today()
        )

        # Datos válidos para probar el registro.
        self.datos_registro = {
            "dni": "12345678",
            "nombre": "Juan",
            "apellido": "Pérez",
            "telefono": "1123456789",
            "email": "juan@gmail.com",
            "password": "Clave123",
            "confirmar_password": "Clave123",
            "especialidad": "Musculación"
        }

    def tearDown(self):
        # Restauramos las clases originales de los repositorios.
        self.parche_usuario.stop()
        self.parche_instructor.stop()

    # --------------------------------------------------
    # REGISTRO
    # --------------------------------------------------

    def test_registrar_instructor(self):
        # Simulamos que el DNI y el email están disponibles.
        self.repositorio_usuario.obtener_por_dni.return_value = None
        self.repositorio_usuario.obtener_por_email.return_value = None

        # Simulamos que el registro se realiza correctamente.
        self.repositorio_instructor.registrar.return_value = True

        resultado = self.servicio.registrar(**self.datos_registro)

        self.assertTrue(resultado[0])
        self.assertEqual(
            resultado[1],
            "El instructor fue registrado correctamente."
        )

        # Comprobamos que se hayan consultado los datos duplicados.
        self.repositorio_usuario.obtener_por_dni.assert_called_once_with(
            "12345678"
        )

        self.repositorio_usuario.obtener_por_email.assert_called_once_with(
            "juan@gmail.com"
        )

        # Comprobamos que se haya solicitado el registro.
        self.repositorio_instructor.registrar.assert_called_once()

        # Recuperamos los objetos enviados al repositorio.
        usuario, instructor = (
            self.repositorio_instructor.registrar.call_args.args
        )

        self.assertEqual(usuario.dni, "12345678")
        self.assertEqual(usuario.rol, "INSTRUCTOR")
        self.assertTrue(usuario.activo)

        self.assertEqual(instructor.dni, "12345678")
        self.assertEqual(instructor.especialidad, "Musculación")
        self.assertTrue(instructor.activo)

        # La contraseña almacenada debe ser un hash.
        self.assertNotEqual(
            usuario.password_hash,
            self.datos_registro["password"]
        )

    def test_registrar_instructor_dni_duplicado(self):
        # Simulamos que el DNI ya está registrado.
        self.repositorio_usuario.obtener_por_dni.return_value = object()

        resultado = self.servicio.registrar(**self.datos_registro)

        self.assertFalse(resultado[0])
        self.assertIn("DNI", resultado[1])

        # No debe continuar con la consulta del email ni el registro.
        self.repositorio_usuario.obtener_por_email.assert_not_called()
        self.repositorio_instructor.registrar.assert_not_called()

    def test_registrar_instructor_email_duplicado(self):
        # Simulamos que el DNI está disponible.
        self.repositorio_usuario.obtener_por_dni.return_value = None

        # Simulamos que el email ya está registrado.
        self.repositorio_usuario.obtener_por_email.return_value = object()

        resultado = self.servicio.registrar(**self.datos_registro)

        self.assertFalse(resultado[0])
        self.assertIn("correo", resultado[1])

        # No debe intentar registrar al instructor.
        self.repositorio_instructor.registrar.assert_not_called()

    def test_registrar_instructor_dni_invalido(self):
        # Modificamos el DNI para que tenga un formato incorrecto.
        datos = self.datos_registro.copy()
        datos["dni"] = "1234"

        resultado = self.servicio.registrar(**datos)

        self.assertFalse(resultado[0])
        self.assertIn("DNI", resultado[1])

        # No debe consultar los repositorios.
        self.repositorio_usuario.obtener_por_dni.assert_not_called()
        self.repositorio_instructor.registrar.assert_not_called()

    def test_registrar_instructor_email_invalido(self):
        # Modificamos el email para que tenga un formato incorrecto.
        datos = self.datos_registro.copy()
        datos["email"] = "correo-invalido"

        resultado = self.servicio.registrar(**datos)

        self.assertFalse(resultado[0])
        self.assertIn("correo", resultado[1])

        # No debe consultar los repositorios.
        self.repositorio_usuario.obtener_por_dni.assert_not_called()
        self.repositorio_instructor.registrar.assert_not_called()

    def test_registrar_instructor_password_corta(self):
        # Utilizamos una contraseña de menos de 8 caracteres.
        datos = self.datos_registro.copy()
        datos["password"] = "12345"
        datos["confirmar_password"] = "12345"

        resultado = self.servicio.registrar(**datos)

        self.assertFalse(resultado[0])
        self.assertIn("8 caracteres", resultado[1])

        self.repositorio_instructor.registrar.assert_not_called()

    def test_registrar_instructor_password_no_coincide(self):
        # Simulamos que las contraseñas son diferentes.
        datos = self.datos_registro.copy()
        datos["confirmar_password"] = "OtraClave123"

        resultado = self.servicio.registrar(**datos)

        self.assertFalse(resultado[0])
        self.assertIn("no coinciden", resultado[1])

        self.repositorio_instructor.registrar.assert_not_called()

    def test_registrar_instructor_campos_obligatorios_vacios(self):
        # Dejamos vacío el nombre.
        datos = self.datos_registro.copy()
        datos["nombre"] = ""

        resultado = self.servicio.registrar(**datos)

        self.assertFalse(resultado[0])
        self.assertIn("obligatorios", resultado[1])

        self.repositorio_instructor.registrar.assert_not_called()

    def test_registrar_instructor_sin_especialidad(self):
        # La especialidad es opcional.
        datos = self.datos_registro.copy()
        datos["especialidad"] = ""

        self.repositorio_usuario.obtener_por_dni.return_value = None
        self.repositorio_usuario.obtener_por_email.return_value = None
        self.repositorio_instructor.registrar.return_value = True

        resultado = self.servicio.registrar(**datos)

        self.assertTrue(resultado[0])

        # Comprobamos que la especialidad se haya convertido en None.
        _, instructor = (
            self.repositorio_instructor.registrar.call_args.args
        )

        self.assertIsNone(instructor.especialidad)

    def test_error_al_registrar_instructor(self):
        # Simulamos que los datos no están duplicados.
        self.repositorio_usuario.obtener_por_dni.return_value = None
        self.repositorio_usuario.obtener_por_email.return_value = None

        # Simulamos que el repositorio no logra registrar.
        self.repositorio_instructor.registrar.return_value = False

        resultado = self.servicio.registrar(**self.datos_registro)

        self.assertFalse(resultado[0])
        self.assertIn("No se pudo", resultado[1])

    # --------------------------------------------------
    # CONSULTAS
    # --------------------------------------------------

    def test_listar_con_datos_personales(self):
        # Simulamos una lista con un instructor.
        lista = [{"dni": "12345678", "nombre": "Juan"}]

        self.repositorio_instructor.listar_con_datos_personales.return_value = lista

        resultado = self.servicio.listar_con_datos_personales()

        self.assertEqual(resultado, lista)

        self.repositorio_instructor.listar_con_datos_personales.assert_called_once()

    def test_error_al_listar_instructores(self):
        # Simulamos un error del repositorio.
        self.repositorio_instructor.listar_con_datos_personales.side_effect = Exception(
            "Error de consulta"
        )

        resultado = self.servicio.listar_con_datos_personales()

        self.assertEqual(resultado, [])

    def test_obtener_por_dni(self):
        # Simulamos que el repositorio encuentra al instructor.
        self.repositorio_instructor.obtener_por_dni.return_value = self.instructor

        resultado = self.servicio.obtener_por_dni("12345678")

        self.assertIsInstance(resultado, Instructor)
        self.assertEqual(resultado.dni, "12345678")

        self.repositorio_instructor.obtener_por_dni.assert_called_once_with(
            "12345678"
        )

    def test_obtener_por_dni_invalido(self):
        # Un DNI incorrecto debe ser rechazado.
        resultado = self.servicio.obtener_por_dni("1234")

        self.assertIsNone(resultado)

        # No debe consultar el repositorio.
        self.repositorio_instructor.obtener_por_dni.assert_not_called()

    def test_obtener_por_dni_inexistente(self):
        # Simulamos que el repositorio no encuentra al instructor.
        self.repositorio_instructor.obtener_por_dni.return_value = None

        resultado = self.servicio.obtener_por_dni("12345678")

        self.assertIsNone(resultado)

    def test_obtener_detalle_con_datos_personales(self):
        # Simulamos los datos completos del instructor.
        detalle = {
            "dni": "12345678",
            "nombre": "Juan",
            "apellido": "Pérez",
            "especialidad": "Musculación"
        }

        self.repositorio_instructor.obtener_detalle_con_datos_personales.return_value = detalle

        resultado = self.servicio.obtener_detalle_con_datos_personales(
            "12345678"
        )

        self.assertEqual(resultado, detalle)

        self.repositorio_instructor.obtener_detalle_con_datos_personales.assert_called_once_with(
            "12345678"
        )

    def test_obtener_detalle_dni_invalido(self):
        # No se permite consultar con un DNI incorrecto.
        resultado = self.servicio.obtener_detalle_con_datos_personales("1234")

        self.assertIsNone(resultado)

        self.repositorio_instructor.obtener_detalle_con_datos_personales.assert_not_called()

    def test_obtener_detalle_instructor_inexistente(self):
        # Simulamos que el instructor no existe.
        self.repositorio_instructor.obtener_detalle_con_datos_personales.return_value = None

        resultado = self.servicio.obtener_detalle_con_datos_personales(
            "12345678"
        )

        self.assertIsNone(resultado)

    # --------------------------------------------------
    # ACTUALIZACIÓN DEL ESTADO
    # --------------------------------------------------

    def test_desactivar_instructor(self):
        # Simulamos que el instructor existe.
        self.repositorio_instructor.obtener_por_dni.return_value = self.instructor

        # Simulamos que la actualización se realiza correctamente.
        self.repositorio_instructor.actualizar_estado.return_value = True

        resultado = self.servicio.actualizar_estado("12345678", False)

        self.assertTrue(resultado[0])
        self.assertIn("desactivado", resultado[1])

        self.repositorio_instructor.actualizar_estado.assert_called_once_with(
            "12345678",
            False
        )

    def test_reactivar_instructor(self):
        # Simulamos que el instructor existe.
        self.repositorio_instructor.obtener_por_dni.return_value = self.instructor

        # Simulamos que la actualización se realiza correctamente.
        self.repositorio_instructor.actualizar_estado.return_value = True

        resultado = self.servicio.actualizar_estado("12345678", True)

        self.assertTrue(resultado[0])
        self.assertIn("activado", resultado[1])

        self.repositorio_instructor.actualizar_estado.assert_called_once_with(
            "12345678",
            True
        )

    def test_actualizar_estado_dni_invalido(self):
        # Un DNI incorrecto no debe llegar al repositorio.
        resultado = self.servicio.actualizar_estado("1234", False)

        self.assertFalse(resultado[0])
        self.assertIn("DNI", resultado[1])

        self.repositorio_instructor.obtener_por_dni.assert_not_called()
        self.repositorio_instructor.actualizar_estado.assert_not_called()

    def test_actualizar_estado_invalido(self):
        # El estado debe ser un booleano.
        resultado = self.servicio.actualizar_estado(
            "12345678",
            "inactivo"
        )

        self.assertFalse(resultado[0])
        self.assertIn("verdadero o falso", resultado[1])

        self.repositorio_instructor.obtener_por_dni.assert_not_called()
        self.repositorio_instructor.actualizar_estado.assert_not_called()

    def test_actualizar_estado_instructor_inexistente(self):
        # Simulamos que el instructor no existe.
        self.repositorio_instructor.obtener_por_dni.return_value = None

        resultado = self.servicio.actualizar_estado("12345678", False)

        self.assertFalse(resultado[0])
        self.assertIn("No se encontró", resultado[1])

        self.repositorio_instructor.actualizar_estado.assert_not_called()

    def test_error_al_actualizar_estado(self):
        # Simulamos que el instructor existe.
        self.repositorio_instructor.obtener_por_dni.return_value = self.instructor

        # Simulamos que el repositorio no logra actualizar.
        self.repositorio_instructor.actualizar_estado.return_value = False

        resultado = self.servicio.actualizar_estado("12345678", False)

        self.assertFalse(resultado[0])
        self.assertIn("No se pudo", resultado[1])


if __name__ == "__main__":
    unittest.main(verbosity=2)
