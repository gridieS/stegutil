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
def embed(
    image: ImageArg,
    output: Annotated[
        Path, typer.Option("-o", "--output", help="Where to write the stego image.")
    ],
    message: Annotated[
        str | None, typer.Option("-m", "--message", help="Text to embed.")
    ] = None,
    payload_file: Annotated[
        Path | None,
        typer.Option(
            "-f",
            "--file",
            exists=True,
            dir_okay=False,
            readable=True,
            help="File to embed.",
        ),
    ] = None,
    technique: TechniqueOpt = Technique.lsb_r,
    layout: LayoutOpt = "",
    force_convert: Annotated[
        bool,
        typer.Option(
            "--force-convert",
            help="Convert the cover to a format/mode the technique supports.",
        ),
    ] = False,
):
    """Hide a message or file inside an image."""
    if (message is None) == (payload_file is None):
        raise typer.BadParameter("give exactly one of --message or --file")
    data = message.encode() if message is not None else payload_file.read_bytes()

    with handle_errors():
        conversion = get_technique(technique).embed(
            image,
            data,
            output,
            force_convert=force_convert,
            layout=parse_layout(layout),
        )

    if conversion:
        typer.secho(f"converted cover: {conversion}", fg=typer.colors.YELLOW)
    typer.echo(f"embedded {len(data)} bytes into {output}")
