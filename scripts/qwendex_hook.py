"""Start the ordinary CLI for a hook in a pinned, read-only generation."""

from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
import sys
from types import CodeType


class HookLoader(SourceFileLoader):
    def get_code(self, fullname: str) -> CodeType:
        try:
            return super().get_code(fullname)
        except (EOFError, ValueError, ImportError, TypeError, OverflowError):
            # A truncated payload can have a valid header. Recover only
            # during decoding, before any CLI or hook code has run.
            return self.source_to_code(self.get_data(self.path), self.path)

    def get_data(self, path: str) -> bytes:
        # Use only the single cache sealed by this generation. Let Python
        # check its magic and source hash and recompile in memory on a miss.
        if path.endswith(".pyc"):
            if sys.flags.optimize:
                raise FileNotFoundError(path)
            path = str(Path(self.path).parent / "__pycache__/qwendex_cli.hook.pyc")
        return super().get_data(path)


if __name__ == "__main__":
    scripts = Path(__file__).resolve().parent
    sys.pycache_prefix = None
    sys.path.insert(0, str(scripts))
    sys.argv[0] = str(scripts / "qwendex_cli.py")
    loader = HookLoader("qwendex_cli", sys.argv[0])
    spec = spec_from_loader(loader.name, loader)
    cli = module_from_spec(spec)
    sys.modules[spec.name] = cli
    loader.exec_module(cli)
    raise SystemExit(cli.main())
