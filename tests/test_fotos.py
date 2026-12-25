"""Las fotos se comprueban y se limpian antes de salir hacia Cloudinary (simulado)."""

import io
import struct
import unittest
import zlib
from unittest import mock

from PIL import Image

from tests.base import Base, client

from app import imagenes

CODIGO = b"<script>alert(1)</script>"


def foto(formato="JPEG", lado=(300, 200), **opciones):
    salida = io.BytesIO()
    Image.new("RGB", lado, "red").save(salida, formato, **opciones)
    return salida.getvalue()


def png_bomba():
    """PNG diminuto que dice medir 50.000 x 50.000."""
    def trozo(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos))
    cabecera = struct.pack(">IIBBBBB", 50_000, 50_000, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", cabecera) + trozo(b"IDAT", zlib.compress(b"0")) + trozo(b"IEND", b"")


class TestFotos(Base):
    numero = 0

    def setUp(self):
        super().setUp()
        TestFotos.numero += 1
        hab = self.crear_habitacion(f"P-{self.numero}")
        inc = self.solicitud_huesped(hab["token"], tipo_solicitud="limpieza")
        self.rutas = [(f"/h/{hab['token']}/fotos/{inc['id']}", {}), (f"/api/fotos/{inc['id']}", self.admin)]
        parche = mock.patch("cloudinary.uploader.upload", return_value={"secure_url": "https://res.cloudinary.com/pruebas/f.jpg"})
        self.subida = parche.start()
        self.addCleanup(parche.stop)

    def subir(self, contenido, nombre="foto.jpg", tipo="image/jpeg"):
        return [client.post(r, files={"file": (nombre, contenido, tipo)}, headers=h).status_code
                for r, h in self.rutas]

    def test_rechaza_lo_que_no_es_una_foto_aunque_lo_diga(self):
        svg = b'<svg xmlns="http://www.w3.org/2000/svg">' + CODIGO + b"</svg>"
        casos = {"svg": svg, "html": CODIGO, "ejecutable": b"MZ" + b"\0" * 200, "vacio": b"",
                 "cabecera falsa": b"\xff\xd8\xff\xe0" + CODIGO, "cortada": foto()[:200], "bomba": png_bomba()}
        for nombre, contenido in casos.items():
            with self.subTest(nombre):
                self.assertEqual(self.subir(contenido), [400, 400])
        self.assertEqual(self.subir(svg, "a.svg", "image/svg+xml"), [400, 400])
        self.subida.assert_not_called()

    def test_rechaza_las_enormes(self):
        with mock.patch.object(imagenes, "MAX_BYTES", 1000):
            self.assertEqual(self.subir(foto() + b"x" * 1000), [413, 413])
        self.subida.assert_not_called()

    def test_el_codigo_escondido_en_una_foto_valida_no_se_guarda(self):
        exif = Image.Exif()
        exif[0x010E] = CODIGO.decode()  # descripción de la imagen
        exif[0x8825] = {1: "N", 2: (36.0, 43.0, 0.0)}  # ubicación
        for formato in imagenes.FORMATOS:
            with self.subTest(formato):
                self.subida.reset_mock()
                original = foto(formato, exif=exif) + CODIGO
                self.assertIn(CODIGO, original)
                r = client.post(self.rutas[0][0], files={"file": ("f", original, "image/jpeg")})
                self.assertEqual(r.status_code, 200, r.text)
                enviado = self.subida.call_args.args[0]
                self.assertNotIn(b"script", enviado)
                with Image.open(io.BytesIO(enviado)) as img:
                    self.assertEqual((img.format, img.size, dict(img.getexif())), ("JPEG", (300, 200), {}))

    def test_reduce_y_endereza(self):
        exif = Image.Exif()
        exif[0x0112] = 6  # tomada con el móvil girado
        self.assertEqual(self.subir(foto(lado=(4000, 2000), exif=exif)), [200, 200])
        with Image.open(io.BytesIO(self.subida.call_args.args[0])) as img:
            self.assertEqual(img.size, (800, 1600))


if __name__ == "__main__":
    unittest.main()
