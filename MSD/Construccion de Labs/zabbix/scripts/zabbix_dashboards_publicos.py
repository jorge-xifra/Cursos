#!/usr/bin/env python3
"""
Comparte todos los dashboards de Zabbix con un user group (o los hace públicos).

Uso típico (compartir con el grupo "Alumnos" en modo lectura):
    python3 zabbix_dashboards_publicos.py \
        --url http://<IP_ZABBIX>/zabbix \
        --token TU_API_TOKEN \
        --share-group "Alumnos"

Para hacerlos 100% públicos (cualquier usuario autenticado los ve, sin
depender de user groups) usá --public en lugar de --share-group.

Requiere: pip install requests
"""

import argparse
import getpass
import sys

import requests


def rpc(url, method, params, auth=None, req_id=1):
    payload = {
        "jsonrpc": "2.0",
        "method": method,
        "params": params,
        "id": req_id,
    }
    headers = {"Content-Type": "application/json-rpc"}
    if auth:
        # Zabbix >= 6.4 espera el token como Bearer header
        headers["Authorization"] = f"Bearer {auth}"
    resp = requests.post(url, json=payload, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    if "error" in data:
        raise RuntimeError(f"Zabbix API error en {method}: {data['error']}")
    return data["result"]


def login(url, user, password):
    # En versiones viejas el token va en params en vez de header.
    payload = {
        "jsonrpc": "2.0",
        "method": "user.login",
        "params": {"username": user, "password": password},
        "id": 0,
    }
    resp = requests.post(
        url, json=payload, headers={"Content-Type": "application/json-rpc"}, timeout=30
    )
    resp.raise_for_status()
    data = resp.json()
    if "error" in data:
        raise RuntimeError(f"Login falló: {data['error']}")
    return data["result"]


def get_usergroup_id(url, token, group_name):
    groups = rpc(url, "usergroup.get", {"filter": {"name": [group_name]}}, auth=token)
    if not groups:
        raise RuntimeError(
            f"No existe el user group '{group_name}'. Creálo primero en "
            "Administration > Users > User groups."
        )
    return groups[0]["usrgrpid"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", required=True, help="Frontend de Zabbix, ej: http://<IP_ZABBIX>/zabbix")
    ap.add_argument("--token", help="API token (Users > API tokens). Si no lo pasás, se pide user/pass.")
    ap.add_argument("--user", help="Usuario Zabbix (si no usás --token)")
    ap.add_argument("--share-group", help="Nombre del user group al que compartir todos los dashboards (ej: Alumnos)")
    ap.add_argument("--public", action="store_true", help="Marcar los dashboards como públicos en vez de compartir con un grupo")
    ap.add_argument("--readwrite", action="store_true", help="Permiso Read-write en vez de Read-only (solo aplica con --share-group)")
    ap.add_argument("--dry-run", action="store_true", help="Solo lista qué se cambiaría, no aplica nada")
    args = ap.parse_args()

    if not args.share_group and not args.public:
        ap.error("Especificá --share-group NOMBRE o --public")

    api_url = args.url.rstrip("/") + "/api_jsonrpc.php"

    token = args.token
    if not token:
        user = args.user or input("Usuario Zabbix: ")
        password = getpass.getpass("Password: ")
        token = login(api_url, user, password)

    dashboards = rpc(api_url, "dashboard.get", {"output": ["dashboardid", "name", "private"]}, auth=token)
    if not dashboards:
        print("No hay dashboards en la instancia.")
        return

    print(f"Encontrados {len(dashboards)} dashboards:")
    for d in dashboards:
        estado = "private" if str(d["private"]) == "1" else "public"
        print(f"  - {d['name']} (id {d['dashboardid']}, actualmente {estado})")

    if args.dry_run:
        print("\n--dry-run: no se aplicó ningún cambio.")
        return

    if args.public:
        for d in dashboards:
            rpc(api_url, "dashboard.update", {"dashboardid": d["dashboardid"], "private": 0}, auth=token)
        print(f"\nListo: {len(dashboards)} dashboards marcados como públicos.")
    else:
        grp_id = get_usergroup_id(api_url, token, args.share_group)
        permission = 3 if args.readwrite else 2  # 2=read-only, 3=read-write
        for d in dashboards:
            rpc(
                api_url,
                "dashboard.update",
                {
                    "dashboardid": d["dashboardid"],
                    "private": 1,  # se mantiene "privado" pero con sharing explícito al grupo
                    "userGroups": [
                        {"usrgrpid": grp_id, "permission": permission}
                    ],
                },
                auth=token,
            )
        modo = "read-write" if args.readwrite else "read-only"
        print(f"\nListo: {len(dashboards)} dashboards compartidos con el grupo "
              f"'{args.share_group}' en modo {modo}.")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
