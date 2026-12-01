from typing import Annotated

import typer

from stegutil.commandline.common import ImageArg, TechniqueOpt, handle_errors
from stegutil.techniques import Technique, get_technique

app = typer.Typer()


@app.command()
def detect(
    image: ImageArg,
    technique: TechniqueOpt = Technique.lsb_r,
    threshold: Annotated[
        float,
        typer.Option(
            "--threshold", min=0.0, max=1.0, help="Score above which to flag the image."
        ),
    ] = 0.5,
):
    """Estimate whether an image carries a payload."""
    with handle_errors():
        score = get_technique(technique).detect(image)

    verdict = "likely stego" if score >= threshold else "likely clean"
    typer.echo(f"{technique}: score={score:.4f} -> {verdict}")
    raise typer.Exit(2 if score >= threshold else 0)
