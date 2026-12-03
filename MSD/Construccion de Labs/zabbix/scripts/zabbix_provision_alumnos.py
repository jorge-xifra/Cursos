#!/usr/bin/env python3
"""
Provisioning de usuarios Zabbix 7.0 para el curso "Monitoreo de Sistemas
Distribuidos" (UBA).
"""

import csv
import os
import secrets
import string
import sys
import argparse
import requests

ZABBIX_URL = os.environ.get("ZABBIX_URL", "https://TU-SERVIDOR-ZABBIX/api_jsonrpc.php")
API_TOKEN = os.environ.get("ZABBIX_API_TOKEN", "PEGAR_TOKEN_ACA")

BASE_HOST_GROUP_NAME = "Curso/Base"
ALUMNOS_PARENT_GROUP = "Curso/Alumnos"
ROSTER_CSV = os.environ.get("ZABBIX_ROSTER_CSV", "alumnos.csv")
OUTPUT_CSV = "credenciales_alumnos.csv"


def rpc(session, method, params, auth_required=True):
    headers = {"Content-Type": "application/json-rpc"}
    if auth_required:
        headers["Authorization"] = f"Bearer {API_TOKEN}"
    payload = {"jsonrpc": "2.0", "method": method, "params": params, "id": 1}
    r = session.post(ZABBIX_URL, json=payload, headers=headers, timeout=30)
    r.raise_for_status()
    data = r.json()
    if "error" in data:
        raise RuntimeError(f"{method} -> {data['error']}")
    return data["result"]


def get_or_create_hostgroup(session, name, dry_run):
    existing = rpc(session, "hostgroup.get", {"filter": {"name": [name]}})
    if existing:
        return existing[0]["groupid"]
    if dry_run:
        print(f"[DRY-RUN] crearía host group '{name}'")
        return f"DRYRUN-{name}"
    result = rpc(session, "hostgroup.create", {"name": name})
    gid = result["groupids"][0]
    print(f"host group creado: {name} ({gid})")
    return gid


UI_HIDE_KEYWORDS = [
    "administration",
    "users.",
    "configuration.host_groups",
    "configuration.discovery",
    "configuration.maintenance",
    "configuration.event_correlation",
    "alerts.actions",
    "alerts.media_types",
    "reports.system_info",
    "reports.audit",
    "reports.action_log",
]

ACTIONS_ALLOW_KEYWORDS = [
    "edit_dashboard",
    "invoke_execute_now",
    "change_severity",
    "acknowledge_problems",
    "close_problems",
    "add_problem_comments",
    "add_problem_tags",
]


def get_or_create_role(session, dry_run):
    name = "Alumno-Monitoreo"
    existing = rpc(session, "role.get", {"filter": {"name": [name]}})
    if existing:
        return existing[0]["roleid"]
    if dry_run:
        print(f"[DRY-RUN] crearía rol '{name}' (tipo Admin, UI restringida)")
        return "DRYRUN-ROLE"

    result = rpc(session, "role.create", {"name": name, "type": 2})
    rid = result["roleids"][0]

    created = rpc(session, "role.get", {"roleids": [rid], "selectRules": "extend"})[0]
    ui_template = created["rules"].get("ui", [])
    actions_template = created["rules"].get("actions", [])

    new_ui = [
        {
            "name": item["name"],
            "status": 0 if any(k in item["name"] for k in UI_HIDE_KEYWORDS) else 1,
        }
        for item in ui_template
    ]
    new_actions = [
        {
            "name": item["name"],
            "status": 1 if any(k in item["name"] for k in ACTIONS_ALLOW_KEYWORDS) else 0,
        }
        for item in actions_template
    ]

    rpc(
        session,
        "role.update",
        {
            "roleid": rid,
            "rules": {
                "ui.default_access": 0,
                "ui": new_ui,
                "actions.default_access": 0,
                "actions": new_actions,
                "modules.default_access": 1,
                "api.access": 1,
                "api.mode": 0,
            },
        },
    )
    print(f"rol creado y ajustado: {name} ({rid})")
    return rid


def get_all_templategroup_ids(session):
    groups = rpc(session, "templategroup.get", {"output": ["groupid"]})
    return [g["groupid"] for g in groups]


def get_or_create_usergroup(session, name, permissions, dry_run, templategroup_permissions=None):
    extra = {}
    if templategroup_permissions is not None:
        extra["templategroup_rights"] = templategroup_permissions

    existing = rpc(session, "usergroup.get", {"filter": {"name": [name]}})
    if existing:
        gid = existing[0]["usrgrpid"]
        if not dry_run:
            rpc(session, "usergroup.update", {"usrgrpid": gid, "hostgroup_rights": permissions, **extra})
        return gid
    if dry_run:
        print(f"[DRY-RUN] crearía user group '{name}' con permisos {permissions} + template groups: {'si' if extra else 'no'}")
        return f"DRYRUN-{name}"
    result = rpc(
        session,
        "usergroup.create",
        {"name": name, "hostgroup_rights": permissions, **extra},
    )
    gid = result["usrgrpids"][0]
    print(f"user group creado: {name} ({gid})")
    return gid


def gen_password(n=14):
    alphabet = string.ascii_letters + string.digits + "!@#%*-_"
    return "".join(secrets.choice(alphabet) for _ in range(n))


def get_or_create_user(session, username, nombre, apellido, roleid, usrgrpids, dry_run):
    existing = rpc(session, "user.get", {"filter": {"username": [username]}})
    if existing:
        print(f"usuario ya existe, se omite: {username}")
        return None
    password = gen_password()
    if dry_run:
        print(f"[DRY-RUN] crearía usuario '{username}' ({nombre} {apellido})")
        return password
    rpc(
        session,
        "user.create",
        {
            "username": username,
            "name": nombre,
            "surname": apellido,
            "passwd": password,
            "roleid": roleid,
            "usrgrps": [{"usrgrpid": g} for g in usrgrpids],
        },
    )
    print(f"usuario creado: {username}")
    return password


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="No escribe nada, solo muestra qué haría")
    args = parser.parse_args()

    if not os.path.exists(ROSTER_CSV):
        print(f"No encuentro {ROSTER_CSV}. Creá un CSV con columna: username")
        sys.exit(1)

    with open(ROSTER_CSV, newline="", encoding="utf-8") as f:
        roster = list(csv.DictReader(f))

    session = requests.Session()

    base_gid = get_or_create_hostgroup(session, BASE_HOST_GROUP_NAME, args.dry_run)
    parent_gid = get_or_create_hostgroup(session, ALUMNOS_PARENT_GROUP, args.dry_run)

    role_id = get_or_create_role(session, args.dry_run)

    if args.dry_run:
        template_rights = [{"id": "DRYRUN-templategroup", "permission": 2}]
    else:
        template_ids = get_all_templategroup_ids(session)
        template_rights = [{"id": tid, "permission": 2} for tid in template_ids]

    lectura_gid = get_or_create_usergroup(
        session,
        "Alumnos-Lectura-General",
        [
            {"id": base_gid, "permission": 2},
            {"id": parent_gid, "permission": 2},
        ],
        args.dry_run,
        templategroup_permissions=template_rights,
    )

    results = []
    for row in roster:
        username = row["username"].strip()
        nombre = row.get("nombre", "").strip()
        apellido = row.get("apellido", "").strip()

        sub_group_name = f"{ALUMNOS_PARENT_GROUP}/{username}"
        sub_gid = get_or_create_hostgroup(session, sub_group_name, args.dry_run)

        rw_gid = get_or_create_usergroup(
            session,
            f"Alumno-{username}-RW",
            [{"id": sub_gid, "permission": 3}],
            args.dry_run,
        )

        password = get_or_create_user(
            session, username, nombre, apellido, role_id,
            [lectura_gid, rw_gid], args.dry_run,
        )
        if password:
            results.append((username, password))

    if results and not args.dry_run:
        with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["username", "password_inicial"])
            w.writerows(results)
        print(f"\nCredenciales guardadas en {OUTPUT_CSV} (borralo después de distribuirlas).")

    print("\nListo." if not args.dry_run else "\nDry-run completo, no se modificó nada.")


if __name__ == "__main__":
    main()
