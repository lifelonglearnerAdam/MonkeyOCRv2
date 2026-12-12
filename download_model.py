"""Fetch a named Zenos model snapshot using the selected provider."""

from argparse import ArgumentParser, ArgumentTypeError
from pathlib import Path
import re


def model_name(value):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', value):
        raise ArgumentTypeError('Expected a model name, e.g. MonkeyOCRv2-B-Parsing')
    return value


def main(argv=None):
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--type', '-t', choices=('huggingface', 'modelscope'), default='huggingface')
    parser.add_argument('--name', '-n', type=model_name, default='MonkeyOCRv2-B-Parsing')
    parser.add_argument('--revision', help='Pin a provider revision for reproducible inference')
    parser.add_argument('--output-dir', type=Path, default=Path(__file__).resolve().parent / 'model_weight')
    args = parser.parse_args(argv)
    if args.type == 'huggingface':
        from huggingface_hub import snapshot_download
    else:
        from modelscope import snapshot_download

    # Both clients accept the repository ID positionally. Modern Hub clients
    # resume automatically and no longer accept resume_download or symlink flags.
    directory = args.output_dir / args.name
    options = {'revision': args.revision} if args.revision else {}
    snapshot_download('zenosai/' + args.name, local_dir=str(directory), **options)
    print(f'Downloaded {args.name} to {directory}')


if __name__ == '__main__':
    main()
