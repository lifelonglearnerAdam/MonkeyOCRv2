"""Build a deterministic input plan without importing any inference libraries."""
from dataclasses import dataclass
import json
from pathlib import Path
from tempfile import NamedTemporaryFile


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


def write_results(destination, records, skipped, json_dir):
    """Rebuild the aggregate without discarding previously completed inputs."""
    merged = list(records)
    for source in skipped:
        path = json_dir / (source.stem + '.json')
        if not path.is_file():
            raise ValueError(f'Missing saved result for {source.name}: {path.name}')
        record = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(record, dict) or record.get('image_name') != source.name:
            raise ValueError(f'Inconsistent saved result for {source.name}')
        merged.append(record)
    if skipped:
        merged.sort(key=lambda record: record['image_name'])
    with NamedTemporaryFile(dir=destination.parent, mode='w', encoding='utf-8', delete=False) as temp:
        partial = Path(temp.name)
        try:
            json.dump(merged, temp, ensure_ascii=False, indent=1)
        except BaseException:
            temp.close()
            partial.unlink(missing_ok=True)
            raise
    try:
        partial.replace(destination)
    finally:
        partial.unlink(missing_ok=True)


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
