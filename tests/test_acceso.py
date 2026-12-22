"""Límite de intentos de contraseña."""

import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest import mock

from tests.base import CLAVE, Base, SessionLocal, cabecera, client, crear_usuario, entrar

from app import acceso
from app.models.models import IntentoAcceso, RolEnum


class TestIntentos(Base):
    def setUp(self):
        super().setUp()
        self.uid = crear_usuario("prueba", RolEnum.limpiadora)

    def fallar(self, veces, usuario="prueba"):
        return [entrar(usuario, "mala").status_code for _ in range(veces)]

    def test_al_quinto_fallo_se_bloquea_aunque_luego_acierte(self):
        self.assertEqual(self.fallar(5), [401] * 5)
        r = entrar("prueba")
        self.assertEqual(r.status_code, 429)
        self.assertIn("15 min", r.json()["detail"])
        self.assertEqual(entrar("PRUEBA ").status_code, 429)  # escribirlo distinto no lo salta
        self.assertEqual(entrar("mante").status_code, 200)  # a los demás no les afecta

    def test_acertar_pone_la_cuenta_a_cero(self):
        self.fallar(4)
        self.assertEqual(entrar("prueba").status_code, 200)
        self.assertEqual(self.fallar(5), [401] * 5)

    def test_se_desbloquea_solo_al_pasar_el_tiempo(self):
        self.fallar(6)
        db = SessionLocal()
        for i in db.query(IntentoAcceso).all():
            i.creado_en -= acceso.ESPERA
        db.commit()
        db.close()
        self.assertEqual(entrar("prueba").status_code, 200)

    def test_un_usuario_inventado_responde_igual(self):
        self.assertEqual(self.fallar(6, "no-existe"), [401] * 5 + [429])

    def test_el_admin_desbloquea_al_cambiar_la_clave(self):
        self.fallar(6)
        r = client.patch(f"/api/admin/usuarios/{self.uid}", json={"password": CLAVE}, headers=self.admin)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(entrar("prueba").status_code, 200)

    def test_tampoco_se_adivina_desde_cambiar_password(self):
        h = cabecera("prueba")
        datos = {"password_actual": "mala", "password_nuevo": "otra-clave"}
        codigos = [client.post("/api/perfil/cambiar-password", json=datos, headers=h).status_code for _ in range(6)]
        self.assertEqual(codigos, [400] * 5 + [429])

    def test_muchos_a_la_vez_no_cuelan_ninguno_de_mas(self):
        from app.routers import auth
        with mock.patch.object(auth, "verify_password", return_value=False) as comprobada:
            with ThreadPoolExecutor(8) as hilos:
                list(hilos.map(lambda _: entrar("prueba", "mala"), range(20)))
        self.assertLessEqual(comprobada.call_count, acceso.MAXIMO)


if __name__ == "__main__":
    unittest.main()
