#!/usr/bin/env python3
"""Instala la traducción de Until Then al español de Panamá (reemplaza el idioma "Español" del juego).

  python3 instalar.py                  # instala (o reinstala) la traducción
  python3 instalar.py --restaurar      # deja el juego exactamente como estaba
  python3 instalar.py --simular        # comprueba todo sin escribir nada
  python3 instalar.py --juego RUTA     # carpeta del juego si no está en la ruta de Steam por defecto

Cómo funciona: los archivos traducidos se añaden al FINAL de UntilThen.pck y sólo se cambian sus entradas
del índice. Antes de tocar nada se guarda un registro (UntilThen.pck.es-pa.json, junto al .pck) para poder
deshacerlo. Es idempotente: reinstalar no hace crecer el .pck. El juego debe estar CERRADO.
Si Steam actualiza o verifica el juego, el .pck vuelve al original: basta con ejecutar de nuevo este script.
"""
import argparse, base64, hashlib, json, os, struct, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "lib"))
from inkb import parse, build  # noqa: E402
from pck import index  # noqa: E402

DATOS = os.path.join(AQUI, "datos")
PREFIJO = "res://assets/story/locales/es/"
RUTAS_JUEGO = [
    "~/.local/share/Steam/steamapps/common/Until Then",
    "~/.steam/steam/steamapps/common/Until Then",
    "~/.var/app/com.valvesoftware.Steam/.local/share/Steam/steamapps/common/Until Then",
]
INTERP = b"/lib64/ld-linux-x86-64.so.2"


def buscar_juego(ruta):
    for r in ([ruta] if ruta else RUTAS_JUEGO):
        r = os.path.expanduser(r)
        if os.path.isfile(os.path.join(r, "UntilThen.pck")):
            return r
    sys.exit("No encuentro UntilThen.pck. Indica la carpeta con --juego \"RUTA\".")


def juego_abierto():
    try:
        r = subprocess.run(["pgrep", "-x", "UntilThen.x86_6"], capture_output=True, text=True)
        return bool(r.stdout.strip())
    except FileNotFoundError:
        return False


def leer_registro(pck, reg_path):
    if not os.path.exists(reg_path):
        return None
    reg = json.load(open(reg_path))
    hecho = reg.get("tamano_parcheado")
    if hecho is not None and os.path.getsize(pck) != hecho:
        # Steam reemplazó el .pck (actualización/verificación): el registro ya no aplica
        os.remove(reg_path)
        return None
    return reg


def restaurar(f, reg):
    f.truncate(reg["tamano"])
    for meta, raw in reg["entradas"].items():
        f.seek(int(meta))
        f.write(base64.b64decode(raw))


def leer_original(f, base, e, reg):
    """Contenido original de una entrada (si ya estaba parcheada, usa los datos del registro)."""
    if reg and str(e["meta"]) in reg["entradas"]:
        off, size = struct.unpack("<QQ", base64.b64decode(reg["entradas"][str(e["meta"])])[:16])
    else:
        off, size = e["off"], e["size"]
    f.seek(base + off)
    return f.read(size)


def construir(pck, reg):
    dialogos = json.load(open(os.path.join(DATOS, "dialogos.json")))
    refs = json.load(open(os.path.join(DATOS, "refs.json")))
    extra_meta = json.load(open(os.path.join(DATOS, "archivos.json")))
    base, idx = index(pck)
    por_path = {e["path"]: e for e in idx}
    archivos, avisos = {}, []
    with open(pck, "rb") as f:
        for rel, d in sorted(dialogos.items()):
            e = por_path.get(PREFIJO + rel)
            if not e:
                avisos.append(f"{rel}: no existe en esta versión del juego, se omite")
                continue
            orig = leer_original(f, base, e, reg)
            if hashlib.sha1(orig).hexdigest() != d["sha1"]:
                avisos.append(f"{rel}: el juego cambió este archivo (¿actualización?), se omite")
                continue
            strs, _, tail = parse(orig)
            for i, t in d["t"].items():
                strs[int(i)] = t.encode("utf-8")
            nuevo = build(strs, tail, refs[rel])
            s2, _, t2 = parse(nuevo)
            assert s2 == strs and len(t2) == len(tail), rel
            archivos[PREFIJO + rel] = nuevo
        for rel, sha in sorted(extra_meta.items()):
            e = por_path.get("res://" + rel)
            if not e:
                avisos.append(f"{rel}: no existe en esta versión del juego, se omite")
                continue
            if sha and hashlib.sha1(leer_original(f, base, e, reg)).hexdigest() != sha:
                avisos.append(f"{rel}: el juego cambió este archivo (¿actualización?), se omite")
                continue
            archivos["res://" + rel] = open(os.path.join(DATOS, "archivos", rel), "rb").read()
    return archivos, avisos, base, por_path


def arreglar_exe(juego, simular):
    """Algunas versiones Linux del ejecutable traen un intérprete /nix/store/... que no existe fuera de NixOS."""
    exe = os.path.join(juego, "UntilThen.x86_64")
    if not os.path.exists(exe) or os.path.exists("/nix/store"):
        return
    with open(exe, "rb") as f:
        h = f.read(64)
        if h[:4] != b"\x7fELF":
            return
        phoff = struct.unpack_from("<Q", h, 0x20)[0]
        phes, phn = struct.unpack_from("<HH", h, 0x36)
        f.seek(phoff)
        ph = f.read(phes * phn)
    for i in range(phn):
        t, _, off, _, _, size = struct.unpack_from("<IIQQQQ", ph, i * phes)
        if t != 3:
            continue
        with open(exe, "rb") as f:
            f.seek(off)
            interp = f.read(size)
        if not interp.startswith(b"/nix/store/") or size < len(INTERP) + 1:
            return
        print("El ejecutable usa un intérprete de NixOS; se cambia a", INTERP.decode())
        if simular:
            return
        respaldo = exe + ".nix-backup"
        if not os.path.exists(respaldo):
            with open(exe, "rb") as a, open(respaldo, "wb") as b:
                b.write(a.read())
        with open(exe, "r+b") as f:
            f.seek(off)
            f.write(INTERP.ljust(size, b"\0"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--juego", help="carpeta del juego (donde está UntilThen.pck)")
    ap.add_argument("--restaurar", action="store_true")
    ap.add_argument("--simular", action="store_true")
    args = ap.parse_args()

    juego = buscar_juego(args.juego)
    pck = os.path.join(juego, "UntilThen.pck")
    reg_path = pck + ".es-pa.json"
    if not args.simular and juego_abierto():
        sys.exit("El juego está abierto. Ciérralo y vuelve a ejecutar.")
    reg = leer_registro(pck, reg_path)

    if args.restaurar:
        if not reg:
            sys.exit("No hay nada que restaurar (la traducción no está instalada).")
        with open(pck, "r+b") as f:
            restaurar(f, reg)
        os.remove(reg_path)
        print("Restaurado: el juego vuelve a su español original.")
        return

    print("Preparando archivos...")
    archivos, avisos, base, por_path = construir(pck, reg)
    for a in avisos:
        print("AVISO:", a)
    print(f"{len(archivos)} archivo(s) listos")
    arreglar_exe(juego, args.simular)
    if args.simular or not archivos:
        return

    with open(pck, "r+b") as f:
        if reg:
            restaurar(f, reg)                 # partir siempre del estado original
        else:
            reg = {"tamano": os.path.getsize(pck), "entradas": {}}
        for path in archivos:
            meta = por_path[path]["meta"]
            if str(meta) not in reg["entradas"]:
                f.seek(meta)
                reg["entradas"][str(meta)] = base64.b64encode(f.read(32)).decode()
        reg["tamano_parcheado"] = None
        json.dump(reg, open(reg_path, "w"))  # el registro se guarda ANTES de escribir nada

        f.seek(0, 2)
        for path, data in archivos.items():
            f.write(b"\0" * ((-f.tell()) % 16))
            off = f.tell() - base
            f.write(data)
            f.seek(por_path[path]["meta"])
            f.write(struct.pack("<QQ", off, len(data)) + hashlib.md5(data).digest())
            f.seek(0, 2)
        reg["tamano_parcheado"] = f.tell()
    json.dump(reg, open(reg_path, "w"))

    base, idx = index(pck)
    with open(pck, "rb") as f:
        for e in idx:
            if e["path"] in archivos:
                f.seek(base + e["off"])
                assert f.read(e["size"]) == archivos[e["path"]], e["path"]
    print(f"Traducción instalada y verificada ({len(archivos)} archivos).")
    print("En el juego elige el idioma Español. Para deshacer: python3 instalar.py --restaurar")


if __name__ == "__main__":
    main()
