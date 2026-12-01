import typer

import stegutil.commandline.extract as extract
import stegutil.commandline.embed as embed
import stegutil.commandline.detect as detect

app = typer.Typer()

app.add_typer(embed.app)
app.add_typer(extract.app)
app.add_typer(detect.app)


def main():
    app()
