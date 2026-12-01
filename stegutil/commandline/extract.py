import sys
from pathlib import Path
from typing import Annotated

import typer

from stegutil.commandline.common import (
    ImageArg,
    LayoutOpt,
    TechniqueOpt,
    handle_errors,
)
from stegutil.layout import parse as parse_layout
from stegutil.techniques import Technique, get_technique

app = typer.Typer()


@app.command()
def extract(
    image: ImageArg,
    output: Annotated[
        Path | None,
        typer.Option("-o", "--output", help="Write the payload here instead of stdout."),
    ] = None,
    technique: TechniqueOpt = Technique.lsb_r,
    layout: LayoutOpt = "",
):
    """Recover a hidden payload from an image."""
    with handle_errors():
        data = get_technique(technique).extract(image, layout=parse_layout(layout))

    if output:
        output.write_bytes(data)
        typer.echo(f"extracted {len(data)} bytes to {output}")
    else:
        sys.stdout.buffer.write(data)
