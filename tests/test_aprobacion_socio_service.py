
import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import patch

from models.clase_membresia import Membresia
from services.aprobacion_socio_service import AprobacionSocioService


class TestAprobacionSocioService(unittest.TestCase):

    def setUp(self):
        # Simulamos las dependencias para no conectarnos a MySQL.
        self.patcher_repositorio = patch(
            "services.aprobacion_socio_service.AprobacionSocioRepository"
        )

        self.patcher_plan = patch(
            "services.aprobacion_socio_service.PlanService"
        )

        self.patcher_notificacion = patch(
            "services.aprobacion_socio_service.NotificacionService"
        )

        # Iniciamos los mocks.
        self.mock_repositorio_clase = self.patcher_repositorio.start()
        self.mock_plan_clase = self.patcher_plan.start()
        self.mock_notificacion_clase = self.patcher_notificacion.start()

        # Obtenemos las instancias simuladas.
        self.mock_repositorio = self.mock_repositorio_clase.return_value
        self.mock_plan = self.mock_plan_clase.return_value
        self.mock_notificacion = self.mock_notificacion_clase.return_value

        # Simulamos un plan mensual válido.
        self.plan = SimpleNamespace(
            nombre="Plan mensual",
            precio=60000,
            duracion_valor=1,
            unidad_duracion="MES"
        )

        # Por defecto, existe un plan activo y es válido.
        self.mock_plan.listar_activos.return_value = [self.plan]
        self.mock_plan.validar_plan.return_value = True

        # Por defecto, el repositorio aprueba correctamente.
        self.mock_repositorio.aprobar.return_value = True

        # Creamos el servicio después de iniciar los mocks.
        self.servicio = AprobacionSocioService()

        # Datos válidos para reutilizar en las pruebas.
        self.dni_socio = "12345678"
        self.dni_administrador = "87654321"
        self.nombre_plan = "Plan mensual"
        self.medio_pago = "EFECTIVO"

    def tearDown(self):
        # Restauramos las clases originales.
        self.patcher_repositorio.stop()
        self.patcher_plan.stop()
        self.patcher_notificacion.stop()

    # --------------------------------------------------
    # VALIDACIONES
    # --------------------------------------------------

    def test_validar_dni_correctamente(self):
        # El DNI debe conservar sus ocho dígitos.
        resultado = self.servicio._validar_dni("12345678")

        self.assertEqual(resultado, "12345678")

    def test_rechazar_dni_con_formato_invalido(self):
        # El DNI debe contener exactamente ocho dígitos.
        with self.assertRaises(ValueError):
            self.servicio._validar_dni("12345")

    def test_rechazar_dni_que_no_es_texto(self):
        # El DNI debe recibirse como texto.
        with self.assertRaises(ValueError):
            self.servicio._validar_dni(12345678)

    def test_rechazar_plan_vacio(self):
        # No se puede aprobar una solicitud sin seleccionar un plan.
        with self.assertRaises(ValueError):
            self.servicio.aprobar(
                self.dni_socio,
                "",
                self.dni_administrador,
                self.medio_pago
            )

        self.mock_repositorio.aprobar.assert_not_called()

    def test_rechazar_medio_pago_invalido(self):
        # Solo se permiten EFECTIVO y TRANSFERENCIA.
        with self.assertRaises(ValueError):
            self.servicio.aprobar(
                self.dni_socio,
                self.nombre_plan,
                self.dni_administrador,
                "TARJETA"
            )

        self.mock_repositorio.aprobar.assert_not_called()

    def test_normalizar_medio_pago(self):
        # Se aceptan espacios y diferencias entre mayúsculas y minúsculas.
        datos = self.servicio._validar_datos_aprobacion(
            self.dni_socio,
            self.nombre_plan,
            self.dni_administrador,
            " transferencia "
        )

        self.assertEqual(datos[3], "TRANSFERENCIA")

    # --------------------------------------------------
    # CÁLCULO DE FECHAS
    # --------------------------------------------------

    def test_calcular_vencimiento_plan_diario(self):
        # Un plan de un día vence el mismo día de inicio.
        fecha_inicio = date(2026, 11, 25)

        plan = SimpleNamespace(
            duracion_valor=1,
            unidad_duracion="DIA"
        )

        resultado = self.servicio._calcular_fecha_vencimiento(
            fecha_inicio,
            plan
        )

        self.assertEqual(resultado, date(2026, 11, 25))

    def test_calcular_vencimiento_plan_de_15_dias(self):
        # El día de inicio cuenta como el primero de los 15 días.
        fecha_inicio = date(2026, 11, 1)

        plan = SimpleNamespace(
            duracion_valor=15,
            unidad_duracion="DIA"
        )

        resultado = self.servicio._calcular_fecha_vencimiento(
            fecha_inicio,
            plan
        )

        self.assertEqual(resultado, date(2026, 11, 15))

    def test_calcular_vencimiento_plan_mensual(self):
        # Un mes desde el 15/11 vence el 14/12.
        fecha_inicio = date(2026, 11, 15)

        plan = SimpleNamespace(
            duracion_valor=1,
            unidad_duracion="MES"
        )

        resultado = self.servicio._calcular_fecha_vencimiento(
            fecha_inicio,
            plan
        )

        self.assertEqual(resultado, date(2026, 12, 14))

    def test_sumar_meses_considerando_fin_de_mes(self):
        # Si el mes de destino tiene menos días,
        # se utiliza su último día disponible.
        fecha = date(2026, 1, 31)

        resultado = self.servicio._sumar_meses(fecha, 1)

        self.assertEqual(resultado, date(2026, 2, 28))

    def test_rechazar_unidad_de_duracion_invalida(self):
        # No se permiten unidades distintas de DIA o MES.
        fecha_inicio = date(2026, 11, 25)

        plan = SimpleNamespace(
            duracion_valor=1,
            unidad_duracion="SEMANA"
        )

        with self.assertRaises(ValueError):
            self.servicio._calcular_fecha_vencimiento(
                fecha_inicio,
                plan
            )

    # --------------------------------------------------
    # BÚSQUEDA Y VALIDACIÓN DEL PLAN
    # --------------------------------------------------

    def test_rechazar_aprobacion_sin_planes_activos(self):
        # No se puede aprobar una solicitud si no hay planes activos.
        self.mock_plan.listar_activos.return_value = []

        with self.assertRaises(RuntimeError):
            self.servicio._obtener_plan_activo(self.nombre_plan)

        self.mock_repositorio.aprobar.assert_not_called()

    def test_rechazar_plan_inexistente(self):
        # El plan solicitado no coincide con ningún plan activo.
        self.mock_plan.listar_activos.return_value = [self.plan]

        with self.assertRaises(ValueError):
            self.servicio._obtener_plan_activo("Plan anual")

        self.mock_repositorio.aprobar.assert_not_called()

    def test_rechazar_plan_con_datos_invalidos(self):
        # El servicio de planes informa que el plan no es válido.
        self.mock_plan.validar_plan.return_value = False

        with self.assertRaises(ValueError):
            self.servicio._obtener_plan_activo(self.nombre_plan)

        self.mock_repositorio.aprobar.assert_not_called()

    # --------------------------------------------------
    # APROBACIÓN
    # --------------------------------------------------

    def test_aprobar_socio_correctamente(self):
        # Comprobamos que se prepare la membresía y se delegue
        # correctamente la operación al repositorio.
        resultado = self.servicio.aprobar(
            self.dni_socio,
            self.nombre_plan,
            self.dni_administrador,
            self.medio_pago
        )

        self.assertTrue(resultado)

        # El repositorio debe recibir una única solicitud de aprobación.
        self.mock_repositorio.aprobar.assert_called_once()

        # Recuperamos los argumentos enviados al repositorio.
        argumentos = self.mock_repositorio.aprobar.call_args.kwargs

        membresia = argumentos["membresia"]

        # Comprobamos que se haya creado el modelo correcto.
        self.assertIsInstance(membresia, Membresia)

        self.assertEqual(membresia.dni_socio, self.dni_socio)
        self.assertEqual(membresia.nombre_plan, self.nombre_plan)
        self.assertEqual(
            membresia.registrado_por,
            self.dni_administrador
        )

        # La membresía debe comenzar vigente.
        self.assertEqual(membresia.estado, "VIGENTE")

        # Comprobamos los datos comerciales del plan.
        self.assertEqual(membresia.importe_contratado, 60000)
        self.assertEqual(membresia.duracion_contratada, 1)
        self.assertEqual(membresia.unidad_duracion, "MES")

        # La vigencia debe comenzar en la fecha actual.
        self.assertEqual(membresia.fecha_inicio, date.today())

        # El vencimiento debe respetar la duración del plan.
        fecha_esperada = self.servicio._calcular_fecha_vencimiento(
            date.today(),
            self.plan
        )

        self.assertEqual(
            membresia.fecha_vencimiento,
            fecha_esperada
        )

        # Comprobamos los demás argumentos enviados al repositorio.
        self.assertEqual(
            argumentos["dni_administrador"],
            self.dni_administrador
        )

        self.assertEqual(
            argumentos["medio_pago"],
            self.medio_pago
        )

        self.assertIs(
            argumentos["notificacion_service"],
            self.mock_notificacion
        )

    def test_normalizar_datos_antes_de_aprobar(self):
        # Los DNI y el medio de pago deben llegar normalizados.
        self.servicio.aprobar(
            " 12345678 ",
            " Plan mensual ",
            " 87654321 ",
            " transferencia "
        )

        argumentos = self.mock_repositorio.aprobar.call_args.kwargs

        self.assertEqual(
            argumentos["membresia"].dni_socio,
            "12345678"
        )

        self.assertEqual(
            argumentos["dni_administrador"],
            "87654321"
        )

        self.assertEqual(
            argumentos["medio_pago"],
            "TRANSFERENCIA"
        )

    def test_devolver_false_si_falla_el_repositorio(self):
        # Si el repositorio no completa la operación,
        # el servicio debe devolver False.
        self.mock_repositorio.aprobar.return_value = False

        resultado = self.servicio.aprobar(
            self.dni_socio,
            self.nombre_plan,
            self.dni_administrador,
            self.medio_pago
        )

        self.assertFalse(resultado)


if __name__ == "__main__":
    unittest.main()