"""Pruebas del chat con fotos al momento, la página de error y el cierre de adopción."""
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import web

from mvc.compartido.seguridad import firmar
from mvc.modulo3_solicitudes.controllers import mensajeria_solicitud as chat
from mvc.modulo3_solicitudes.models import mensajes, solicitudes


class Sesion(dict):
    __getattr__ = dict.get
    __setattr__ = dict.__setitem__


class ChatTest(unittest.TestCase):
    def setUp(self):
        web.ctx.session = Sesion(csrf="ok")
        web.ctx.headers = []
        web.ctx.env = {}
        web.ctx.status = "200 OK"
        web.ctx.path = "/mensajeria_solicitud/x"
        web.ctx.home = ""
        web.ctx.homedomain = ""
        web.ctx.homepath = ""

    def _post(self, rol, datos):
        datos = {"csrf": "ok", **datos}
        with (
            patch.object(chat, "validar_sesion", return_value={"id_usuario": 3, "rol": rol}),
            patch("web.input", side_effect=lambda *a, **k: Sesion({**k, **datos}) if not k.get("_method") else Sesion(formato="")),
            patch.object(chat, "pedir_foto") as pedir,
            patch.object(chat, "enviar_foto") as foto,
            patch.object(chat, "enviar") as texto,
            patch.object(chat, "guardar_imagen", return_value="a" * 48 + ".jpg") as guardar,
        ):
            try:
                chat.MensajeriaSolicitud().POST(firmar(10))
            except web.HTTPError as error:
                error.estado = web.ctx.status
                return error, pedir, foto, texto, guardar
        return None, pedir, foto, texto, guardar

    def test_rechaza_foto_que_no_viene_de_la_camara(self):
        error, _, foto, _, guardar = self._post("Adoptante", {"accion": "foto", "foto_origen": "archivo", "foto": SimpleNamespace(filename="x.jpg")})
        self.assertTrue(error.estado.startswith("400"))
        guardar.assert_not_called()
        foto.assert_not_called()

    def test_acepta_foto_tomada_con_la_camara(self):
        error, _, foto, _, guardar = self._post("Adoptante", {"accion": "foto", "foto_origen": "camara", "contenido": "Hoy comió bien", "foto": SimpleNamespace(filename="x.jpg")})
        self.assertIsInstance(error, web.SeeOther)
        guardar.assert_called_once()
        foto.assert_called_once_with(3, 10, "a" * 48 + ".jpg", "Hoy comió bien")

    def test_solo_el_refugio_puede_pedir_foto(self):
        error, pedir, *_ = self._post("Adoptante", {"accion": "pide_foto"})
        self.assertTrue(error.estado.startswith("404"))
        pedir.assert_not_called()
        error, pedir, *_ = self._post("Publicador", {"accion": "pide_foto"})
        self.assertIsInstance(error, web.SeeOther)
        pedir.assert_called_once_with(3, 10)

    def test_foto_pendiente_hasta_que_el_adoptante_la_envia(self):
        pedido = {"tipo": "pide_foto", "propio_refugio": True}
        respuesta = {"tipo": "foto", "propio_refugio": False}
        self.assertTrue(chat._foto_pendiente([pedido]))
        self.assertFalse(chat._foto_pendiente([pedido, respuesta]))
        self.assertTrue(chat._foto_pendiente([respuesta, pedido]))

    def test_sin_sql_nuevo_las_fotos_piden_actualizar(self):
        with patch.object(mensajes, "_detectar", return_value="adopet_chat_salud"), patch.object(mensajes, "ejecutar") as ejecutar:
            with self.assertRaises(web.HTTPError):
                mensajes.pedir_foto(1, 2)
            ejecutar.assert_not_called()
            mensajes.enviar(1, 2, "hola")
            ejecutar.assert_called_once_with("adopet_chat_salud", {"actor": 1, "solicitud": 2, "texto": "hola"})

    def test_fecha_legible(self):
        self.assertEqual(mensajes.fecha_legible("2026-12-09T16:35:40.12+00:00"), "9 dic 2026, 10:35")


class AdopcionTest(unittest.TestCase):
    def test_aprobar_marca_la_mascota_como_adoptada(self):
        cliente = MagicMock()
        consulta = cliente.table.return_value.select.return_value.eq.return_value.limit.return_value.execute.return_value
        consulta.data = [{"id_mascota": 8, "estado_solicitud": "Aprobada"}]
        with patch.object(solicitudes, "obtener_cliente", return_value=cliente):
            solicitudes.cerrar_adopcion(5)
        cliente.table.return_value.update.assert_called_once_with({"estado_adopcion": "Adoptada"})


if __name__ == "__main__":
    unittest.main()
