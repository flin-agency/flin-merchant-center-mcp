import asyncio
import hashlib
import json
import zipfile

from jsonschema import Draft7Validator

from flin_merchant_center_mcp import server
from scripts.build_mcpb import ROOT, build_bundle, release_version


def test_manifest_and_real_tools_agree():
    manifest = json.loads((ROOT / "mcpb/manifest.template.json").read_text())
    manifest["version"] = release_version(ROOT)
    schema = json.loads((ROOT / "mcpb/manifest-v0.4.schema.json").read_text())
    Draft7Validator(schema).validate(manifest)
    tools = asyncio.run(server.mcp.list_tools())
    assert {t["name"] for t in manifest["tools"]} == {t.name for t in tools}
    assert manifest["user_config"]["google_client_secret"]["sensitive"] is True


def test_bundle_is_reproducible_and_contains_only_runtime(tmp_path):
    one = build_bundle(ROOT, tmp_path / "one")
    two = build_bundle(ROOT, tmp_path / "two")
    assert one.read_bytes() == two.read_bytes()
    assert hashlib.sha256(one.read_bytes()).hexdigest() in (one.parent / "SHA256SUMS").read_text()
    with zipfile.ZipFile(one) as archive:
        files = archive.namelist()
        assert "src/flin_merchant_center_mcp/report_fields.py" in files
        assert "uv.lock" in files and "server.py" in files
        assert not any(
            ".env" in f or ".git/" in f or "__pycache__" in f or "tests/" in f for f in files
        )
