from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated

import typer

from stegutil.exceptions import StegError
from stegutil.techniques import Technique

ImageArg = Annotated[
    Path,
    typer.Argument(
        exists=True, dir_okay=False, readable=True, resolve_path=True
    ),
]

TechniqueOpt = Annotated[
    Technique,
    typer.Option("-t", "--technique", help="Steganography technique."),
]

LayoutOpt = Annotated[
    str,
    typer.Option(
        "-l",
        "--layout",
        help='Bit placement, e.g. "offset=1000, gap=8:4". Extract needs the same one.',
    ),
]


@contextmanager
def handle_errors() -> Iterator[None]:
    try:
        yield
    except (StegError, OSError) as e:
        typer.secho(f"error: {e}", fg=typer.colors.RED, err=True)
        raise typer.Exit(1) from e
