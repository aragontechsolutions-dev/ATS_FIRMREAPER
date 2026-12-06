#!/usr/bin/env python3
"""Firmware MST_EXT_SPI_ISP_20261130_201424.BIN (ID BD_MST030B_10AL8_12052, programa BD_CVMV59SH_U32_20 del
24-11-2012) + mando Soyea LKK32CMB (cliente 37 78): perfil de PRUEBA.

Análisis (direcciones = RAM de la app, base 0x203800; detalle en docs/historial/README_V59SH_MANDO_SOYEA.md):
- Rutina IR 0x2AC571: acepta los clientes 0x7F00, 0x0707, 0x9088 y 0xFB41 (u16 = b2·256 + b1) y devuelve el
  código del botón SIN traducir. Con 0x0707 pone la bandera 0x3D02D1 = 1 (0x2AC6E6).
- Con esa bandera, 0x26B8C3 reparte el código con un switch (tabla de saltos 0x326CAC, códigos 0..0x6E) y cada
  caso escribe la tecla interna en 0x3C6949.
- Entrada en reposo 0x2ABBAA ("=> StandBy"): escribe el cliente que despierta el TV (RIU 0x7B48/0x7B49 = 00 7F y
  0x7B80/0x7B81 = 41 FB) y las teclas de encendido (0x7B64 = 0x15, 0x7B65 = 0x82, 0x7B6C = 0x02, 0x7B6D = 0x15).

Cambios:
1. 0x2AC5CB y 0x2AC6E6: el cliente 0x0707 pasa a ser 0x7837 (Soyea).
2. Tabla de saltos 0x326CAC: cada código del Soyea salta al caso del botón equivalente del mando 07 07 (mismos
   nombres que el mando Konka/RCA); los códigos del Soyea sin equivalente conocido no hacen nada.
3. Reposo: cliente 0x7B48/0x7B49 = 37 78 (mismo tamaño: se usa r6 como base) y las 4 teclas de encendido = 0x0C
   (POWER del Soyea). El segundo cliente de reposo (41 FB) no se toca.
Salida: perfil JSON (argumento 1) a partir de la app descomprimida (argumento 2).
"""
import hashlib
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aeonasm import asm
from aeondis import Dis, fmt

B = 0x200000
ORIG_SHA = "c5d56cf5c0d74d828bae1cec58ec5e1733f53e40b5ddabb4ee061c32fcca8866"
TABLA = 0x326CAC
N_CASOS = 0x6F
DEFECTO = 0x26B91F            # caso "default" del switch (no hace nada con la tecla)

# código Soyea -> código del mando 07 07 con la misma función (nombres comprobados en el mando Konka/RCA)
EQUIV = {
    0x00: 0x11, 0x01: 0x04, 0x02: 0x05, 0x03: 0x06, 0x04: 0x08, 0x05: 0x09, 0x06: 0x0A, 0x07: 0x0C,
    0x08: 0x0D, 0x09: 0x0E,                       # dígitos 0..9
    0x0C: 0x02,                                   # POWER
    0x0D: 0x01,                                   # SOURCE
    0x0E: 0x0F,                                   # MUTE
    0x0F: 0x1A,                                   # MENU
    0x14: 0x68,                                   # OK
    0x15: 0x07, 0x16: 0x0B,                       # VOL+ / VOL-
    0x17: 0x12, 0x18: 0x10,                       # CH+ / CH-
    0x1C: 0x1F,                                   # INFO
    0x1D: 0x2D,                                   # EXIT
    0x0B: 0x13,                                   # RETURN (canal anterior)
    0x28: 0x60, 0x29: 0x61,                       # PAGE UP / PAGE DOWN -> ARRIBA / ABAJO
    0x4E: 0x65, 0x53: 0x62,                       # PREV / NEXT -> IZQUIERDA / DERECHA
}
SOYEA_CODIGOS = [0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x0E,
                 0x0F, 0x14, 0x15, 0x16, 0x17, 0x18, 0x19, 0x1A, 0x1C, 0x1D, 0x20, 0x21, 0x22, 0x23, 0x24,
                 0x25, 0x28, 0x29, 0x40, 0x45, 0x46, 0x47, 0x49, 0x4B, 0x4C, 0x4E, 0x4F, 0x51, 0x53, 0x54,
                 0x55, 0x56, 0x57]


def main(salida, app_path):
    app = open(app_path, "rb").read()
    g = lambda a, n: app[a - B:a - B + n]
    d = Dis()
    parches = []

    def p(addr, nuevo, desc):
        viejo = g(addr, len(nuevo))
        assert viejo != nuevo
        parches.append({"direccion": "0x%06X" % addr, "original": viejo.hex(), "nuevo": nuevo.hex(),
                        "descripcion": desc})
        pc, o = addr, 0
        while o < len(nuevo):
            r = d.decode(nuevo, o, pc)
            ln = len(asm(r[1], {k: v for k, (v, _) in r[3].items()}, pc))
            print("  %06x %s" % (pc, fmt(r[1], r[2], r[3])))
            o += ln
            pc += ln

    # 1. cliente
    assert g(0x2AC5CB, 4) == asm("bg.sfeqi", {"A": 10, "Y": 0x0707}, 0x2AC5CB)
    assert g(0x2AC6E6, 4) == asm("bg.sfnei", {"A": 7, "Y": 0x0707}, 0x2AC6E6)
    p(0x2AC5CB, asm("bg.sfeqi", {"A": 10, "Y": 0x7837}, 0x2AC5CB), "IR: bg.sfeqi r10,0x707 -> 0x7837 (acepta el mando Soyea en lugar del 07 07)")
    p(0x2AC6E6, asm("bg.sfnei", {"A": 7, "Y": 0x7837}, 0x2AC6E6), "IR: bg.sfnei r7,0x707 -> 0x7837 (bandera 0x3D02D1: se usa el reparto del mando 07 07)")

    # 2. tabla de saltos
    tab = bytearray(g(TABLA, 4 * N_CASOS))
    orig = [struct.unpack_from("<I", tab, 4 * k)[0] for k in range(N_CASOS)]
    assert orig[0x00] == DEFECTO and orig[0x03] == DEFECTO          # códigos sin caso
    for c in SOYEA_CODIGOS:
        destino = orig[EQUIV[c]] if c in EQUIV else DEFECTO
        if c in EQUIV:
            assert orig[EQUIV[c]] != DEFECTO, hex(c)
        struct.pack_into("<I", tab, 4 * c, destino)
    nueva = bytes(tab)
    # parche por tramos contiguos
    k = 0
    while k < N_CASOS:
        if nueva[4 * k:4 * k + 4] == g(TABLA + 4 * k, 4):
            k += 1
            continue
        j = k
        while j < N_CASOS and nueva[4 * j:4 * j + 4] != g(TABLA + 4 * j, 4):
            j += 1
        parches.append({"direccion": "0x%06X" % (TABLA + 4 * k), "original": g(TABLA + 4 * k, 4 * (j - k)).hex(),
                        "nuevo": nueva[4 * k:4 * j].hex(),
                        "descripcion": "Reparto del mando: códigos 0x%02X..0x%02X del Soyea al caso del botón equivalente" % (k, j - 1)})
        k = j

    # 3. reposo
    blk = asm("bg.lwz", {"D": 6, "A": 10, "W": 0x6554}, 0x2ABBCA)
    blk += asm("bg.ori", {"D": 7, "A": 0, "t": 0x37}, 0x2ABBCA + len(blk))
    blk += asm("bg.sb", {"Y": 0x7B48, "A": 6, "B": 7}, 0x2ABBCA + len(blk))
    blk += asm("bn.ori", {"D": 7, "A": 0, "N": 0x78}, 0x2ABBCA + len(blk))
    blk += asm("bg.sb", {"Y": 0x7B49, "A": 6, "B": 7}, 0x2ABBCA + len(blk))
    assert len(blk) == 19
    p(0x2ABBCA, blk, "Entrada en reposo: cliente que despierta el TV (RIU 0x7B48/0x7B49) 00 7F -> 37 78")
    assert g(0x2ABC08, 3).hex() == "50a015" and g(0x2ABC13, 3).hex() == "1ce082" and g(0x2ABC1E, 2).hex() == "98e2"
    p(0x2ABC08, asm("bn.ori", {"D": 5, "A": 0, "N": 0x0C}, 0x2ABC08), "Reposo: tecla de encendido 0x7B64/0x7B6D 0x15 -> 0x0C (POWER Soyea)")
    p(0x2ABC13, asm("bn.addi", {"D": 7, "A": 0, "O": 0x0C}, 0x2ABC13), "Reposo: tecla de encendido 0x7B65 0x82 -> 0x0C")
    p(0x2ABC1E, asm("bt.movi", {"D": 7, "I": 0x0C}, 0x2ABC1E), "Reposo: tecla de encendido 0x7B6C 0x02 -> 0x0C")

    perfil = {
        "formato": 1, "id": "v59sh-20261130-prueba-soyea", "version": 1,
        "nombre": "BD_CVMV59SH_U32_20 (MST_EXT_SPI_ISP_20261130_201424) — PRUEBA mando Soyea",
        "descripcion": "Mando Soyea LKK32CMB (cliente 37 78) en lugar del 07 07, también para encender desde reposo.",
        "estado": "sin-verificar", "original": {"sha256": ORIG_SHA},
        "app": {"baseRam": "0x203800"}, "compresion": {"metodo": "zopfli", "iteraciones": 5},
        "zonasPermitidas": [
            {"desde": "0x2AC5CB", "hasta": "0x2AC5CF", "motivo": "rutina IR 0x2AC571: comparación del cliente 0x0707"},
            {"desde": "0x2AC6E6", "hasta": "0x2AC6EA", "motivo": "rutina IR: bandera del mando 0x0707"},
            {"desde": "0x%06X" % TABLA, "hasta": "0x%06X" % (TABLA + 4 * N_CASOS), "motivo": "tabla de saltos del reparto del mando 0x0707 (0x26B8C3)"},
            {"desde": "0x2ABBCA", "hasta": "0x2ABBDD", "motivo": "entrada en reposo: cliente que despierta el TV"},
            {"desde": "0x2ABC08", "hasta": "0x2ABC20", "motivo": "entrada en reposo: teclas de encendido"},
        ],
        "parchesFijos": parches, "opciones": [], "salidasConocidas": [],
    }
    json.dump(perfil, open(salida, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("parches:", len(parches), "->", salida)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
