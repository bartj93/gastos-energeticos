"""Genera el hash de la contrasena del usuario de prueba (APP_CLAVE_HASH).

Uso (con el Python del entorno virtual):
    app/backend/.venv/Scripts/python scripts/generar_hash_clave.py     (Windows)
    app/backend/.venv/bin/python scripts/generar_hash_clave.py         (Linux o macOS)

La contrasena se pide sin mostrarla y no se guarda en ningun archivo. Copie el hash
impreso y peguelo como valor de APP_CLAVE_HASH en Render.
"""
import getpass
import sys

from werkzeug.security import generate_password_hash


def main():
    clave = getpass.getpass("Contraseña nueva (no se muestra): ")
    if len(clave) < 10:
        print("La contraseña debe tener al menos 10 caracteres.", file=sys.stderr)
        return 1
    if getpass.getpass("Repita la contraseña: ") != clave:
        print("Las contraseñas no coinciden.", file=sys.stderr)
        return 1
    print("\nAPP_CLAVE_HASH (copie solo esta línea, sin espacios):\n")
    print(generate_password_hash(clave))
    return 0


if __name__ == "__main__":
    sys.exit(main())
