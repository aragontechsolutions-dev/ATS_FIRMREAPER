# Firmware MST_EXT_SPI_ISP_20261130_201424.BIN + mando Soyea — análisis y PRUEBA v1 (2026-12-06)

Original: SHA-256 `c5d56cf5c0d74d828bae1cec58ec5e1733f53e40b5ddabb4ee061c32fcca8866`. Contenedor MStar válido; ID de
placa `BD_MST030B_10AL8_12052` (como el RCA), pero el programa es **otro**: `BD_CVMV59SH_U32_20`, compilado el
24-11-2012 (el RCA y el Konka son `BD_V59S_PB813`). App en RAM `0x200000` (base `0x203800`). Solo 5 bytes libres:
Zopfli 5 deja 17 852. Direcciones = RAM de la app; desensamblado con `tools/aeon`.

## Mando (comprobado en el código)
- **No usa lista código→tecla como el RCA/Konka.** La rutina IR `0x2AC571` (marcador `0x5555AAAA`, como el ATEC)
  acepta 4 clientes (u16 = b2·256 + b1): `0x7F00` (`00 7F`), `0x0707` (`07 07`), `0x9088` (`88 90`) y `0xFB41`
  (`41 FB`), y devuelve el código del botón **sin traducir** (RAM `0x3CC669`).
- Según el cliente (`0x3D02D1` = 1 si es `07 07`; `0x3D02D0` = 1 para `00 7F`/`41 FB`, 2 para `88 90`), un `switch`
  reparte el código y escribe la tecla interna en `0x3C6949`:

| Mando | Función | Tabla de saltos | Códigos |
|---|---|---|---|
| `07 07` | `0x26B8C3` | `0x326CAC` | `0x00`–`0x6E` (49 casos) |
| `00 7F` / `41 FB` | `0x26B3E8` | `0x326B38` | `0x80`–`0xDC` (57) |
| `88 90` | en `0x26C105` | `0x326E68` | `0x00`–`0x57` (35) |

- Teclas internas del mando `07 07` (sus códigos son los del mando Konka/RCA, con nombres comprobados): POWER `02`→`0x08`,
  dígitos `11 04 05 06 08 09 0A 0C 0D 0E` → `0x10`–`0x19`, VOL± `07`/`0B` → `0x05`/`0x06`, CH± `12`/`10` →
  `0x02`/`0x03`, ARRIBA/ABAJO/IZQ./DER. `60 61 65 62` → `0x07 0x0B 0x0C 0x0F`, OK `68` → `0x0D`, MENU `1A` → `0x0A`,
  EXIT `2D` → `0x09`, SOURCE `01` → `0x20`, MUTE `0F` → `0x1A`, INFO `1F` → `0x37`, canal anterior `13` → `0x01`.
- **Reposo** (`0x2ABBAA`, "=> StandBy"): cliente que despierta `0x7B48/0x7B49` = `00 7F` y `0x7B80/0x7B81` = `41 FB`;
  teclas de encendido `0x7B64` = `0x15`, `0x7B65` = `0x82` (POWER del `00 7F`), `0x7B6C` = `0x02` (POWER del `07 07`),
  `0x7B6D` = `0x15`. La inicialización del receptor (`0x2ACE54`) también pone `0x3DA4/0x3DA5` = `00 7F`
  (no se toca: en el ATEC lo que hizo falta para encender fue la rutina de reposo).

## Prueba v1
Script `tools/aeon/build_v59sh_soyea.py` → perfil `docs/historial/pruebas/v59sh-20261130-prueba-soyea.json`.
1. Cliente `07 07` → `37 78` (Soyea) en `0x2AC5CB` y `0x2AC6E6`: el Soyea usa el reparto del mando `07 07`.
2. Tabla `0x326CAC`: cada código del Soyea salta al caso del botón equivalente del `07 07` (dígitos, POWER, SOURCE,
   MUTE, MENU, OK, VOL±, CH±, INFO, EXIT, RETURN = canal anterior; PAGE UP/DOWN y PREV/NEXT = flechas). Los demás
   botones del Soyea (colores, PICTURE, AUDIO, SLEEP, PLAY…) quedan sin función (no se inventan).
3. Reposo: cliente `0x7B48/0x7B49` = `37 78` (mismo tamaño, base en r6) y las 4 teclas de encendido = `0x0C`.

`MST_EXT_SPI_ISP_20261130_201424_soyea_PRUEBA.BIN` (generado por FirmReaper), SHA-256
`59d47766ac29f07f80e2a6663a10388a4dec1a8411d8e8f825146ca3e9cc9677`, CRC `0xB26B5456`, 73 bytes cambiados; recursos,
SBOOT/PM y base de datos idénticos (comprobación independiente en Python).

**Sin probar.** Dudas: si en los menús la cruceta (VOL±/CH±) mueve el cursor (las flechas de verdad van en
PAGE UP/DOWN y PREV/NEXT); si el TV enciende desde reposo con el Soyea. Con esta prueba el mando `07 07` deja de
funcionar; el `00 7F` y el `41 FB` siguen.

## Resultado de la v1 (usuario) y diagnóstico (2026-12-06)
**La v1 no arranca:** al terminar de programar, el TV se queda en reposo (el original se enciende solo).

Revisado:
- La cola de 6 bytes (`B0351C00` + `EDC7`) no es una suma de control del programa (probadas sumas y CRC-16 sobre
  la app, el flujo comprimido y la app con los 0x3800 bytes sin comprimir).
- **El bloque MS_IMG_INFO (`0x21180`) guarda la longitud de la app en flash** (`0xDEADBE` + u32 = `0x0DBB63`) y
  FirmReaper nunca la actualiza. En los otros firmwares (ATEC, LM2SA, RCA, Konka) eso no impidió arrancar, pero
  este programa es otra versión (2012) y su arranque podría usarla. NO SÉ si es la causa.
- La otra posibilidad son los cambios del mando (la rutina de reposo, por ejemplo).

Archivos de diagnóstico (`tools/aeon/mk_v59sh_diag.py`, Zopfli 5, CRC recalculado; recursos, SBOOT/PM y base de
datos idénticos al original; todos válidos para FirmReaper):

| Archivo | Contenido | SHA-256 |
|---|---|---|
| `DIAG_A_sin_cambios_recomprimido.BIN` | programa idéntico, solo recomprimido | `7e01449b2adda7b99b323d6fc426315bce1f94306d2d70a86340e38f8fa6841b` |
| `DIAG_B_sin_cambios_recomprimido_imginfo.BIN` | A + longitud de MS_IMG_INFO actualizada | `76aa25f5c12bf8b29a402f32e3d87366ae8399ad76595e3ab55732f4387c71a4` |
| `DIAG_C_soyea_imginfo.BIN` | cambios del mando de la v1 + longitud actualizada | `f8ad30ecabcdb7f0fc865107adc2a4b5f50649a903778e24c2a5378d0f08383e` |

Lectura: A no arranca y B sí → hay que actualizar MS_IMG_INFO (cambio en FirmReaper). A y B arrancan y C no → la
causa son los cambios del mando. Ninguno arranca → la recompresión misma (este cargador no la admite).
