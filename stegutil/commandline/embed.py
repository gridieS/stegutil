from typing import Annotated

import typer
from pathlib import Path

app = typer.Typer()


@app.command()
def embed(
    image: Annotated[
        Path, typer.Argument(exists=True, readable=True, resolve_path=True)
    ],
    technique: Annotated[
        str, typer.Option("-t", "--technique", help="which technique")
    ] = "lsb_replace",
):
    print(technique, image)
