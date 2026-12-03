

import unittest
import mysql.connector

from datetime import date
from types import SimpleNamespace
from unittest.mock import patch, MagicMock

from models.clase_instructor import Instructor
from repositories.instructor_repository import InstructorRepository


class TestInstructorRepository(unittest.TestCase):
    """
    Comprueba las operaciones de acceso a datos del repositorio
    de instructores.

    Simulamos las conexiones y los cursores de MySQL para
    realizar las pruebas sin modificar la base de datos real.
    """

    def setUp(self):
        # Simulamos la función encargada de obtener una conexión.
        self.parche_conexion = patch(
            "repositories.instructor_repository.obtener_conexion"
        )

        self.obtener_conexion_mock = self.parche_conexion.start()

        # Creamos una conexión simulada.
        self.conexion = MagicMock()

        # Creamos un cursor simulado.
        self.cursor = MagicMock()

        # Configuramos la conexión para que devuelva nuestro cursor.
        self.conexion.cursor.return_value = self.cursor

        # Configuramos la conexión simulada.
        self.obtener_conexion_mock.return_value = self.conexion

        # Creamos el repositorio que vamos a probar.
        self.repositorio = InstructorRepository()

        # Creamos un instructor válido.
        self.instructor = Instructor(
            dni="12345678",
            especialidad="Musculación",
            activo=True,
            fecha_alta=date.today()
        )

        # Creamos un usuario simulado para probar el registro.
        self.usuario = SimpleNamespace(
            dni="12345678",
            nombre="Juan",
            apellido="Pérez",
            telefono="1123456789",
            email="juan@gmail.com",
            password_hash="hash_de_prueba"
        )

    def tearDown(self):
        # Restauramos la función original de conexión.
        self.parche_conexion.stop()

    # --------------------------------------------------
    # CONSULTAS
    # --------------------------------------------------

    def test_obtener_por_dni(self):
        # Simulamos el registro devuelto por MySQL.
        self.cursor.fetchone.return_value = {
            "dni": "12345678",
            "especialidad": "Musculación",
            "activo": 1,
            "fecha_alta": date.today()
        }

        resultado = self.repositorio.obtener_por_dni("12345678")

        # Comprobamos que se haya creado un objeto Instructor.
        self.assertIsInstance(resultado, Instructor)
        self.assertEqual(resultado.dni, "12345678")
        self.assertEqual(resultado.especialidad, "Musculación")
        self.assertTrue(resultado.activo)

        # Comprobamos que se haya ejecutado la consulta.
        self.cursor.execute.assert_called_once()

        # Comprobamos que se hayan cerrado los recursos.
        self.cursor.close.assert_called_once()
        self.conexion.close.assert_called_once()

    def test_obtener_por_dni_inexistente(self):
        # Simulamos que MySQL no encuentra el instructor.
        self.cursor.fetchone.return_value = None

        resultado = self.repositorio.obtener_por_dni("12345678")

        self.assertIsNone(resultado)

        self.cursor.close.assert_called_once()
        self.conexion.close.assert_called_once()

    def test_error_al_obtener_por_dni(self):
        # Simulamos un error de MySQL.
        self.cursor.execute.side_effect = mysql.connector.Error(
            "Error de consulta"
        )

        resultado = self.repositorio.obtener_por_dni("12345678")

        self.assertIsNone(resultado)

        # Incluso ante un error, deben cerrarse los recursos.
        self.cursor.close.assert_called_once()
        self.conexion.close.assert_called_once()

    def test_listar_con_datos_personales(self):
        # Simulamos una lista de instructores devuelta por MySQL.
        instructores = [
            {
                "dni": "12345678",
                "nombre": "Juan",
                "apellido": "Pérez",
                "telefono": "1123456789",
                "email": "juan@gmail.com",
                "especialidad": "Musculación",
                "fecha_alta": date.today(),
                "activo": 1
            },
            {
                "dni": "87654321",
                "nombre": "Pedro",
                "apellido": "Gómez",
                "telefono": "1198765432",
                "email": "pedro@gmail.com",
                "especialidad": "Preparación física",
                "fecha_alta": date.today(),
                "activo": 1
            }
        ]

        self.cursor.fetchall.return_value = instructores

        resultado = self.repositorio.listar_con_datos_personales()

        self.assertEqual(resultado, instructores)
        self.assertEqual(len(resultado), 2)

        self.cursor.execute.assert_called_once()
        self.cursor.close.assert_called_once()
        self.conexion.close.assert_called_once()

    def test_error_al_listar_instructores(self):
        # Simulamos un error durante la consulta.
        self.cursor.execute.side_effect = mysql.connector.Error(
            "Error al listar"
        )

        resultado = self.repositorio.listar_con_datos_personales()

        # Ante un error, el repositorio devuelve una lista vacía.
        self.assertEqual(resultado, [])

        self.cursor.close.assert_called_once()
        self.conexion.close.assert_called_once()

    def test_obtener_detalle_con_datos_personales(self):
        # Simulamos el detalle devuelto por MySQL.
        detalle = {
            "dni": "12345678",
            "nombre": "Juan",
            "apellido": "Pérez",
            "telefono": "1123456789",
            "email": "juan@gmail.com",
            "especialidad": "Musculación",
            "fecha_alta": date.today(),
            "activo": 1
        }

        self.cursor.fetchone.return_value = detalle

        resultado = (
            self.repositorio.obtener_detalle_con_datos_personales(
                "12345678"
            )
        )

        self.assertEqual(resultado, detalle)
        self.assertEqual(resultado["dni"], "12345678")

        self.cursor.execute.assert_called_once()
        self.cursor.close.assert_called_once()
        self.conexion.close.assert_called_once()

    def test_obtener_detalle_instructor_inexistente(self):
        # Simulamos que no existe un instructor con ese DNI.
        self.cursor.fetchone.return_value = None

        resultado = (
            self.repositorio.obtener_detalle_con_datos_personales(
                "12345678"
            )
        )

        self.assertIsNone(resultado)

        self.cursor.close.assert_called_once()
        self.conexion.close.assert_called_once()

    # --------------------------------------------------
    # REGISTRO
    # --------------------------------------------------

    def test_registrar_instructor(self):
        # Simulamos que ambas inserciones se realizan correctamente.
        resultado = self.repositorio.registrar(
            self.usuario,
            self.instructor
        )

        self.assertTrue(resultado)

        # Deben ejecutarse dos consultas:
        # una para usuarios y otra para instructores.
        self.assertEqual(self.cursor.execute.call_count, 2)

        # La transacción debe confirmarse.
        self.conexion.commit.assert_called_once()

        # No debe ejecutarse rollback.
        self.conexion.rollback.assert_not_called()

        self.cursor.close.assert_called_once()
        self.conexion.close.assert_called_once()

    def test_error_al_registrar_instructor(self):
        # Simulamos un error de MySQL durante la primera inserción.
        self.cursor.execute.side_effect = mysql.connector.Error(
            "Error al insertar"
        )

        resultado = self.repositorio.registrar(
            self.usuario,
            self.instructor
        )

        self.assertFalse(resultado)

        # Si falla el registro, se debe revertir la transacción.
        self.conexion.rollback.assert_called_once()

        # No debe confirmarse la transacción.
        self.conexion.commit.assert_not_called()

        self.cursor.close.assert_called_once()
        self.conexion.close.assert_called_once()

    # --------------------------------------------------
    # ACTUALIZACIÓN DEL ESTADO
    # --------------------------------------------------

    def test_desactivar_instructor(self):
        # Simulamos que el instructor existe.
        self.cursor.fetchone.return_value = {
            "dni": "12345678"
        }

        resultado = self.repositorio.actualizar_estado(
            "12345678",
            False
        )

        self.assertTrue(resultado)

        # Deben ejecutarse tres consultas:
        # 1. Comprobar la existencia del instructor.
        # 2. Actualizar usuarios.
        # 3. Actualizar instructores.
        self.assertEqual(self.cursor.execute.call_count, 3)

        # Comprobamos que la transacción se haya confirmado.
        self.conexion.commit.assert_called_once()

        self.conexion.rollback.assert_not_called()

        self.cursor.close.assert_called_once()
        self.conexion.close.assert_called_once()

    def test_reactivar_instructor(self):
        # Simulamos que el instructor existe.
        self.cursor.fetchone.return_value = {
            "dni": "12345678"
        }

        resultado = self.repositorio.actualizar_estado(
            "12345678",
            True
        )

        self.assertTrue(resultado)

        self.assertEqual(self.cursor.execute.call_count, 3)

        self.conexion.commit.assert_called_once()
        self.conexion.rollback.assert_not_called()

    def test_actualizar_estado_instructor_inexistente(self):
        # Simulamos que no existe el instructor.
        self.cursor.fetchone.return_value = None

        resultado = self.repositorio.actualizar_estado(
            "12345678",
            False
        )

        self.assertFalse(resultado)

        # La transacción debe revertirse.
        self.conexion.rollback.assert_called_once()

        # No deben ejecutarse las consultas de actualización.
        self.assertEqual(self.cursor.execute.call_count, 1)

        self.conexion.commit.assert_not_called()

        self.cursor.close.assert_called_once()
        self.conexion.close.assert_called_once()

    def test_error_al_actualizar_estado(self):
        # Simulamos un error de MySQL.
        self.cursor.execute.side_effect = mysql.connector.Error(
            "Error al actualizar"
        )

        resultado = self.repositorio.actualizar_estado(
            "12345678",
            False
        )

        self.assertFalse(resultado)

        # Ante un error, se debe revertir la transacción.
        self.conexion.rollback.assert_called_once()

        self.conexion.commit.assert_not_called()

        self.cursor.close.assert_called_once()
        self.conexion.close.assert_called_once()

    # --------------------------------------------------
    # CONEXIÓN
    # --------------------------------------------------

    def test_obtener_por_dni_sin_conexion(self):
        # Simulamos que no se pudo establecer la conexión.
        self.obtener_conexion_mock.return_value = None

        resultado = self.repositorio.obtener_por_dni("12345678")

        self.assertIsNone(resultado)

        # No debe intentar crear un cursor.
        self.conexion.cursor.assert_not_called()

    def test_listar_sin_conexion(self):
        # Simulamos que no se pudo establecer la conexión.
        self.obtener_conexion_mock.return_value = None

        resultado = self.repositorio.listar_con_datos_personales()

        self.assertEqual(resultado, [])

        self.conexion.cursor.assert_not_called()

    def test_registrar_sin_conexion(self):
        # Simulamos que no se pudo establecer la conexión.
        self.obtener_conexion_mock.return_value = None

        resultado = self.repositorio.registrar(
            self.usuario,
            self.instructor
        )

        self.assertFalse(resultado)

        self.conexion.cursor.assert_not_called()

    def test_actualizar_estado_sin_conexion(self):
        # Simulamos que no se pudo establecer la conexión.
        self.obtener_conexion_mock.return_value = None

        resultado = self.repositorio.actualizar_estado(
            "12345678",
            False
        )

        self.assertFalse(resultado)

        self.conexion.cursor.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
