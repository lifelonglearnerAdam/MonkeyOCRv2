"""Build a deterministic input plan without importing any inference libraries."""
from dataclasses import dataclass
from pathlib import Path


SUPPORTED = {'.pdf', '.jpg', '.jpeg', '.png', '.bmp', '.webp', '.tif', '.tiff'}


@dataclass(frozen=True)
class InputPlan:
    pending: tuple[Path, ...]
    skipped: tuple[Path, ...]
    ignored: tuple[Path, ...]

    def summary(self):
        return {
            'pending': [str(p) for p in self.pending],
            'skipped': [str(p) for p in self.skipped],
            'ignored': [str(p) for p in self.ignored],
            'pending_bytes': sum(p.stat().st_size for p in self.pending),
        }


def plan_documents(input_path, md_dir, resume=False):
    source = Path(input_path)
    files = [source] if source.is_file() else sorted(p for p in source.iterdir() if p.is_file())
    seen = {}
    pending, skipped, ignored = [], [], []
    for path in files:
        if path.suffix.lower() not in SUPPORTED:
            ignored.append(path)
            continue
        # The pipeline names all per-document files by stem, independent of
        # extension. Refuse a collision before either output gets overwritten.
        output = Path(md_dir) / (path.stem + '.md')
        if output in seen:
            raise ValueError(f'Conflicting outputs for {seen[output].name} and {path.name}: {output.name}')
        seen[output] = path
        complete = resume and output.is_file() and output.stat().st_size > 0
        (skipped if complete else pending).append(path)
    return InputPlan(tuple(pending), tuple(skipped), tuple(ignored))
