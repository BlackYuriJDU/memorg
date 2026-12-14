"""Importing memorg must not configure logging, create files or load .env."""

import json
import subprocess
import sys

import pytest

_PROBE = """
import json, logging, os, sys
root = logging.getLogger()
before = list(root.handlers)
level = root.level
import {module}
print(json.dumps({{
    "new_handlers": [repr(h) for h in root.handlers if h not in before],
    "level_changed": root.level != level,
    "dotenv_loaded": "MEMORG_IMPORT_PROBE" in os.environ,
}}))
"""


@pytest.mark.parametrize(
    "module",
    ["memorg", "memorg.main", "memorg.cli", "memorg.mcp.server", "memorg.mcp.cli"],
)
def test_import_has_no_side_effects(tmp_path, module):
    (tmp_path / ".env").write_text("MEMORG_IMPORT_PROBE=1\n")
    env = {k: v for k, v in __import__("os").environ.items() if k != "MEMORG_IMPORT_PROBE"}
    result = subprocess.run(
        [sys.executable, "-c", _PROBE.format(module=module)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    report = json.loads(result.stdout.strip().splitlines()[-1])

    assert report["new_handlers"] == []
    assert report["level_changed"] is False
    assert report["dotenv_loaded"] is False
    assert not (tmp_path / "memorg.log").exists()
