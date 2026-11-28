

import unittest
from unittest.mock import patch

from models.clase_membresia import Membresia
from services.membresia_service import MembresiaService


class TestMembresiaService(unittest.TestCase):

    def setUp(self):
        # Simulamos el repositorio para no conectarnos a MySQL.
        self.patcher_repositorio = patch(
            "services.membresia_service.MembresiaRepository"
        )

        # Iniciamos el mock del repositorio.
        self.mock_repositorio_clase = self.patcher_repositorio.start()

        # Obtenemos la instancia simulada.
        self.mock_repositorio = self.mock_repositorio_clase.return_value

        # Creamos el servicio después de iniciar el mock.
        self.servicio = MembresiaService()

        # DNI válido para reutilizar en las pruebas.
        self.dni_socio = "12345678"

    def tearDown(self):
        # Restauramos la clase original del repositorio.
        self.patcher_repositorio.stop()

    # --------------------------------------------------
    # LISTADO DE MEMBRESÍAS
    # --------------------------------------------------

    def test_listar_membresias_correctamente(self):
        # Preparamos una lista simulada de membresías.
        membresia = Membresia(
            dni_socio=self.dni_socio,
            nombre_plan="Plan mensual",
            registrado_por="87654321",
            importe_contratado=60000,
            duracion_contratada=1,
            unidad_duracion="MES",
            estado="VIGENTE"
        )

        self.mock_repositorio.listar_por_dni_socio.return_value = [
            membresia
        ]

        # Solicitamos las membresías al servicio.
        resultado = self.servicio.listar_por_dni_socio(
            self.dni_socio
        )

        # Comprobamos que se devuelva una lista.
        self.assertIsInstance(resultado, list)

        # Comprobamos que contenga objetos Membresia.
        self.assertIsInstance(resultado[0], Membresia)

        # Comprobamos que sea la misma lista recibida del repositorio.
        self.assertEqual(resultado, [membresia])

        # Comprobamos que se haya llamado al repositorio con el DNI.
        self.mock_repositorio.listar_por_dni_socio.assert_called_once_with(
            self.dni_socio
        )

    def test_devolver_lista_vacia_si_no_hay_membresias(self):
        # Simulamos que el socio todavía no tiene membresías.
        self.mock_repositorio.listar_por_dni_socio.return_value = []

        resultado = self.servicio.listar_por_dni_socio(
            self.dni_socio
        )

        # El servicio debe devolver una lista vacía.
        self.assertEqual(resultado, [])

    # --------------------------------------------------
    # VALIDACIONES DEL DNI
    # --------------------------------------------------

    def test_rechazar_dni_vacio(self):
        # No se puede consultar sin proporcionar un DNI.
        with self.assertRaises(ValueError):
            self.servicio.listar_por_dni_socio("")

        # El repositorio no debe recibir la consulta.
        self.mock_repositorio.listar_por_dni_socio.assert_not_called()

    def test_rechazar_dni_con_menos_de_ocho_digitos(self):
        # El DNI debe contener exactamente ocho dígitos.
        with self.assertRaises(ValueError):
            self.servicio.listar_por_dni_socio("12345")

        self.mock_repositorio.listar_por_dni_socio.assert_not_called()

    def test_rechazar_dni_que_contiene_letras(self):
        # El DNI no puede contener caracteres alfabéticos.
        with self.assertRaises(ValueError):
            self.servicio.listar_por_dni_socio("1234ABCD")

        self.mock_repositorio.listar_por_dni_socio.assert_not_called()

    def test_rechazar_dni_que_no_es_texto(self):
        # El DNI debe recibirse como una cadena de texto.
        with self.assertRaises(ValueError):
            self.servicio.listar_por_dni_socio(12345678)

        self.mock_repositorio.listar_por_dni_socio.assert_not_called()


if __name__ == "__main__":
    unittest.main()
