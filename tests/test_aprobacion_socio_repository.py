

import unittest
from datetime import date
from unittest.mock import patch, Mock

from models.clase_membresia import Membresia
from models.clase_pago import Pago
from repositories.aprobacion_socio_repository import AprobacionSocioRepository


class TestAprobacionSocioRepository(unittest.TestCase):

    def setUp(self):
        # Simulamos la conexión para no depender de MySQL.
        self.patcher_conexion = patch(
            "repositories.aprobacion_socio_repository.obtener_conexion"
        )

        # Simulamos los repositorios que participan en la transacción.
        self.patcher_membresia = patch(
            "repositories.aprobacion_socio_repository.MembresiaRepository"
        )

        self.patcher_pago = patch(
            "repositories.aprobacion_socio_repository.PagoRepository"
        )

        # Iniciamos los mocks.
        self.mock_obtener_conexion = self.patcher_conexion.start()
        self.mock_membresia_clase = self.patcher_membresia.start()
        self.mock_pago_clase = self.patcher_pago.start()

        # Obtenemos los repositorios simulados.
        self.mock_membresia = self.mock_membresia_clase.return_value
        self.mock_pago = self.mock_pago_clase.return_value

        # Creamos una conexión y un cursor simulados.
        self.conexion = Mock()
        self.cursor = Mock()

        self.mock_obtener_conexion.return_value = self.conexion
        self.conexion.cursor.return_value = self.cursor

        # Simulamos que la solicitud pendiente existe.
        self.cursor.fetchone.return_value = {
            "dni": "12345678"
        }

        # Simulamos que las actualizaciones afectan una fila.
        self.cursor.rowcount = 1

        # Por defecto, ambos registros se realizan correctamente.
        self.mock_membresia.registrar.return_value = 10
        self.mock_pago.registrar.return_value = 20

        # Creamos un servicio de notificaciones simulado.
        self.mock_notificacion = Mock()

        self.mock_notificacion.generar_por_membresia.return_value = [
            object()
        ]

        self.mock_notificacion.registrar_notificaciones.return_value = True

        # Creamos el repositorio después de iniciar los mocks.
        self.repositorio = AprobacionSocioRepository()

        # Preparamos una membresía válida.
        self.membresia = Membresia(
            dni_socio="12345678",
            nombre_plan="Plan mensual",
            registrado_por="87654321",
            fecha_inicio=date(2026, 11, 25),
            fecha_vencimiento=date(2026, 12, 24),
            importe_contratado=60000,
            duracion_contratada=1,
            unidad_duracion="MES",
            estado="VIGENTE"
        )

        # Datos utilizados durante las pruebas.
        self.dni_administrador = "87654321"
        self.medio_pago = "EFECTIVO"

    def tearDown(self):
        # Restauramos las clases y funciones originales.
        self.patcher_conexion.stop()
        self.patcher_membresia.stop()
        self.patcher_pago.stop()

    # --------------------------------------------------
    # MÉTODO AUXILIAR
    # --------------------------------------------------

    def _aprobar(self):
        """
        Ejecuta la aprobación con los datos válidos
        preparados en setUp().
        """

        return self.repositorio.aprobar(
            membresia=self.membresia,
            dni_administrador=self.dni_administrador,
            medio_pago=self.medio_pago,
            notificacion_service=self.mock_notificacion
        )

    def _comprobar_rollback(self):
        """
        Comprueba que una operación fallida revierta
        la transacción y libere los recursos.
        """

        self.conexion.rollback.assert_called_once()
        self.conexion.commit.assert_not_called()

        self.cursor.close.assert_called_once()
        self.conexion.close.assert_called_once()

    # --------------------------------------------------
    # VALIDACIONES INICIALES
    # --------------------------------------------------

    def test_rechazar_membresia_invalida(self):
        # No se permite aprobar sin un objeto Membresia válido.
        resultado = self.repositorio.aprobar(
            membresia=None,
            dni_administrador=self.dni_administrador,
            medio_pago=self.medio_pago,
            notificacion_service=self.mock_notificacion
        )

        self.assertFalse(resultado)
        self.mock_obtener_conexion.assert_not_called()

    def test_rechazar_membresia_no_vigente(self):
        # La membresía debe estar preparada como VIGENTE.
        self.membresia.estado = "VENCIDA"

        resultado = self._aprobar()

        self.assertFalse(resultado)
        self.mock_obtener_conexion.assert_not_called()

    def test_rechazar_dni_administrador_invalido(self):
        # El DNI del administrador debe tener ocho dígitos.
        resultado = self.repositorio.aprobar(
            membresia=self.membresia,
            dni_administrador="123",
            medio_pago=self.medio_pago,
            notificacion_service=self.mock_notificacion
        )

        self.assertFalse(resultado)
        self.mock_obtener_conexion.assert_not_called()

    def test_rechazar_administrador_diferente(self):
        # El administrador debe coincidir con el registrado
        # en la membresía.
        resultado = self.repositorio.aprobar(
            membresia=self.membresia,
            dni_administrador="11111111",
            medio_pago=self.medio_pago,
            notificacion_service=self.mock_notificacion
        )

        self.assertFalse(resultado)
        self.mock_obtener_conexion.assert_not_called()

    def test_rechazar_medio_pago_invalido(self):
        # Solo se aceptan EFECTIVO y TRANSFERENCIA.
        resultado = self.repositorio.aprobar(
            membresia=self.membresia,
            dni_administrador=self.dni_administrador,
            medio_pago="TARJETA",
            notificacion_service=self.mock_notificacion
        )

        self.assertFalse(resultado)
        self.mock_obtener_conexion.assert_not_called()

    def test_rechazar_servicio_notificaciones_invalido(self):
        # El servicio debe proporcionar los métodos necesarios.
        resultado = self.repositorio.aprobar(
            membresia=self.membresia,
            dni_administrador=self.dni_administrador,
            medio_pago=self.medio_pago,
            notificacion_service=None
        )

        self.assertFalse(resultado)
        self.mock_obtener_conexion.assert_not_called()

    # --------------------------------------------------
    # APROBACIÓN CORRECTA
    # --------------------------------------------------

    def test_aprobar_socio_correctamente(self):
        # Comprobamos que toda la operación se complete.
        resultado = self._aprobar()

        self.assertTrue(resultado)

        # Se debe utilizar una sola conexión.
        self.mock_obtener_conexion.assert_called_once()

        # Se debe iniciar una única transacción.
        self.conexion.start_transaction.assert_called_once()

        # Ambos repositorios deben utilizar la misma conexión.
        self.mock_membresia.registrar.assert_called_once_with(
            self.membresia,
            self.conexion
        )

        pago, conexion_pago = self.mock_pago.registrar.call_args.args

        self.assertIsInstance(pago, Pago)
        self.assertIs(conexion_pago, self.conexion)

        # El pago debe corresponder al importe de la membresía.
        self.assertEqual(pago.importe, 60000)

        # El pago debe utilizar el medio seleccionado.
        self.assertEqual(pago.medio_pago, "EFECTIVO")

        # Las notificaciones deben generarse y registrarse.
        self.mock_notificacion.generar_por_membresia.assert_called_once_with(
            self.membresia
        )

        self.mock_notificacion.registrar_notificaciones.assert_called_once()

        argumentos_notificaciones = (
            self.mock_notificacion.registrar_notificaciones.call_args
        )

        self.assertIs(
            argumentos_notificaciones.kwargs["conexion"],
            self.conexion
        )

        # Toda la operación debe confirmarse con un único commit.
        self.conexion.commit.assert_called_once()
        self.conexion.rollback.assert_not_called()

        # Se deben liberar los recursos.
        self.cursor.close.assert_called_once()
        self.conexion.close.assert_called_once()

    def test_asignar_id_membresia_generado(self):
        # El identificador devuelto por MySQL debe asignarse
        # al objeto Membresia.
        resultado = self._aprobar()

        self.assertTrue(resultado)
        self.assertEqual(self.membresia.id_membresia, 10)

    # --------------------------------------------------
    # ERRORES DURANTE LA TRANSACCIÓN
    # --------------------------------------------------

    def test_revertir_si_la_solicitud_no_existe(self):
        # Simulamos que no hay una solicitud pendiente.
        self.cursor.fetchone.return_value = None

        resultado = self._aprobar()

        self.assertFalse(resultado)
        self.mock_membresia.registrar.assert_not_called()
        self.mock_pago.registrar.assert_not_called()

        self._comprobar_rollback()

    def test_revertir_si_falla_el_registro_de_membresia(self):
        # Simulamos un error al guardar la membresía.
        self.mock_membresia.registrar.return_value = None

        resultado = self._aprobar()

        self.assertFalse(resultado)
        self.mock_pago.registrar.assert_not_called()

        self._comprobar_rollback()

    def test_revertir_si_falla_el_registro_del_pago(self):
        # La membresía se registra, pero el pago falla.
        self.mock_pago.registrar.return_value = None

        resultado = self._aprobar()

        self.assertFalse(resultado)

        self.mock_membresia.registrar.assert_called_once()
        self.mock_pago.registrar.assert_called_once()

        self._comprobar_rollback()

    def test_revertir_si_no_se_generan_notificaciones(self):
        # Simulamos que el servicio no genera notificaciones.
        self.mock_notificacion.generar_por_membresia.return_value = []

        resultado = self._aprobar()

        self.assertFalse(resultado)

        self.mock_notificacion.registrar_notificaciones.assert_not_called()

        self._comprobar_rollback()

    def test_revertir_si_falla_el_registro_de_notificaciones(self):
        # Las notificaciones se generan, pero no se pueden guardar.
        self.mock_notificacion.registrar_notificaciones.return_value = False

        resultado = self._aprobar()

        self.assertFalse(resultado)

        self._comprobar_rollback()

    def test_revertir_si_falla_la_activacion_del_usuario(self):
        # Simulamos que la actualización del usuario no afecta filas.
        self.cursor.rowcount = 0

        resultado = self._aprobar()

        self.assertFalse(resultado)

        self._comprobar_rollback()

    def test_revertir_si_falla_la_activacion_del_socio(self):
        # El usuario se activa correctamente, pero falla la
        # actualización del registro del socio.
        def simular_actualizacion(consulta, parametros=None):
            if "UPDATE usuarios" in consulta:
                self.cursor.rowcount = 1

            elif "UPDATE socios" in consulta:
                self.cursor.rowcount = 0

        self.cursor.execute.side_effect = simular_actualizacion

        resultado = self._aprobar()

        self.assertFalse(resultado)

        self._comprobar_rollback()

    def test_revertir_si_falla_el_commit(self):
        # Simulamos un error al confirmar la transacción.
        self.conexion.commit.side_effect = Exception(
            "Error al confirmar la transacción"
        )

        resultado = self._aprobar()

        self.assertFalse(resultado)

        # Si el commit falla, se intenta revertir la operación.
        self.conexion.rollback.assert_called_once()

        self.cursor.close.assert_called_once()
        self.conexion.close.assert_called_once()

    def test_devolver_false_si_no_hay_conexion(self):
        # Si no se obtiene una conexión, no puede comenzar
        # la transacción.
        self.mock_obtener_conexion.return_value = None

        resultado = self._aprobar()

        self.assertFalse(resultado)

        self.conexion.start_transaction.assert_not_called()

    # --------------------------------------------------
    # CIERRE DE RECURSOS
    # --------------------------------------------------

    def test_cerrar_conexion_aunque_falle_el_cierre_del_cursor(self):
        # Un error al cerrar el cursor no debe impedir
        # que se intente cerrar la conexión.
        self.cursor.close.side_effect = Exception(
            "Error al cerrar el cursor"
        )

        self._aprobar()

        self.conexion.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
