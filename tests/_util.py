"""Shared paths and helpers for the tests (not a test module)."""
import contextlib, importlib.machinery, importlib.util, io, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skill" / "scripts"
EXAMPLE = ROOT / "examples" / "tickets.md"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


def quiet(fn, *args, **kw):
    """Call fn; return (result, stdout text). SystemExit is returned, not raised."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            res = fn(*args, **kw)
        except SystemExit as e:
            res = e
    return res, out.getvalue()


def load_cli():
    """Import the extensionless `tickets` script in-process (so coverage measures it)."""
    path = str(SCRIPTS / "tickets")
    loader = importlib.machinery.SourceFileLoader("tickets_cli", path)
    spec = importlib.util.spec_from_loader("tickets_cli", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod
