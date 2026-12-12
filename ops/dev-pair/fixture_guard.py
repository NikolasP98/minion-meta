"""Trusted fixture boundary. Candidate source runs only after these read-only checks."""

import base64
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import subprocess
from urllib.parse import quote
import urllib.request
import uuid

PROJECT = "minion-hub-item136-s1"
API = "http://127.0.0.1:54421"
AUTH_USER = API + "/auth/v1/user"
ISSUERS = {f"http://{host}:{port}/auth/v1" for host in ("127.0.0.1", "localhost")
           for port in (54421, 55421)}
LEGACY = Path("/fixture-data/legacy.db")
TARGET = Path("/bridge/target.json")


def checked(condition, label):
    if not condition:
        raise ValueError(f"fixture {label} identity or scope mismatch")


def private_file(path):
    info = path.lstat()
    checked(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077,
            "private file")
    return path


def identifier(value):
    payload = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return "item136-" + hashlib.sha256(payload).hexdigest()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None


def verify_auth(config):
    token = config["probe_access_token"]
    body = token.split(".")[1]
    claims = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
    checked(config["issuer"] in ISSUERS and claims["iss"] == config["issuer"]
            and claims["sub"] == config["probe_user"], "GoTrue JWT issuer")
    request = urllib.request.Request(AUTH_USER, headers={
        "apikey": config["anon_key"], "Authorization": f"Bearer {token}",
    })
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        with client.open(request, timeout=5) as response:
            user = json.load(response)
    except (OSError, ValueError):
        raise ValueError("fixture GoTrue identity probe failed") from None
    expected = {"id": config["probe_user"], "project": PROJECT, "marker": config["marker"]}
    observed = {"id": user.get("id"), "project": user.get("app_metadata", {}).get("item136_project"),
                "marker": user.get("app_metadata", {}).get("item136_marker")}
    checked(observed == expected, "GoTrue user")
    return identifier({"issuer": claims["iss"], **observed})


def sql_read(config, query):
    cp = subprocess.run(
        ["/usr/bin/psql", "-XAtq", "-w", "-v", "ON_ERROR_STOP=1", "-c", query],
        check=False, capture_output=True, text=True, timeout=8, env={
            "PGHOST": "127.0.0.1", "PGPORT": "54422", "PGDATABASE": "postgres",
            "PGUSER": "postgres", "PGPASSWORD": config["password"], "PGCONNECT_TIMEOUT": "4",
            "PGOPTIONS": "-c default_transaction_read_only=on",
        },
    )
    checked(cp.returncode == 0, "SQL readback")
    return cp.stdout


def verify_sql(config, include_schema):
    observed = json.loads(sql_read(config, """
        SELECT json_build_object('system_id', system_identifier::text,
                                 'database_oid', oid::text, 'name', datname)
        FROM pg_control_system(), pg_database WHERE datname = current_database()
    """))
    checked(observed == {**{key: config[key] for key in ("system_id", "database_oid")}, "name": "postgres"},
            "SQL system and database")
    schema = None
    if include_schema:
        versions = sql_read(config, "SELECT version FROM public.hub_migrations ORDER BY version")
        lines = versions.splitlines()
        checked(bool(lines) and all(re.fullmatch(r"[0-9]{14}", version) for version in lines), "SQL ledger")
        schema = {"version": lines[-1], "ledger_sha256": hashlib.sha256(versions.encode()).hexdigest()}
    return identifier(observed), schema


def verify_legacy(config, path=LEGACY):
    checked(path.resolve(strict=True) == path, "legacy path")
    info = path.lstat()
    checked(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
            and not info.st_mode & 0o077 and info.st_nlink == 1, "legacy file")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as connection:
        connection.execute("PRAGMA query_only = ON")
        rows = connection.execute("SELECT project, marker FROM item136_fixture_identity").fetchall()
    checked(rows == [(PROJECT, config["marker"])], "legacy marker")
    return identifier({"path": str(path), "project": rows[0][0], "marker": rows[0][1]})


def verify(target=TARGET, include_schema=False, legacy=LEGACY):
    config = json.loads(private_file(target).read_text())
    checked(config["project"] == PROJECT, "project")
    for marker in (config["auth"]["marker"], config["legacy"]["marker"], config["auth"]["probe_user"]):
        uuid.UUID(marker)
    sql, schema = verify_sql(config["sql"], include_schema)
    auth = verify_auth(config["auth"])
    legacy_id = verify_legacy(config["legacy"], legacy)
    encryption = config["encryption_key"]
    checked(re.fullmatch(r"[0-9a-f]{64}", encryption) is not None, "encryption key")
    sql_password = quote(config["sql"]["password"], safe="")
    env = {
        "AUTH_PROVIDER": "supabase", "PUBLIC_AUTH_PROVIDER": "supabase",
        "PUBLIC_SUPABASE_URL": API, "PUBLIC_SUPABASE_ANON_KEY": config["auth"]["anon_key"],
        "SUPABASE_SERVICE_ROLE_KEY": config["auth"]["service_role_key"],
        "SUPABASE_DB_URL": f"postgresql://postgres:{sql_password}@127.0.0.1:54422/postgres",
        "TURSO_DB_URL": f"file:{legacy}", "ENCRYPTION_KEY": encryption,
        "PUBLIC_POSTHOG_KEY": "", "PUBLIC_POSTHOG_HOST": "",
        "BRAIN_VECTOR_ENABLED": "false", "BRAIN_ENRICHMENT_ENABLED": "false",
        "MINION_GATEWAY_URL": "ws://127.0.0.1:18891", "MINION_GATEWAY_PRIMARY_URL": "ws://127.0.0.1:18891",
        "OPENCLAW_GATEWAY_URL": "ws://127.0.0.1:18891", "MINION_GATEWAY_BROADCAST_URL": "http://127.0.0.1:18891",
    }
    return env, {"data": {"auth": auth, "sql": sql, "legacy": legacy_id}, "schema": schema}
