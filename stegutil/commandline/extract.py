import typer

app = typer.Typer()


@app.command()
def extract():
    print("extracting")
