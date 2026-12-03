#!/usr/bin/env python3
"""
Le da permiso de LECTURA sobre TODOS los host groups existentes a un User Group
de Zabbix (no confundir con User Role: el permiso sobre host groups se define
en Users > User groups > pestaña Host permissions).

Uso típico:
    python3 zabbix_dar_lectura_total.py \
        --url http://<IP_ZABBIX>/zabbix \
        --token TU_API_TOKEN \
        --group "Alumnos"

Si el nombre del User group es otro, pasalo con --group. Podés ver el nombre
correcto en Users > User groups (la columna se llama "Name", NO es lo mismo
que User roles).

Requiere: pip install requests
"""

import argparse
import getpass
import sys

import requests

PERMISSION_READ = 2
PERMISSION_READ_WRITE = 3


def rpc(url, method, params, auth=None, req_id=1):
    payload = {"jsonrpc": "2.0", "method": method, "params": params, "id": req_id}
    headers = {"Content-Type": "application/json-rpc"}
    if auth:
        headers["Authorization"] = f"Bearer {auth}"
    resp = requests.post(url, json=payload, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    if "error" in data:
        raise RuntimeError(f"Zabbix API error en {method}: {data['error']}")
    return data["result"]


def login(url, user, password):
    payload = {
        "jsonrpc": "2.0",
        "method": "user.login",
        "params": {"username": user, "password": password},
        "id": 0,
    }
    resp = requests.post(url, json=payload, headers={"Content-Type": "application/json-rpc"}, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    if "error" in data:
        raise RuntimeError(f"Login falló: {data['error']}")
    return data["result"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", required=True, help="Frontend de Zabbix, ej: http://<IP_ZABBIX>/zabbix")
    ap.add_argument("--token", help="API token (Users > API tokens). Si no lo pasás, se pide user/pass.")
    ap.add_argument("--user", help="Usuario Zabbix (si no usás --token)")
    ap.add_argument("--group", required=True, help="Nombre EXACTO del User group (Users > User groups), ej: Alumnos")
    ap.add_argument("--readwrite", action="store_true", help="Dar Read-write en vez de Read-only")
    ap.add_argument("--include-templategroups", action="store_true",
                     help="También dar lectura sobre todos los template groups (Zabbix 6.2+)")
    ap.add_argument("--dry-run", action="store_true", help="Solo muestra qué se aplicaría, no cambia nada")
    args = ap.parse_args()

    api_url = args.url.rstrip("/") + "/api_jsonrpc.php"

    token = args.token
    if not token:
        user = args.user or input("Usuario Zabbix: ")
        password = getpass.getpass("Password: ")
        token = login(api_url, user, password)

    # Buscar el user group por nombre
    groups = rpc(api_url, "usergroup.get", {"filter": {"name": [args.group]}}, auth=token)
    if not groups:
        # Ayuda: listar los grupos existentes para que corrija el nombre
        todos = rpc(api_url, "usergroup.get", {"output": ["usrgrpid", "name"]}, auth=token)
        nombres = ", ".join(g["name"] for g in todos) or "(no hay ninguno)"
        raise RuntimeError(
            f"No existe un User group llamado '{args.group}'. "
            f"Grupos existentes: {nombres}"
        )
    usrgrpid = groups[0]["usrgrpid"]

    permission = PERMISSION_READ_WRITE if args.readwrite else PERMISSION_READ
    modo = "read-write" if args.readwrite else "read-only"

    hostgroups = rpc(api_url, "hostgroup.get", {"output": ["groupid", "name"]}, auth=token)
    if not hostgroups:
        print("No hay host groups en la instancia.")
        return

    print(f"User group '{args.group}' (id {usrgrpid})")
    print(f"Se va a dar permiso {modo} sobre {len(hostgroups)} host groups:")
    for hg in hostgroups:
        print(f"  - {hg['name']}")

    hostgroup_rights = [{"id": hg["groupid"], "permission": permission} for hg in hostgroups]

    templategroup_rights = None
    if args.include_templategroups:
        templategroups = rpc(api_url, "templategroup.get", {"output": ["groupid", "name"]}, auth=token)
        templategroup_rights = [{"id": tg["groupid"], "permission": permission} for tg in templategroups]
        print(f"\nTambién se dará {modo} sobre {len(templategroups)} template groups.")

    if args.dry_run:
        print("\n--dry-run: no se aplicó ningún cambio.")
        return

    update_params = {"usrgrpid": usrgrpid, "hostgroup_rights": hostgroup_rights}
    if templategroup_rights is not None:
        update_params["templategroup_rights"] = templategroup_rights

    rpc(api_url, "usergroup.update", update_params, auth=token)

    print(f"\nListo: el grupo '{args.group}' ahora tiene {modo} sobre todos los host groups"
          + (" y template groups." if templategroup_rights is not None else "."))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
