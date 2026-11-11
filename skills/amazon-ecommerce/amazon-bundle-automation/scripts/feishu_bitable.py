#!/usr/bin/env python3
"""Minimal Feishu/Lark Base adapter for Amazon bundle jobs.

Uses only the Python standard library. Credentials are read from environment
variables and are never persisted by this script.
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import sys
import uuid
from pathlib import Path
from typing import Any
from urllib import error, parse, request


ASIN_RE = re.compile(r"(?<![A-Z0-9])([A-Z0-9]{10})(?![A-Z0-9])", re.I)


def env(name: str, required: bool = True, default: str | None = None) -> str:
    value = os.environ.get(name, default)
    if required and not value:
        raise SystemExit(f"Missing environment variable: {name}")
    return value or ""


def parse_base_link(value: str) -> tuple[str, str, str]:
    parsed = parse.urlparse(value)
    match = re.search(r"/base/([^/?#]+)", parsed.path)
    query = parse.parse_qs(parsed.query)
    app_token = match.group(1) if match else ""
    tid = (query.get("table") or [""])[0]
    view_id = (query.get("view") or [""])[0]
    return app_token, tid, view_id


def api_config(args: argparse.Namespace) -> tuple[str, str, str, str]:
    base_url = (args.base_url or env("FEISHU_BASE_URL", False, "https://open.feishu.cn")).rstrip("/")
    app_id = args.app_id or env("FEISHU_APP_ID")
    app_secret = args.app_secret or env("FEISHU_APP_SECRET")
    link = args.base_link or env("FEISHU_BASE_LINK", False)
    link_app_token, _, _ = parse_base_link(link) if link else ("", "", "")
    app_token = args.app_token or link_app_token or env("FEISHU_APP_TOKEN")
    return base_url, app_id, app_secret, app_token


def table_id(args: argparse.Namespace) -> str:
    link = args.base_link or env("FEISHU_BASE_LINK", False)
    _, link_table_id, _ = parse_base_link(link) if link else ("", "", "")
    return args.table_id or link_table_id or env("FEISHU_TABLE_ID")


def view_id(args: argparse.Namespace) -> str:
    link = args.base_link or env("FEISHU_BASE_LINK", False)
    _, _, link_view_id = parse_base_link(link) if link else ("", "", "")
    return args.view_id or link_view_id or env("FEISHU_VIEW_ID", False)


def http_json(method: str, url: str, *, token: str | None = None,
              payload: Any | None = None, timeout: int = 30) -> dict[str, Any]:
    headers = {"Accept": "application/json"}
    data = None
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = request.Request(url, data=data, headers=headers, method=method)
    try:
        with request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8")
    except error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Feishu HTTP {exc.code}: {detail[:1000]}") from exc
    except error.URLError as exc:
        raise RuntimeError(f"Feishu network error: {exc.reason}") from exc
    result = json.loads(body or "{}")
    if result.get("code", 0) != 0:
        raise RuntimeError(f"Feishu API error {result.get('code')}: {result.get('msg', result)}")
    return result


def tenant_token(base_url: str, app_id: str, app_secret: str) -> str:
    result = http_json(
        "POST",
        f"{base_url}/open-apis/auth/v3/tenant_access_token/internal",
        payload={"app_id": app_id, "app_secret": app_secret},
    )
    token = result.get("tenant_access_token")
    if not token:
        raise RuntimeError("Feishu response did not contain tenant_access_token")
    return token


def normalize_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, list):
        parts = [normalize_cell(item) for item in value]
        return " ".join(part for part in parts if part).strip()
    if isinstance(value, dict):
        for key in ("text", "name", "value", "link"):
            if key in value:
                return normalize_cell(value[key])
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value).strip()


def parse_asins(value: Any) -> list[str]:
    text = normalize_cell(value).upper()
    found: list[str] = []
    for asin in ASIN_RE.findall(text):
        if asin not in found:
            found.append(asin)
    return found


def list_records(args: argparse.Namespace) -> None:
    base_url, app_id, app_secret, app_token = api_config(args)
    token = tenant_token(base_url, app_id, app_secret)
    tid = table_id(args)
    vid = view_id(args)
    items: list[dict[str, Any]] = []
    page_token = ""
    while len(items) < args.limit:
        query = {"page_size": str(min(500, max(1, args.limit - len(items))))}
        if vid:
            query["view_id"] = vid
        if page_token:
            query["page_token"] = page_token
        url = (
            f"{base_url}/open-apis/bitable/v1/apps/{parse.quote(app_token)}/"
            f"tables/{parse.quote(tid)}/records?{parse.urlencode(query)}"
        )
        data = http_json("GET", url, token=token).get("data", {})
        for record in data.get("items", []):
            fields = record.get("fields", {})
            if args.status and normalize_cell(fields.get(args.status_field)) != args.status:
                continue
            if args.only_empty_field and normalize_cell(fields.get(args.only_empty_field)):
                continue
            asins: list[str] = []
            for field_name in args.asin_field:
                for asin in parse_asins(fields.get(field_name)):
                    if asin not in asins:
                        asins.append(asin)
            items.append({
                "record_id": record.get("record_id"),
                "asins": asins,
                "fields": fields,
            })
            if len(items) >= args.limit:
                break
        if not data.get("has_more") or len(items) >= args.limit:
            break
        page_token = data.get("page_token", "")
        if not page_token:
            break
    output = {"count": len(items), "records": items}
    rendered = json.dumps(output, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


def get_record(args: argparse.Namespace) -> None:
    """Fetch exactly one Base record by record id."""
    base_url, app_id, app_secret, app_token = api_config(args)
    token = tenant_token(base_url, app_id, app_secret)
    tid = table_id(args)
    url = (
        f"{base_url}/open-apis/bitable/v1/apps/{parse.quote(app_token)}/"
        f"tables/{parse.quote(tid)}/records/{parse.quote(args.record_id)}"
    )
    data = http_json("GET", url, token=token).get("data", {})
    record = data.get("record", data)
    output = {
        "record_id": record.get("record_id", args.record_id),
        "fields": record.get("fields", {}),
    }
    rendered = json.dumps(output, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


def load_fields_json(path: str) -> dict[str, Any]:
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise SystemExit("--fields-json must contain a JSON object")
    return value


def update_record(args: argparse.Namespace, fields: dict[str, Any], *, token: str | None = None) -> None:
    preview = {"record_id": args.record_id, "fields": fields}
    if args.dry_run:
        print(json.dumps({"dry_run": True, **preview}, ensure_ascii=False, indent=2))
        return
    base_url, app_id, app_secret, app_token = api_config(args)
    tid = table_id(args)
    token = token or tenant_token(base_url, app_id, app_secret)
    url = (
        f"{base_url}/open-apis/bitable/v1/apps/{parse.quote(app_token)}/"
        f"tables/{parse.quote(tid)}/records/{parse.quote(args.record_id)}"
    )
    result = http_json("PUT", url, token=token, payload={"fields": fields})
    print(json.dumps(result, ensure_ascii=False, indent=2))


def multipart_body(fields: dict[str, str], file_field: str, file_path: Path) -> tuple[bytes, str]:
    boundary = f"----codex-{uuid.uuid4().hex}"
    chunks: list[bytes] = []
    for name, value in fields.items():
        chunks.extend([
            f"--{boundary}\r\n".encode(),
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode(),
            value.encode("utf-8"), b"\r\n",
        ])
    mime = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    chunks.extend([
        f"--{boundary}\r\n".encode(),
        f'Content-Disposition: form-data; name="{file_field}"; filename="{file_path.name}"\r\n'.encode("utf-8"),
        f"Content-Type: {mime}\r\n\r\n".encode(),
        file_path.read_bytes(), b"\r\n",
        f"--{boundary}--\r\n".encode(),
    ])
    return b"".join(chunks), boundary


def upload_media(base_url: str, token: str, app_token: str, file_path: Path) -> str:
    body, boundary = multipart_body(
        {
            "file_name": file_path.name,
            "parent_type": "bitable_image",
            "parent_node": app_token,
            "size": str(file_path.stat().st_size),
        },
        "file",
        file_path,
    )
    req = request.Request(
        f"{base_url}/open-apis/drive/v1/medias/upload_all",
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=90) as resp:
            result = json.loads(resp.read().decode("utf-8"))
    except error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Feishu upload HTTP {exc.code}: {detail[:1000]}") from exc
    if result.get("code", 0) != 0:
        raise RuntimeError(f"Feishu upload error {result.get('code')}: {result.get('msg', result)}")
    file_token = result.get("data", {}).get("file_token")
    if not file_token:
        raise RuntimeError("Feishu upload response did not contain file_token")
    return file_token


def upload_and_attach(args: argparse.Namespace) -> None:
    file_path = Path(args.file).resolve()
    if not file_path.is_file():
        raise SystemExit(f"File not found: {file_path}")
    if args.dry_run:
        print(json.dumps({
            "dry_run": True,
            "record_id": args.record_id,
            "field": args.field,
            "file": str(file_path),
        }, ensure_ascii=False, indent=2))
        return
    base_url, app_id, app_secret, app_token = api_config(args)
    token = tenant_token(base_url, app_id, app_secret)
    file_token = upload_media(base_url, token, app_token, file_path)
    update_record(args, {args.field: [{"file_token": file_token}]}, token=token)


def common_api_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--base-url")
    parser.add_argument("--base-link", help="Feishu/Lark Base URL containing app token and table id")
    parser.add_argument("--app-id")
    parser.add_argument("--app-secret")
    parser.add_argument("--app-token")
    parser.add_argument("--table-id")
    parser.add_argument("--view-id")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Feishu/Lark Base adapter for bundle jobs")
    sub = parser.add_subparsers(dest="command", required=True)

    p_get = sub.add_parser("get", help="Fetch one Base record by record id")
    common_api_args(p_get)
    p_get.add_argument("--record-id", required=True)
    p_get.add_argument("--output")
    p_get.set_defaults(func=get_record)

    p_list = sub.add_parser("list", help="List and locally filter Base records")
    common_api_args(p_list)
    p_list.add_argument("--asin-field", action="append", default=[], help="Repeat for separate ASIN columns")
    p_list.add_argument("--status-field", default="状态")
    p_list.add_argument("--status", default="")
    p_list.add_argument("--only-empty-field", help="Keep only rows where this output field is empty")
    p_list.add_argument("--limit", type=int, default=10)
    p_list.add_argument("--output")
    p_list.set_defaults(func=list_records)

    p_update = sub.add_parser("update", help="Update one Base record")
    common_api_args(p_update)
    p_update.add_argument("--record-id", required=True)
    p_update.add_argument("--fields-json", required=True)
    p_update.add_argument("--dry-run", action="store_true")
    p_update.set_defaults(func=lambda a: update_record(a, load_fields_json(a.fields_json)))

    p_upload = sub.add_parser("upload", help="Upload an image and attach it to one record")
    common_api_args(p_upload)
    p_upload.add_argument("--record-id", required=True)
    p_upload.add_argument("--field", default="主图")
    p_upload.add_argument("--file", required=True)
    p_upload.add_argument("--dry-run", action="store_true")
    p_upload.set_defaults(func=upload_and_attach)
    return parser


def main() -> None:
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    args = build_parser().parse_args()
    if args.command == "list" and not args.asin_field:
        args.asin_field = [
            "主产品ASIN",
            "副产品-ASIN1",
            "副产品-ASIN2",
            "副产品-ASIN3",
            "副产品-ASIN4",
        ]
    if getattr(args, "limit", 1) < 1:
        raise SystemExit("--limit must be at least 1")
    args.func(args)


if __name__ == "__main__":
    main()
